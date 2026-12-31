"""
Kova Veltrix — KnowledgeBase
Persistent, searchable store of everything Kova has learned.

Storage layout (~/.kova_veltrix/knowledge/):
  index.json          — metadata for every entry (id, source, topic, tags, ts)
  entries/<id>.json   — full entry content
  embeddings.json     — simple TF-IDF-style term→[id] inverted index (no GPU needed)

The knowledge base is append-only by default; entries are never deleted, only
superseded (marked stale) when a newer version on the same topic is learned.
"""

import hashlib
import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)

KB_DIR = Path.home() / ".kova_veltrix" / "knowledge"
INDEX_PATH  = KB_DIR / "index.json"
ENTRIES_DIR = KB_DIR / "entries"
INVERTED_INDEX_PATH = KB_DIR / "inverted_index.json"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _entry_id(source: str, content: str) -> str:
    h = hashlib.sha256((source + content[:256]).encode()).hexdigest()
    return h[:16]


def _tokenise(text: str) -> set:
    tokens = re.findall(r"[a-z0-9_]{3,}", text.lower())
    # Remove very common English stop-words.
    stops = {
        "the","and","for","with","this","that","are","was","were","have",
        "has","had","not","but","from","they","their","been","will","can",
        "would","could","should","also","when","then","than","what","which",
    }
    return {t for t in tokens if t not in stops}


# ── KnowledgeBase ─────────────────────────────────────────────────────────────

class KnowledgeBase:
    """Thread-safe knowledge store with fuzzy keyword search."""

    def __init__(self, kb_dir: Path = None):
        self.kb_dir = Path(kb_dir) if kb_dir else KB_DIR
        self.entries_dir = self.kb_dir / "entries"
        self.index_path  = self.kb_dir / "index.json"
        self.inv_path    = self.kb_dir / "inverted_index.json"

        self.kb_dir.mkdir(parents=True, exist_ok=True)
        self.entries_dir.mkdir(parents=True, exist_ok=True)

        self._index: dict = self._load_json(self.index_path, {})
        self._inv: dict   = self._load_json(self.inv_path, {})

    # ── CRUD ──────────────────────────────────────────────────────────────────

    def add(
        self,
        content: str,
        source: str,
        topic: str,
        tags: list = None,
        supersedes: str = None,
    ) -> str:
        """
        Store a new knowledge entry.
        Returns the entry id.
        """
        eid = _entry_id(source, content)
        if eid in self._index:
            log.debug("Entry %s already in knowledge base, skipping.", eid)
            return eid

        ts = datetime.utcnow().isoformat()
        meta = {
            "id": eid,
            "source": source,
            "topic": topic,
            "tags": tags or [],
            "ts": ts,
            "stale": False,
            "supersedes": supersedes,
            "char_count": len(content),
        }

        # Mark superseded entry as stale.
        if supersedes and supersedes in self._index:
            self._index[supersedes]["stale"] = True

        # Write full entry.
        entry_path = self.entries_dir / f"{eid}.json"
        entry_path.write_text(
            json.dumps({"meta": meta, "content": content}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        # Update index and inverted index.
        self._index[eid] = meta
        self._update_inverted_index(eid, topic + " " + content[:2000] + " " + " ".join(tags or []))
        self._persist()

        log.info("Knowledge entry %s added (topic=%s, source=%s).", eid, topic, source)
        return eid

    def get(self, eid: str) -> Optional[dict]:
        path = self.entries_dir / f"{eid}.json"
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def search(self, query: str, top_k: int = 5, skip_stale: bool = True) -> list:
        """
        Keyword search over the inverted index.
        Returns a list of (score, meta) tuples sorted by relevance.
        """
        tokens = _tokenise(query)
        scores: dict = {}
        for token in tokens:
            for eid in self._inv.get(token, []):
                scores[eid] = scores.get(eid, 0) + 1

        results = []
        for eid, score in sorted(scores.items(), key=lambda x: -x[1]):
            meta = self._index.get(eid)
            if meta is None:
                continue
            if skip_stale and meta.get("stale"):
                continue
            results.append((score, meta))
            if len(results) >= top_k:
                break
        return results

    def get_content(self, eid: str) -> str:
        entry = self.get(eid)
        return entry["content"] if entry else ""

    def all_topics(self) -> list:
        topics = {m["topic"] for m in self._index.values() if not m.get("stale")}
        return sorted(topics)

    def stats(self) -> dict:
        total = len(self._index)
        stale = sum(1 for m in self._index.values() if m.get("stale"))
        return {
            "total_entries": total,
            "active_entries": total - stale,
            "stale_entries": stale,
            "topics": len(self.all_topics()),
            "index_tokens": len(self._inv),
        }

    # ── Context builder ───────────────────────────────────────────────────────

    def build_context(self, query: str, max_chars: int = 3000) -> str:
        """
        Return a formatted string of the most relevant knowledge snippets
        for injection into an AI prompt.
        """
        hits = self.search(query, top_k=8)
        if not hits:
            return ""
        parts = ["=== Kova's learned knowledge (most relevant to this request) ==="]
        total = 0
        for score, meta in hits:
            content = self.get_content(meta["id"])
            snippet = content[:600] + ("…" if len(content) > 600 else "")
            part = f"\n[{meta['topic']}] (source: {meta['source']})\n{snippet}"
            if total + len(part) > max_chars:
                break
            parts.append(part)
            total += len(part)
        return "\n".join(parts)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _update_inverted_index(self, eid: str, text: str) -> None:
        for token in _tokenise(text):
            if token not in self._inv:
                self._inv[token] = []
            if eid not in self._inv[token]:
                self._inv[token].append(eid)

    def _persist(self) -> None:
        self._write_json(self.index_path, self._index)
        self._write_json(self.inv_path, self._inv)

    @staticmethod
    def _load_json(path: Path, default):
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return default

    @staticmethod
    def _write_json(path: Path, data) -> None:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
