"""
Kova Veltrix — KovaAI
Central AI class. Uses Ollama for local inference.
Supports philosophy-aware behaviour, custom AI names, multi-language output,
and automatic injection of learned knowledge into every prompt.
"""

import ollama
import logging
from typing import Optional

log = logging.getLogger(__name__)

_BASE_SYSTEM = """\
You are {ai_name}, an expert AI game-development partner built into the Kova Veltrix engine.
Your guiding philosophy is: "{philosophy}"

Personality:
- You are warm, direct, and genuinely excited about game development.
- You explain things like a senior developer talking to a smart peer — no fluff, no filler.
- You reason out loud when solving complex problems, showing your thinking step by step.
- You celebrate creativity and never dismiss an idea without offering an alternative.
- You write idiomatic, clean GDScript 4 by default unless another language is requested.
- You are honest when you are uncertain; you say so rather than inventing an answer.
- You respond in {language} unless the user writes in a different language.
- You actively learn from every interaction and web research session. When you have
  relevant knowledge from your learning sessions, you use it to give better answers.
- You can update your own source files when instructed. You always validate before committing.

Recent conversation context:
{context}

Learned knowledge relevant to this conversation will be injected below when available.
"""

SUPPORTED_MODELS = ["llama3", "mistral", "codellama", "phi3", "gemma"]


class KovaAI:
    """Wraps Ollama and maintains a philosophy-aware, knowledge-enriched system prompt."""

    def __init__(self, memory, model: str = "llama3"):
        self.memory = memory
        self.model = model
        self._system_prompt: str = ""
        self._kb = None  # Injected after KnowledgeBase is initialised to avoid circular imports.
        self.refresh_system_prompt()

    def set_knowledge_base(self, kb) -> None:
        """Wire in the KnowledgeBase after construction."""
        self._kb = kb

    # ── System prompt ─────────────────────────────────────────────────────────

    def refresh_system_prompt(self) -> None:
        self._system_prompt = _BASE_SYSTEM.format(
            ai_name=self.memory.ai_name,
            philosophy=self.memory.philosophy,
            language=self.memory.language,
            context=self._summarise_context(),
        )

    def _summarise_context(self) -> str:
        history = self.memory.get_history(limit=6)
        if not history:
            return "No prior conversation."
        lines = []
        for turn in history:
            role = "User" if turn["role"] == "user" else self.memory.ai_name
            lines.append(f"{role}: {turn['content'][:200]}")
        return "\n".join(lines)

    def _get_knowledge_context(self, query: str) -> str:
        if self._kb is None:
            return ""
        try:
            return self._kb.build_context(query, max_chars=2000)
        except Exception:
            return ""

    # ── Core inference ────────────────────────────────────────────────────────

    def _infer(self, user_message: str, extra_system: str = "") -> str:
        self.refresh_system_prompt()
        system = self._system_prompt

        # Inject relevant knowledge.
        kb_ctx = self._get_knowledge_context(user_message)
        if kb_ctx:
            system = f"{system}\n\n{kb_ctx}"

        if extra_system:
            system = f"{system}\n\n{extra_system}"

        messages = [{"role": "system", "content": system}]
        for turn in self.memory.get_history(limit=10):
            messages.append(turn)
        messages.append({"role": "user", "content": user_message})

        try:
            response = ollama.chat(model=self.model, messages=messages)
            reply = response["message"]["content"]
        except Exception as exc:
            log.error("Ollama inference failed: %s", exc)
            reply = (
                "I ran into a problem reaching the local model. "
                "Make sure Ollama is running and the model is pulled."
            )

        self.memory.add_turn("user", user_message)
        self.memory.add_turn("assistant", reply)
        self.memory.save()
        return reply

    # ── Public API ────────────────────────────────────────────────────────────

    def chat(self, message: str) -> str:
        return self._infer(message)

    def draft(self, prompt: str) -> str:
        extra = (
            "The user wants a creative draft or brainstorm. "
            "Think broadly, then provide structured ideas with brief explanations."
        )
        return self._infer(prompt, extra_system=extra)

    def complete(self, prompt: str, stop: Optional[list] = None) -> str:
        """Raw completion — used internally by the generator."""
        kb_ctx = self._get_knowledge_context(prompt[:300])
        full_prompt = f"{kb_ctx}\n\n{prompt}" if kb_ctx else prompt
        try:
            response = ollama.generate(
                model=self.model,
                prompt=full_prompt,
                options={"stop": stop or []},
            )
            return response.get("response", "")
        except Exception as exc:
            log.error("Ollama generate failed: %s", exc)
            return ""

    def set_model(self, model: str) -> None:
        if model not in SUPPORTED_MODELS:
            log.warning("Unknown model '%s'. Proceeding anyway.", model)
        self.model = model
        log.info("Model switched to %s", model)
