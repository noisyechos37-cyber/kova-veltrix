"""
Kova Veltrix — WebCrawler
Searches the web for game-dev knowledge and feeds it into KnowledgeBase.

Search backends (tried in order, first one that works wins):
  1. DuckDuckGo HTML scrape (no API key needed)
  2. SerpAPI (set SERPAPI_KEY env var)
  3. Google Custom Search (set GOOGLE_CSE_KEY + GOOGLE_CSE_CX env vars)

Content extraction uses readability-lxml when available, falling back to
a simple BeautifulSoup text stripper.
"""

import hashlib
import logging
import os
import re
import time
import threading
from datetime import datetime
from typing import Optional
from urllib.parse import urljoin, urlparse, quote_plus

import requests
from bs4 import BeautifulSoup

from core.knowledge import KnowledgeBase

log = logging.getLogger(__name__)

# ── Constants ─────────────────────────────────────────────────────────────────

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 KovaVeltrix/0.1"
    )
}
REQUEST_TIMEOUT = 15
MAX_CONTENT_CHARS = 12_000
MIN_CONTENT_CHARS = 150
CRAWL_DELAY = 2.0  # seconds between requests (be polite)

# Topics Kova should continuously learn about.
CORE_TOPICS = [
    # Godot & GDScript
    "GDScript 4 best practices",
    "Godot 4 node system architecture",
    "Godot 4 physics 2D 3D tutorial",
    "Godot 4 shader programming",
    "Godot 4 signal system patterns",
    "Godot 4 multiplayer networking",
    "Godot 4 animation player AnimationTree",
    "Godot 4 export templates platforms",
    # Game design
    "game design patterns enemies AI behavior trees",
    "procedural generation algorithms games",
    "game balance tuning mechanics",
    "indie game development tips workflow",
    "game UI UX design principles",
    "game audio design sfx music implementation",
    # Game production
    "game development pipeline production stages",
    "agile game development scrum kanban",
    "game QA testing strategies",
    "game localization internationalization",
    "game monetization models indie",
    # Programming patterns
    "entity component system ECS pattern game dev",
    "state machine pattern GDScript",
    "object pooling performance optimization games",
    "A* pathfinding implementation 2D grid",
    # AI in games
    "AI NPC behavior game design",
    "machine learning game procedural content",
    "large language models game development tools",
]

# High-quality sources to crawl directly.
TRUSTED_SOURCES = [
    "https://docs.godotengine.org/en/stable/",
    "https://gdquest.com/",
    "https://kidscancode.org/godot_recipes/4.x/",
    "https://www.gamedeveloper.com/",
    "https://www.gamedesigning.org/",
    "https://gameprogrammingpatterns.com/",
    "https://realpython.com/",
]

# Domains to never crawl.
BLOCKLIST = {
    "twitter.com", "x.com", "facebook.com", "instagram.com",
    "reddit.com", "youtube.com", "tiktok.com", "pinterest.com",
    "ads.", "doubleclick.", "analytics.",
}


def _is_blocked(url: str) -> bool:
    host = urlparse(url).netloc.lower()
    return any(b in host for b in BLOCKLIST)


# ── Search backends ───────────────────────────────────────────────────────────

def _search_duckduckgo(query: str, max_results: int = 8) -> list:
    """Scrape DuckDuckGo HTML results (no API key needed)."""
    url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
    try:
        resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        results = []
        for a in soup.select("a.result__url"):
            href = a.get("href", "")
            if href.startswith("http") and not _is_blocked(href):
                results.append(href)
                if len(results) >= max_results:
                    break
        return results
    except Exception as exc:
        log.warning("DuckDuckGo search failed: %s", exc)
        return []


