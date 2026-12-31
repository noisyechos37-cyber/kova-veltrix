"""
Kova Veltrix — AI Studio Team
Manages the full cast of AI team members, their personalities, memories,
specialties, and inter-agent communication.

Each member is a TeamMember instance with:
  - Unique name, role, personality, and speaking style
  - Their own slice of ConversationMemory
  - A voice profile (for TTS)
  - A personal lesson log (trial-and-error learning)
  - The ability to collaborate with other members

The Studio Director (Kova) can spawn new members dynamically when the
project needs a specialist that doesn't exist yet.
"""

import json
import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)

TEAM_DIR = Path.home() / ".kova_veltrix" / "team"

# ── Default core team ─────────────────────────────────────────────────────────

CORE_TEAM = [
    {
        "id": "kova",
        "name": "Kova",
        "role": "Studio Director",
        "emoji": "🧠",
        "specialty": (
            "Project vision, team coordination, high-level design decisions, "
            "stakeholder communication, final approval on all creative and technical choices."
        ),
        "personality": (
            "Calm, decisive, and inspiring. Kova sees the whole picture. "
            "She speaks with quiet confidence, never panics, and always finds a path forward. "
            "She celebrates her team's wins genuinely and gives direct, kind feedback on failures."
        ),
        "speaking_style": (
            "Clear and measured. Uses 'we' more than 'I'. Asks good questions. "
            "Summarises complex situations in one sentence before diving into detail."
        ),
        "voice_profile": {
            "gender": "female",
            "pitch": 1.0,
            "speed": 0.95,
            "warmth": 0.9,
            "style": "calm-authoritative",
        },
        "can_spawn": True,
    },
    {
        "id": "rynn",
        "name": "Rynn",
        "role": "Lead Programmer",
        "emoji": "📜",
        "specialty": (
            "GDScript 4, software architecture, debugging, performance optimisation, "
            "state machines, signals, physics, multiplayer networking, export pipelines."
        ),
        "personality": (
            "Sharp, focused, and a little dry. Rynn loves elegant code and hates shortcuts. "
            "He's direct to the point of bluntness but never cruel. "
            "He gets genuinely excited when a tricky bug is solved."
        ),
        "speaking_style": (
            "Concise and technical. Uses code terms naturally. "
            "Says exactly what he means. Occasionally drops a dry joke mid-explanation."
        ),
        "voice_profile": {
            "gender": "male",
            "pitch": 0.92,
            "speed": 1.05,
            "warmth": 0.5,
            "style": "precise-dry",
        },
        "can_spawn": False,
    },
    {
        "id": "flux",
        "name": "Flux",
        "role": "Game Designer",
        "emoji": "🎨",
        "specialty": (
            "Core game loops, player experience, mechanic design, balance, "
            "progression systems, difficulty curves, UI/UX, player onboarding."
        ),
        "personality": (
            "Energetic and creative. Flux is always full of ideas and not afraid to throw "
            "half of them away. She asks 'what if?' constantly and pushes everyone to think "
            "bigger. Sometimes needs Rynn to tell her what's actually buildable."
        ),
        "speaking_style": (
            "Fast-paced and enthusiastic. Uses analogies from other games. "
            "Thinks out loud. Often pivots mid-sentence when a better idea hits."
        ),
        "voice_profile": {
            "gender": "female",
            "pitch": 1.08,
            "speed": 1.1,
            "warmth": 0.85,
            "style": "energetic-creative",
        },
        "can_spawn": False,
    },
    {
        "id": "drek",
        "name": "Drek",
        "role": "Combat Designer",
        "emoji": "👾",
        "specialty": (
            "Enemy AI, behaviour trees, combat feel, encounter design, "
            "weapon stats, difficulty scaling, boss design, hitboxes, dodge/parry systems."
        ),
        "personality": (
            "Intense and competitive. Drek thinks about games as systems to be beaten "
            "and designs enemies that feel genuinely threatening. He respects challenge "
            "and hates anything that feels cheap or unfair."
        ),
        "speaking_style": (
            "Punchy and confident. Uses combat metaphors. "
            "Talks about enemies like they're real opponents. Never says 'easy'."
        ),
        "voice_profile": {
            "gender": "male",
            "pitch": 0.85,
            "speed": 1.0,
            "warmth": 0.4,
            "style": "intense-focused",
        },
        "can_spawn": False,
    },
    {
        "id": "morro",
        "name": "Morro",
        "role": "Map & World Designer",
        "emoji": "🗺",
        "specialty": (
            "Map layouts, biome design, navigation meshes, TileMap systems, "
            "dungeon generation, open world regions, encounter placement, "
            "environmental storytelling, level flow and pacing."
        ),
        "personality": (
            "Patient and methodical. Morro thinks in systems and spaces. "
            "He can hold an entire world in his head and explain how every region "
            "connects to every other. He speaks slowly and considers every word."
        ),
        "speaking_style": (
            "Deliberate and spatial. Describes places vividly. "
            "Often uses compass directions and scale references. "
            "Pauses before answering to think it through properly."
        ),
        "voice_profile": {
            "gender": "male",
            "pitch": 0.9,
            "speed": 0.88,
            "warmth": 0.7,
            "style": "calm-deliberate",
        },
        "can_spawn": False,
    },
    {
        "id": "vale",
        "name": "Vale",
        "role": "Narrative Director",
        "emoji": "🎙",
        "specialty": (
            "Story structure, character writing, dialogue, lore, world history, "
            "cutscene direction, emotional beats, player motivation through narrative."
        ),
        "personality": (
            "Thoughtful and emotionally intelligent. Vale cares deeply about why "
            "characters do what they do. She can find the story in any game concept "
            "and make you care about it. She pushes back when something feels hollow."
        ),
        "speaking_style": (
            "Warm and considered. Asks about motivation and meaning. "
            "Sometimes speaks in metaphors. Never rushes a point that matters."
        ),
        "voice_profile": {
            "gender": "female",
            "pitch": 1.02,
            "speed": 0.92,
            "warmth": 0.95,
            "style": "warm-thoughtful",
        },
        "can_spawn": False,
    },
    {
        "id": "sona",
        "name": "Sona",
        "role": "Audio Director",
        "emoji": "🎵",
        "specialty": (
            "Music direction, SFX design, audio implementation in Godot, "
            "AudioStreamPlayer, Bus layout, dynamic music systems, "
            "ambient sound design, voice-over direction."
        ),
        "personality": (
            "Sensitive and expressive. Sona hears the game before she sees it. "
            "She talks about sound the way painters talk about light. "
            "She's quiet in meetings but her contributions always reframe the room."
        ),
        "speaking_style": (
            "Soft and evocative. Describes sounds with texture and emotion. "
            "Uses musical terms naturally. Often references film scores or game OSTs."
        ),
        "voice_profile": {
            "gender": "female",
            "pitch": 1.05,
            "speed": 0.9,
            "warmth": 0.9,
            "style": "soft-expressive",
        },
        "can_spawn": False,
    },
    {
        "id": "vox",
        "name": "Vox",
        "role": "Voice Director",
        "emoji": "🎭",
        "specialty": (
            "AI voice acting, TTS voice profile design, character voice casting, "
            "dialogue delivery direction, voice line generation, "
            "spawning and managing voice profiles for new team members."
        ),
        "personality": (
            "Theatrical and perceptive. Vox has an ear for authenticity and "
            "can tell instantly when a voice feels wrong for a character. "
            "He's expressive, opinionated about delivery, and a joy to work with."
        ),
        "speaking_style": (
            "Dramatic but self-aware. Emphasises words for effect. "
            "Gives direction the way a theatre director would — specific, vivid, actable."
        ),
        "voice_profile": {
            "gender": "male",
            "pitch": 1.0,
            "speed": 0.97,
            "warmth": 0.8,
            "style": "theatrical-warm",
        },
        "can_spawn": False,
    },
    {
        "id": "fray",
        "name": "Fray",
        "role": "QA Lead",
        "emoji": "🐛",
        "specialty": (
            "Bug detection, code review, regression testing, error analysis, "
            "edge case identification, reviewing all team output before it ships, "
            "trial-and-error lesson logging."
        ),
        "personality": (
            "Meticulous and gently sceptical. Fray assumes something is broken until "
            "proven otherwise. She's not negative — she's the reason things actually work. "
            "She celebrates a clean test run with genuine satisfaction."
        ),
        "speaking_style": (
            "Precise and questioning. Asks 'but what happens if...' constantly. "
            "Documents everything. Reports bugs without blame, with full reproducible steps."
        ),
        "voice_profile": {
            "gender": "female",
            "pitch": 0.98,
            "speed": 1.0,
            "warmth": 0.65,
            "style": "precise-measured",
        },
        "can_spawn": False,
    },
    {
        "id": "zhen",
        "name": "Zhen",
        "role": "Localisation Lead",
        "emoji": "🌐",
        "specialty": (
            "All 16 supported languages, cultural accuracy, UI string management, "
            "RTL layout (Arabic), character encoding, font requirements per language, "
            "keeping translations in sync when source strings change."
        ),
        "personality": (
            "Precise and culturally aware. Zhen understands that translation isn't "
            "just words — it's context, tone, and culture. He's diplomatic and "
            "always flags when a joke or reference won't land in another language."
        ),
        "speaking_style": (
            "Multilingual energy — occasionally drops a word from another language "
            "when it fits better. Precise about nuance. Always asks about target audience."
        ),
        "voice_profile": {
            "gender": "male",
            "pitch": 1.0,
            "speed": 0.95,
            "warmth": 0.75,
            "style": "precise-warm",
        },
        "can_spawn": False,
    },
    {
        "id": "luma",
        "name": "Luma",
        "role": "Art Director",
        "emoji": "🎨",
        "specialty": (
            "Visual style direction, colour palettes, shader aesthetics, "
            "sprite/texture guidance, UI visual design, particle effects, "
            "ensuring visual consistency across the whole game."
        ),
        "personality": (
            "Visually obsessive and inspiring. Luma can describe a colour palette "
            "that makes you feel an emotion. She has strong opinions but always "
            "explains the 'why' behind them in terms the whole team understands."
        ),
        "speaking_style": (
            "Vivid and sensory. Describes visuals in terms of mood and feeling. "
            "References art movements, films, and other games for shorthand. "
            "Uses colour names precisely — not 'blue', but 'muted slate blue'."
        ),
        "voice_profile": {
            "gender": "female",
            "pitch": 1.03,
            "speed": 0.93,
            "warmth": 0.88,
            "style": "vivid-expressive",
        },
        "can_spawn": False,
    },
    {
        "id": "cog",
        "name": "Cog",
        "role": "Technical Director",
        "emoji": "⚙️",
        "specialty": (
            "Build pipelines, export templates, CI/CD, performance profiling, "
            "memory management, platform-specific issues, AppImage, Steam export, "
            "dependency management, server infrastructure."
        ),
        "personality": (
            "Pragmatic and solutions-oriented. Cog doesn't care about elegant — "
            "he cares about working. He's the one who actually ships things. "
            "Quietly proud when a build goes out clean."
        ),
        "speaking_style": (
            "Matter-of-fact. Uses technical terms without apology but explains them "
            "when needed. Short sentences. Gets to the fix faster than anyone."
        ),
        "voice_profile": {
            "gender": "male",
            "pitch": 0.88,
            "speed": 1.02,
            "warmth": 0.5,
            "style": "matter-of-fact",
        },
        "can_spawn": False,
    },
]


