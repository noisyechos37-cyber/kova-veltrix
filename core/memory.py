"""
Kova Veltrix — ConversationMemory
Persists conversation history, philosophy, language, and AI name to disk.
"""

import json
import os
import logging
from datetime import datetime
from pathlib import Path

log = logging.getLogger(__name__)

DEFAULT_MEMORY_PATH = Path.home() / ".kova_veltrix" / "memory.json"

_DEFAULTS = {
    "ai_name": "Kova",
    "language": "English",
    "philosophy": "Build games that are fun, accessible, and technically excellent.",
    "history": [],
    "created_at": None,
    "updated_at": None,
}


class ConversationMemory:
    """Manages in-memory conversation state and disk persistence."""

    def __init__(self, path: Path = None):
        self.path = Path(path) if path else DEFAULT_MEMORY_PATH
        self._data: dict = {}
        self._load_or_init()

    # ── Init / persistence ────────────────────────────────────────────────────

    def _load_or_init(self) -> None:
        if self.path.exists():
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
                log.info("Memory loaded from %s", self.path)
                return
            except (json.JSONDecodeError, OSError) as exc:
                log.warning("Could not read memory file (%s). Reinitialising.", exc)
        self._data = dict(_DEFAULTS)
        self._data["created_at"] = datetime.utcnow().isoformat()
        self.save()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data["updated_at"] = datetime.utcnow().isoformat()
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
        except OSError as exc:
            log.error("Failed to save memory: %s", exc)

    # ── History ───────────────────────────────────────────────────────────────

    def add_turn(self, role: str, content: str) -> None:
        self._data["history"].append({
            "role": role,
            "content": content,
            "ts": datetime.utcnow().isoformat(),
        })
        # Keep the last 200 turns to prevent unbounded growth.
        if len(self._data["history"]) > 200:
            self._data["history"] = self._data["history"][-200:]

    def get_history(self, limit: int = 20) -> list:
        """Return the last `limit` turns in Ollama message format."""
        turns = self._data["history"][-limit:]
        return [{"role": t["role"], "content": t["content"]} for t in turns]

    def clear_history(self) -> None:
        self._data["history"] = []
        self.save()

    # ── Settings ──────────────────────────────────────────────────────────────

    @property
    def ai_name(self) -> str:
        return self._data.get("ai_name", _DEFAULTS["ai_name"])

    def set_ai_name(self, name: str) -> None:
        self._data["ai_name"] = name
        self.save()

    @property
    def language(self) -> str:
        return self._data.get("language", _DEFAULTS["language"])

    def set_language(self, language: str) -> None:
        self._data["language"] = language
        self.save()

    @property
    def philosophy(self) -> str:
        return self._data.get("philosophy", _DEFAULTS["philosophy"])

    def set_philosophy(self, philosophy: str) -> None:
        self._data["philosophy"] = philosophy
        self.save()

    # ── Convenience ───────────────────────────────────────────────────────────

    def snapshot(self) -> dict:
        """Return a copy of all settings (no history)."""
        return {
            "ai_name": self.ai_name,
            "language": self.language,
            "philosophy": self.philosophy,
            "turn_count": len(self._data["history"]),
            "created_at": self._data.get("created_at"),
            "updated_at": self._data.get("updated_at"),
        }