def _search_serpapi(query: str, max_results: int = 8) -> list:
    key = os.environ.get("SERPAPI_KEY", "")
    if not key:
        return []
    try:
        resp = requests.get(
            "https://serpapi.com/search",
            params={"q": query, "api_key": key, "num": max_results, "engine": "google"},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        return [r["link"] for r in data.get("organic_results", []) if not _is_blocked(r.get("link", ""))]
    except Exception as exc:
        log.warning("SerpAPI search failed: %s", exc)
        return []


def _search_google_cse(query: str, max_results: int = 8) -> list:
    key = os.environ.get("GOOGLE_CSE_KEY", "")
    cx  = os.environ.get("GOOGLE_CSE_CX", "")
    if not key or not cx:
        return []
    try:
        resp = requests.get(
            "https://www.googleapis.com/customsearch/v1",
            params={"q": query, "key": key, "cx": cx, "num": min(max_results, 10)},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        return [item["link"] for item in data.get("items", []) if not _is_blocked(item.get("link", ""))]
    except Exception as exc:
        log.warning("Google CSE search failed: %s", exc)
        return []


def search_web(query: str, max_results: int = 8) -> list:
    """Try all search backends in order, return the first non-empty result list."""
    for backend in [_search_serpapi, _search_google_cse, _search_duckduckgo]:
        results = backend(query, max_results)
        if results:
            return results
    return []


# ── Content extraction ────────────────────────────────────────────────────────

def _extract_with_readability(html: str, url: str) -> str:
    try:
        from readability import Document
        doc = Document(html)
        soup = BeautifulSoup(doc.summary(), "html.parser")
        return soup.get_text(separator="\n", strip=True)
    except ImportError:
        return ""


def _extract_with_bs4(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
        tag.decompose()
    return soup.get_text(separator="\n", strip=True)


def fetch_and_extract(url: str) -> Optional[str]:
    """Download a URL and return clean text content."""
    if _is_blocked(url):
        return None
    try:
        resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()
        content_type = resp.headers.get("Content-Type", "")
        if "text/html" not in content_type and "text/plain" not in content_type:
            return None
        html = resp.text
        text = _extract_with_readability(html, url) or _extract_with_bs4(html)
        # Collapse whitespace.
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        if len(text) < MIN_CONTENT_CHARS:
            return None
        return text[:MAX_CONTENT_CHARS]
    except Exception as exc:
        log.debug("Failed to fetch %s: %s", url, exc)
        return None


# ── WebCrawler ────────────────────────────────────────────────────────────────

class WebCrawler:
    """
    Searches the web on a schedule, extracts content, and stores it in
    the KnowledgeBase. Can also be driven manually via learn() and teach().
    """

    def __init__(self, kb: KnowledgeBase, ai=None):
        self.kb = kb
        self.ai = ai  # Optional: used to summarise raw content before storage.
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._visited: set = set()
        self._crawl_interval = 3600  # seconds between full topic crawl cycles

    # ── Manual learning ───────────────────────────────────────────────────────

    def learn_topic(self, topic: str, max_pages: int = 5) -> int:
        """
        Search for `topic`, crawl the top results, and store what's found.
        Returns the number of new entries added.
        """
        log.info("Learning topic: %s", topic)
        urls = search_web(topic, max_results=max_pages + 2)
        added = 0
        for url in urls[:max_pages]:
            if url in self._visited:
                continue
            self._visited.add(url)
            count = self._crawl_url(url, topic)
            added += count
            time.sleep(CRAWL_DELAY)
        return added

    def learn_url(self, url: str, topic: str = "user-provided") -> bool:
        """Directly crawl a specific URL and store its content."""
        self._visited.discard(url)  # Allow re-crawl if explicitly requested.
        count = self._crawl_url(url, topic)
        return count > 0

    def teach(self, content: str, topic: str, source: str = "user-taught") -> str:
        """
        Directly store a piece of knowledge provided by the user or the AI.
        Returns the entry id.
        """
        eid = self.kb.add(content=content, source=source, topic=topic, tags=["taught"])
        log.info("Taught: topic='%s', entry=%s", topic, eid)
        return eid

    # ── Background scheduler ──────────────────────────────────────────────────

    def start_background_crawl(self, interval_seconds: int = 3600) -> None:
        """Start a background thread that re-crawls all core topics periodically."""
        if self._thread and self._thread.is_alive():
            log.warning("Background crawl already running.")
            return
        self._crawl_interval = interval_seconds
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._crawl_loop, daemon=True, name="KovaCrawler")
        self._thread.start()
        log.info("Background crawl started (interval=%ds).", interval_seconds)

    def stop_background_crawl(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=10)
        log.info("Background crawl stopped.")

    def _crawl_loop(self) -> None:
        while not self._stop_event.is_set():
            log.info("=== Starting scheduled knowledge crawl ===")
            for topic in CORE_TOPICS:
                if self._stop_event.is_set():
                    break
                try:
                    added = self.learn_topic(topic, max_pages=3)
                    log.info("Topic '%s': %d new entries.", topic, added)
                except Exception as exc:
                    log.error("Error crawling topic '%s': %s", topic, exc)
                time.sleep(CRAWL_DELAY)

            # Also crawl trusted sources directly.
            for url in TRUSTED_SOURCES:
                if self._stop_event.is_set():
                    break
                try:
                    self._crawl_url(url, topic="trusted-source")
                except Exception as exc:
                    log.error("Error crawling %s: %s", url, exc)
                time.sleep(CRAWL_DELAY)

            log.info("=== Scheduled crawl complete. Stats: %s ===", self.kb.stats())
            # Wait for next cycle, checking stop_event every 30s.
            for _ in range(self._crawl_interval // 30):
                if self._stop_event.is_set():
                    return
                time.sleep(30)

    # ── Core crawl logic ──────────────────────────────────────────────────────

    def _crawl_url(self, url: str, topic: str) -> int:
        """Fetch, optionally summarise, and store content from a URL."""
        text = fetch_and_extract(url)
        if not text:
            return 0

        # Optionally have the AI summarise / distil the content.
        content = self._maybe_summarise(text, topic, url)

        tags = self._extract_tags(topic + " " + text[:500])
        self.kb.add(content=content, source=url, topic=topic, tags=tags)
        return 1

    def _maybe_summarise(self, text: str, topic: str, url: str) -> str:
        """Use the AI to condense long content, if available."""
        if self.ai is None or len(text) < 1500:
            return text
        try:
            prompt = (
                f"You are a game-development knowledge curator.\n"
                f"The following article is about '{topic}'.\n"
                f"Extract and summarise the most useful, actionable information "
                f"for a Godot 4 game developer. Be thorough but concise. "
                f"Keep code snippets if present.\n\n"
                f"Source: {url}\n\n"
                f"{text[:6000]}"
            )
            summary = self.ai.complete(prompt)
            return summary if len(summary) > 100 else text
        except Exception as exc:
            log.debug("Summarisation failed: %s", exc)
            return text

    @staticmethod
    def _extract_tags(text: str) -> list:
        keywords = [
            "gdscript", "godot", "shader", "physics", "animation", "signal",
            "export", "scene", "node", "resource", "multiplayer", "pathfinding",
            "ai", "enemy", "weapon", "ui", "audio", "procedural", "ecs",
            "state_machine", "inventory", "camera", "input", "save", "load",
            "performance", "mobile", "web", "steam", "linux", "windows", "macos",
        ]
        lower = text.lower()
        return [kw for kw in keywords if kw in lower]