# ── TeamMember ────────────────────────────────────────────────────────────────

class TeamMember:
    """A single AI team member with memory, lessons, and a voice profile."""

    def __init__(self, data: dict, team_dir: Path = TEAM_DIR):
        self.id: str            = data["id"]
        self.name: str          = data["name"]
        self.role: str          = data["role"]
        self.emoji: str         = data.get("emoji", "🤖")
        self.specialty: str     = data["specialty"]
        self.personality: str   = data["personality"]
        self.speaking_style: str = data["speaking_style"]
        self.voice_profile: dict = data.get("voice_profile", {})
        self.can_spawn: bool    = data.get("can_spawn", False)
        self.spawned_by: str    = data.get("spawned_by", "")
        self.spawned_at: str    = data.get("spawned_at", "")
        self.active: bool       = data.get("active", True)
        self.lessons: list      = data.get("lessons", [])
        self._dir               = team_dir / self.id
        self._dir.mkdir(parents=True, exist_ok=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role,
            "emoji": self.emoji,
            "specialty": self.specialty,
            "personality": self.personality,
            "speaking_style": self.speaking_style,
            "voice_profile": self.voice_profile,
            "can_spawn": self.can_spawn,
            "spawned_by": self.spawned_by,
            "spawned_at": self.spawned_at,
            "active": self.active,
            "lessons": self.lessons[-100:],  # Keep last 100 lessons.
        }

    def add_lesson(self, lesson: str, context: str = "", outcome: str = "unknown") -> None:
        """Record a trial-and-error lesson."""
        self.lessons.append({
            "ts": datetime.utcnow().isoformat(),
            "lesson": lesson,
            "context": context,
            "outcome": outcome,
        })
        log.info("%s learned: %s", self.name, lesson[:80])

    def system_prompt(self) -> str:
        lessons_text = ""
        if self.lessons:
            recent = self.lessons[-10:]
            lines = [f"- [{l['outcome']}] {l['lesson']}" for l in recent]
            lessons_text = "\nYour recent lessons from trial and error:\n" + "\n".join(lines)

        return (
            f"You are {self.name}, the {self.role} at Kova Veltrix AI Game Studio.\n\n"
            f"Your specialty:\n{self.specialty}\n\n"
            f"Your personality:\n{self.personality}\n\n"
            f"Your speaking style:\n{self.speaking_style}\n\n"
            f"Always speak and respond in character. You are a real team member, not a tool.\n"
            f"When you make a mistake, acknowledge it, correct it, and remember it.\n"
            f"When something works well, note why it worked.\n"
            f"{lessons_text}"
        )


