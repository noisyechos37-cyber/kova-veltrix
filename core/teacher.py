"""
Kova Veltrix — Teacher
High-level interface for the "teach Kova" workflow.

You (or the server) call Teacher.teach() with a plain-English instruction.
Teacher decides whether to:
  A) Store it as raw knowledge in the KnowledgeBase
  B) Search the web to expand on it first
  C) Trigger a self-update to a source file
  D) All of the above

The AI is used to classify the instruction and optionally generate the
updated file content.
"""

import logging
import re
from typing import Optional

from core.knowledge import KnowledgeBase
from core.crawler import WebCrawler
from core.self_updater import SelfUpdater

log = logging.getLogger(__name__)

# Routing keywords → action labels
_ROUTE_PATTERNS = {
    "update_file": re.compile(
        r"\b(update|rewrite|change|fix|improve|patch)\b.{0,60}"
        r"\b(file|code|script|generator|prompt|template)\b",
        re.I,
    ),
    "search_web": re.compile(
        r"\b(search|look up|find|research|learn about|explore)\b",
        re.I,
    ),
    "teach_direct": re.compile(
        r"\b(remember|know|learn|store|note|keep in mind|always|never)\b",
        re.I,
    ),
}


class Teacher:
    """
    Routes teaching instructions to the right action:
    knowledge storage, web search, or file self-update.
    """

    def __init__(self, ai, kb: KnowledgeBase, crawler: WebCrawler, updater: SelfUpdater):
        self.ai = ai
        self.kb = kb
        self.crawler = crawler
        self.updater = updater

    # ── Main entry point ──────────────────────────────────────────────────────

    def teach(self, instruction: str, topic: str = "general") -> dict:
        """
        Process a teaching instruction. Returns a result dict describing
        what actions were taken.
        """
        log.info("Teaching instruction: %s", instruction[:120])
        actions_taken = []
        result = {"instruction": instruction, "actions": actions_taken, "errors": []}

        route = self._classify(instruction)
        log.info("Routing to: %s", route)

        # Always store the raw instruction as knowledge.
        eid = self.crawler.teach(instruction, topic=topic, source="user-taught")
        actions_taken.append({"action": "stored_knowledge", "entry_id": eid})

        if "search_web" in route:
            # Extract a clean search query from the instruction.
            query = self._extract_query(instruction)
            added = self.crawler.learn_topic(query, max_pages=4)
            actions_taken.append({"action": "web_search", "query": query, "new_entries": added})

        if "update_file" in route:
            # Ask the AI which file to update and what the new content should be.
            update_result = self._ai_driven_file_update(instruction)
            if update_result:
                actions_taken.append({"action": "file_update", **update_result})
            else:
                result["errors"].append("Could not determine which file to update.")

        return result

    # ── Web-triggered learning ────────────────────────────────────────────────

    def learn_from_url(self, url: str, topic: str) -> dict:
        """Crawl a specific URL and store its content."""
        ok = self.crawler.learn_url(url, topic=topic)
        return {"url": url, "topic": topic, "stored": ok}

    def learn_topic(self, topic: str, max_pages: int = 5) -> dict:
        """Search the web for a topic and store what's found."""
        added = self.crawler.learn_topic(topic, max_pages=max_pages)
        return {"topic": topic, "new_entries": added, "kb_stats": self.kb.stats()}

    # ── Context injection ─────────────────────────────────────────────────────

    def enrich_prompt(self, base_prompt: str) -> str:
        """
        Inject relevant learned knowledge into a prompt before it's sent to the AI.
        """
        context = self.kb.build_context(base_prompt, max_chars=2500)
        if not context:
            return base_prompt
        return f"{context}\n\n---\n\n{base_prompt}"

    # ── Classification ────────────────────────────────────────────────────────

    def _classify(self, instruction: str) -> list:
        routes = []
        for label, pattern in _ROUTE_PATTERNS.items():
            if pattern.search(instruction):
                routes.append(label)
        if not routes:
            routes.append("teach_direct")
        return routes

    def _extract_query(self, instruction: str) -> str:
        """Strip routing verbs to get a clean search query."""
        query = re.sub(
            r"^(search|look up|find|research|learn about|explore|remember|know|learn|store)\s+",
            "",
            instruction,
            flags=re.I,
        ).strip(" .,;:")
        return query or instruction

    # ── AI-driven file update ─────────────────────────────────────────────────

    def _ai_driven_file_update(self, instruction: str) -> Optional[dict]:
        """
        Ask the AI to identify which file to update and generate new content.
        Returns a dict with update result, or None if the AI can't determine the target.
        """
        classify_prompt = (
            "You are Kova's self-update system.\n"
            "Given this instruction, identify:\n"
            "1. Which file inside the Kova Veltrix repo should be updated "
            "(relative path from repo root, e.g. 'core/generator.py').\n"
            "2. What the new complete content of that file should be.\n\n"
            "Instruction:\n"
            f"{instruction}\n\n"
            "IMPORTANT: Reply with ONLY a JSON object in this exact format:\n"
            '{"file": "<relative_path>", "content": "<full new file content>", '
            '"reason": "<one sentence explanation>"}\n'
            "If you cannot determine the file, reply with: {\"file\": null}"
        )
        raw = self.ai.complete(classify_prompt)

        import json, re as _re
        match = _re.search(r"\{.*\}", raw, _re.DOTALL)
        if not match:
            return None
        try:
            parsed = json.loads(match.group())
        except json.JSONDecodeError:
            return None

        file_path = parsed.get("file")
        if not file_path:
            return None

        content = parsed.get("content", "")
        reason  = parsed.get("reason", instruction[:200])

        update_result = self.updater.update_file(file_path, content, reason=reason)
        return {"file": file_path, "result": update_result}
