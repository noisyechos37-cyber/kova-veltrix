"""
Kova Veltrix — GameGenerator
Structured generation methods for GDScript, scenes, game plans, enemies, and weapons.
All output is routed through KovaAI so the philosophy and language settings apply.
"""

import logging
import json
import re

log = logging.getLogger(__name__)

# ── Prompt templates ──────────────────────────────────────────────────────────

_GDSCRIPT_TMPL = """\
You are an expert Godot 4 / GDScript 4 developer.
Write a complete, working GDScript 4 script for the following task:

{description}

Additional context:
{context}

Rules:
- Use GDScript 4 syntax (not GDScript 2).
- Include @tool or @icon only when necessary.
- Add concise comments explaining non-obvious logic.
- Do NOT include markdown fences — output only the raw .gd file content.
"""

_SCENE_TMPL = """\
You are a Godot 4 scene architect.
Describe a complete Godot 4 scene structure for the following:

{description}

Output a JSON object with this exact shape:
{{
  "scene_name": "<name>",
  "root_node": "<NodeType>",
  "children": [
    {{"name": "<child_name>", "type": "<NodeType>", "properties": {{}}, "children": []}}
  ],
  "scripts": [
    {{"node_path": "<path>", "script_hint": "<brief description of what the script should do>"}}
  ],
  "notes": "<any design notes>"
}}
Output only valid JSON — no markdown, no prose.
"""

_GAME_PLAN_TMPL = """\
You are a senior game designer and lead developer.
Create a comprehensive game development plan for the following concept:

{concept}

Include:
1. Game Overview (genre, core loop, target audience)
2. Key Features (5-8 bullet points)
3. Scene List (all major scenes / levels)
4. Core Systems (player, enemy AI, inventory, etc.)
5. GDScript Architecture (suggested node tree and script responsibilities)
6. Art Style & Audio Direction
7. Milestone Roadmap (alpha → beta → release)

Write clearly and concisely. Use headings and bullet points.
"""

_ENEMY_TMPL = """\
You are a Godot 4 game designer specialising in enemy design.
Design a detailed enemy for a game based on this description:

{description}

Provide:
1. Name & Lore (1-2 sentences)
2. Stats (HP, speed, damage, detection range, attack cooldown)
3. Behaviour (idle, patrol, alert, attack, retreat logic)
4. GDScript 4 class skeleton with state machine (use an enum for states)
5. Special Ability (optional but encouraged)
6. Drops / rewards

Output the GDScript class after the design notes. No markdown fences.
"""

_WEAPON_TMPL = """\
You are a Godot 4 game designer specialising in weapon systems.
Design a detailed weapon based on this description:

{description}

Provide:
1. Name & Flavour Text
2. Stats (damage, fire_rate, range, ammo_type, reload_time, spread)
3. Behaviour (hitscan vs projectile, AoE, special effects)
4. GDScript 4 class that extends either Node2D or Node3D as appropriate,
   implementing fire(), reload(), and _process(delta) methods.

Output the GDScript class after the design notes. No markdown fences.
"""


class GameGenerator:
    """Generates structured game-development content via KovaAI."""

    def __init__(self, ai, memory):
        self.ai = ai
        self.memory = memory

    # ── GDScript ──────────────────────────────────────────────────────────────

    def generate_gdscript(self, description: str, context: str = "") -> str:
        prompt = _GDSCRIPT_TMPL.format(description=description, context=context or "None provided.")
        raw = self.ai.complete(prompt)
        return self._strip_fences(raw)

    # ── Scene ─────────────────────────────────────────────────────────────────

    def generate_scene(self, description: str) -> dict:
        prompt = _SCENE_TMPL.format(description=description)
        raw = self.ai.complete(prompt)
        return self._parse_json(raw, fallback={"scene_name": "Unknown", "raw": raw})

    # ── Game plan ─────────────────────────────────────────────────────────────

    def generate_game_plan(self, concept: str) -> str:
        prompt = _GAME_PLAN_TMPL.format(concept=concept)
        return self.ai.complete(prompt)

    # ── Enemy ─────────────────────────────────────────────────────────────────

    def generate_enemy(self, description: str) -> str:
        prompt = _ENEMY_TMPL.format(description=description)
        raw = self.ai.complete(prompt)
        return self._strip_fences(raw)

    # ── Weapon ────────────────────────────────────────────────────────────────

    def generate_weapon(self, description: str) -> str:
        prompt = _WEAPON_TMPL.format(description=description)
        raw = self.ai.complete(prompt)
        return self._strip_fences(raw)

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _strip_fences(text: str) -> str:
        """Remove markdown code fences if the model included them anyway."""
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text, flags=re.MULTILINE)
        text = re.sub(r"```$", "", text, flags=re.MULTILINE)
        return text.strip()

    @staticmethod
    def _parse_json(text: str, fallback: dict) -> dict:
        """Extract the first JSON object from a string."""
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError as exc:
                log.warning("JSON parse error: %s", exc)
        return fallback