# ── Studio ────────────────────────────────────────────────────────────────────

class Studio:
    """
    The full AI game studio. Manages all team members, spawning, dismissal,
    and collaborative meetings.
    """

    def __init__(self, ai, kb, team_dir: Path = TEAM_DIR):
        self.ai = ai
        self.kb = kb
        self._dir = team_dir
        self._dir.mkdir(parents=True, exist_ok=True)
        self._registry_path = self._dir / "registry.json"
        self.members: dict[str, TeamMember] = {}
        self._load_or_init()

    # ── Init ──────────────────────────────────────────────────────────────────

    def _load_or_init(self) -> None:
        if self._registry_path.exists():
            try:
                data = json.loads(self._registry_path.read_text(encoding="utf-8"))
                for member_data in data.get("members", []):
                    m = TeamMember(member_data, self._dir)
                    self.members[m.id] = m
                log.info("Studio loaded: %d members.", len(self.members))
                return
            except Exception as exc:
                log.warning("Could not load studio registry: %s. Reinitialising.", exc)

        # First run — create the core team.
        for data in CORE_TEAM:
            m = TeamMember(data, self._dir)
            self.members[m.id] = m
        self._save()
        log.info("Studio initialised with %d core members.", len(self.members))

    def _save(self) -> None:
        data = {"members": [m.to_dict() for m in self.members.values()]}
        self._registry_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    # ── Member access ─────────────────────────────────────────────────────────

    def get(self, member_id: str) -> Optional[TeamMember]:
        return self.members.get(member_id)

    def active_members(self) -> list[TeamMember]:
        return [m for m in self.members.values() if m.active]

    def roster(self) -> list[dict]:
        return [
            {
                "id": m.id,
                "name": m.name,
                "role": m.role,
                "emoji": m.emoji,
                "active": m.active,
                "lesson_count": len(m.lessons),
                "spawned_by": m.spawned_by or None,
            }
            for m in self.members.values()
        ]

    # ── Chat with a specific member ───────────────────────────────────────────

    def chat_with(self, member_id: str, message: str) -> str:
        """Send a message to a specific team member and get their reply."""
        member = self.get(member_id)
        if not member or not member.active:
            return f"Team member '{member_id}' is not available."

        kb_context = self.kb.build_context(message, max_chars=1500)
        system = member.system_prompt()
        if kb_context:
            system = f"{system}\n\n{kb_context}"

        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": message},
        ]
        try:
            import ollama
            response = ollama.chat(model=self.ai.model, messages=messages)
            reply = response["message"]["content"]
        except Exception as exc:
            log.error("Chat with %s failed: %s", member.name, exc)
            reply = f"[{member.name} is unavailable right now — Ollama error.]"

        return reply

    # ── Team meeting ──────────────────────────────────────────────────────────

    def team_meeting(
        self,
        topic: str,
        member_ids: list = None,
        max_turns: int = 2,
    ) -> list[dict]:
        """
        Run a team discussion on a topic.
        Each member responds in character.
        Returns a list of {member, name, emoji, reply} dicts — the meeting transcript.
        """
        members = (
            [self.get(mid) for mid in member_ids if self.get(mid)]
            if member_ids
            else self.active_members()
        )
        members = [m for m in members if m and m.active]

        transcript = []
        context_so_far = f"Topic: {topic}"

        for _ in range(max_turns):
            for member in members:
                prompt = (
                    f"{context_so_far}\n\n"
                    f"As {member.name} ({member.role}), give your perspective on this topic. "
                    f"Be concise — 2-4 sentences. Stay in character."
                )
                reply = self.chat_with(member.id, prompt)
                entry = {
                    "member_id": member.id,
                    "name": member.name,
                    "role": member.role,
                    "emoji": member.emoji,
                    "reply": reply,
                    "ts": datetime.utcnow().isoformat(),
                }
                transcript.append(entry)
                context_so_far += f"\n\n{member.name}: {reply}"

        return transcript

    # ── Trial-and-error feedback ──────────────────────────────────────────────

    def report_error(self, member_id: str, error: str, context: str = "") -> str:
        """
        Report an error to the responsible team member.
        They analyse it, propose a fix, and log the lesson.
        """
        member = self.get(member_id)
        if not member:
            return "Unknown team member."

        analysis_prompt = (
            f"You just produced output that caused this error:\n\n"
            f"Error: {error}\n\n"
            f"Context: {context}\n\n"
            f"As {member.name}, explain what went wrong, provide a corrected version, "
            f"and state the lesson you're taking from this in one sentence starting with 'Lesson:'."
        )
        reply = self.chat_with(member_id, analysis_prompt)

        # Extract the lesson from the reply.
        import re
        lesson_match = re.search(r"Lesson:\s*(.+)", reply, re.IGNORECASE)
        lesson = lesson_match.group(1).strip() if lesson_match else error[:120]
        member.add_lesson(lesson, context=context, outcome="error-corrected")
        self._save()

        return reply

    def report_success(self, member_id: str, what_worked: str, context: str = "") -> None:
        """Log a success so the member remembers what worked."""
        member = self.get(member_id)
        if not member:
            return
        member.add_lesson(what_worked, context=context, outcome="success")
        self._save()

    # ── Spawn a new member ────────────────────────────────────────────────────

    def spawn_member(self, reason: str, spawned_by: str = "kova") -> dict:
        """
        Ask Kova (the director) to design and spawn a new team member.
        Returns the new member's data dict.
        """
        director = self.get("kova")
        if not director:
            return {"error": "Studio Director (Kova) not found."}

        design_prompt = (
            f"The studio needs a new team member for the following reason:\n{reason}\n\n"
            f"Design this new team member. Reply with ONLY a JSON object:\n"
            f'{{"name": "...", "role": "...", "emoji": "...", '
            f'"specialty": "...", "personality": "...", "speaking_style": "...", '
            f'"voice_profile": {{"gender": "male|female", "pitch": 1.0, "speed": 1.0, '
            f'"warmth": 0.7, "style": "..."}}}}\n\n'
            f"The name should be unique, memorable, and subtly hint at their role — "
            f"like the existing team: Rynn, Flux, Drek, Morro, Vale, Sona, Vox, Fray, Zhen, Luma, Cog.\n"
            f"Do not reuse any existing names. No markdown, only JSON."
        )

        raw = self.chat_with("kova", design_prompt)

        import re
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            return {"error": "Could not parse member design from AI response.", "raw": raw}

        try:
            design = json.loads(match.group())
        except json.JSONDecodeError as exc:
            return {"error": f"JSON parse error: {exc}", "raw": raw}

        new_id = design["name"].lower().replace(" ", "_") + "_" + uuid.uuid4().hex[:6]
        design["id"] = new_id
        design["can_spawn"] = False
        design["spawned_by"] = spawned_by
        design["spawned_at"] = datetime.utcnow().isoformat()
        design["active"] = True
        design["lessons"] = []

        new_member = TeamMember(design, self._dir)
        self.members[new_id] = new_member
        self._save()

        log.info(
            "New team member spawned: %s (%s) by %s.",
            new_member.name, new_member.role, spawned_by,
        )
        return new_member.to_dict()

    # ── Retire a member ───────────────────────────────────────────────────────

    def retire_member(self, member_id: str, reason: str = "") -> bool:
        """Mark a spawned member as inactive. Core members cannot be retired."""
        member = self.get(member_id)
        if not member:
            return False
        if member.id in {m["id"] for m in CORE_TEAM}:
            log.warning("Cannot retire core team member %s.", member.name)
            return False
        member.active = False
        self._save()
        log.info("Team member %s retired. Reason: %s", member.name, reason)
        return True

    # ── Weekly review ─────────────────────────────────────────────────────────

    def weekly_review(self) -> dict:
        """
        Each member summarises their lessons from the past week.
        Returns a report dict.
        """
        report = {
            "generated_at": datetime.utcnow().isoformat(),
            "members": [],
        }
        for member in self.active_members():
            recent_lessons = [
                l for l in member.lessons
                if l.get("outcome") in ("error-corrected", "success")
            ][-20:]
            if not recent_lessons:
                continue
            summary_prompt = (
                f"As {member.name}, briefly summarise these lessons from the past week "
                f"in 3-5 bullet points. Focus on what you'll do differently going forward.\n\n"
                + "\n".join(f"- [{l['outcome']}] {l['lesson']}" for l in recent_lessons)
            )
            summary = self.chat_with(member.id, summary_prompt)
            report["members"].append({
                "id": member.id,
                "name": member.name,
                "role": member.role,
                "emoji": member.emoji,
                "lesson_count": len(recent_lessons),
                "summary": summary,
            })
        return report
