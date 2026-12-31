"""
Kova Veltrix — Flask HTTP server
Exposes all AI, generation, learning, and self-update endpoints
consumed by the Godot plugin and the CLI.
"""

from flask import Flask, request, jsonify
from core.ai import KovaAI
from core.generator import GameGenerator
from core.memory import ConversationMemory
from core.voice import VoiceInput
from core.knowledge import KnowledgeBase
from core.crawler import WebCrawler
from core.self_updater import SelfUpdater
from core.teacher import Teacher
from core.team import Studio
from core.voice_director import VoiceDirector
import logging
import traceback

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

app = Flask(__name__)

# ── Initialise subsystems ────────────────────────────────────────────────────
memory         = ConversationMemory()
ai             = KovaAI(memory)
generator      = GameGenerator(ai, memory)
voice          = VoiceInput()
kb             = KnowledgeBase()
crawler        = WebCrawler(kb, ai)
updater        = SelfUpdater()
teacher        = Teacher(ai, kb, crawler, updater)
studio         = Studio(ai, kb)
voice_director = VoiceDirector()

# Wire knowledge base into AI for context injection.
ai.set_knowledge_base(kb)

# Start background learning immediately.
crawler.start_background_crawl(interval_seconds=3600)

# ── Helpers ───────────────────────────────────────────────────────────────────

def _ok(data: dict) -> tuple:
    return jsonify({"status": "ok", **data}), 200


def _err(msg: str, code: int = 500) -> tuple:
    log.error(msg)
    return jsonify({"status": "error", "message": msg}), code


# ── Status ────────────────────────────────────────────────────────────────────

@app.route("/status", methods=["GET"])
def status():
    return _ok({
        "engine": "Kova Veltrix",
        "version": "0.1.0",
        "model": ai.model,
        "language": memory.language,
        "ai_name": memory.ai_name,
        "philosophy": memory.philosophy,
        "knowledge": kb.stats(),
    })


# ── Chat ──────────────────────────────────────────────────────────────────────

@app.route("/chat", methods=["POST"])
def chat():
    try:
        body = request.get_json(force=True) or {}
        message = body.get("message", "").strip()
        if not message:
            return _err("'message' field is required.", 400)
        # Enrich message with learned knowledge before sending to AI.
        enriched = teacher.enrich_prompt(message)
        reply = ai.chat(enriched)
        return _ok({"reply": reply})
    except Exception:
        return _err(traceback.format_exc())


# ── Draft ─────────────────────────────────────────────────────────────────────

@app.route("/draft", methods=["POST"])
def draft():
    try:
        body = request.get_json(force=True) or {}
        prompt = body.get("prompt", "").strip()
        if not prompt:
            return _err("'prompt' field is required.", 400)
        result = ai.draft(teacher.enrich_prompt(prompt))
        return _ok({"draft": result})
    except Exception:
        return _err(traceback.format_exc())


# ── Generation ────────────────────────────────────────────────────────────────

@app.route("/generate/script", methods=["POST"])
def generate_script():
    try:
        body = request.get_json(force=True) or {}
        description = body.get("description", "").strip()
        context = body.get("context", "")
        if not description:
            return _err("'description' field is required.", 400)
        kb_context = kb.build_context(description, max_chars=2000)
        script = generator.generate_gdscript(description, context + "\n\n" + kb_context)
        return _ok({"script": script})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/generate/scene", methods=["POST"])
def generate_scene():
    try:
        body = request.get_json(force=True) or {}
        description = body.get("description", "").strip()
        if not description:
            return _err("'description' field is required.", 400)
        scene = generator.generate_scene(description)
        return _ok({"scene": scene})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/generate/game", methods=["POST"])
def generate_game():
    try:
        body = request.get_json(force=True) or {}
        concept = body.get("concept", "").strip()
        if not concept:
            return _err("'concept' field is required.", 400)
        plan = generator.generate_game_plan(concept)
        return _ok({"plan": plan})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/generate/enemy", methods=["POST"])
def generate_enemy():
    try:
        body = request.get_json(force=True) or {}
        description = body.get("description", "").strip()
        if not description:
            return _err("'description' field is required.", 400)
        enemy = generator.generate_enemy(description)
        return _ok({"enemy": enemy})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/generate/weapon", methods=["POST"])
def generate_weapon():
    try:
        body = request.get_json(force=True) or {}
        description = body.get("description", "").strip()
        if not description:
            return _err("'description' field is required.", 400)
        weapon = generator.generate_weapon(description)
        return _ok({"weapon": weapon})
    except Exception:
        return _err(traceback.format_exc())


# ── Philosophy / Language / AI Name ──────────────────────────────────────────

@app.route("/philosophy", methods=["POST"])
def philosophy():
    try:
        body = request.get_json(force=True) or {}
        value = body.get("philosophy", "").strip()
        if not value:
            return _err("'philosophy' field is required.", 400)
        memory.set_philosophy(value)
        ai.refresh_system_prompt()
        return _ok({"philosophy": memory.philosophy})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/language", methods=["POST"])
def language():
    try:
        body = request.get_json(force=True) or {}
        value = body.get("language", "").strip()
        if not value:
            return _err("'language' field is required.", 400)
        memory.set_language(value)
        return _ok({"language": memory.language})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/ai_name", methods=["POST"])
def ai_name():
    try:
        body = request.get_json(force=True) or {}
        value = body.get("name", "").strip()
        if not value:
            return _err("'name' field is required.", 400)
        memory.set_ai_name(value)
        ai.refresh_system_prompt()
        return _ok({"ai_name": memory.ai_name})
    except Exception:
        return _err(traceback.format_exc())


# ── Learning endpoints ────────────────────────────────────────────────────────

@app.route("/teach", methods=["POST"])
def teach():
    """
    Directly teach Kova something.
    Body: {"instruction": "...", "topic": "optional topic"}
    Kova stores it, optionally searches the web to expand on it,
    and optionally updates its own files.
    """
    try:
        body = request.get_json(force=True) or {}
        instruction = body.get("instruction", "").strip()
        topic = body.get("topic", "user-taught").strip()
        if not instruction:
            return _err("'instruction' field is required.", 400)
        result = teacher.teach(instruction, topic=topic)
        return _ok({"result": result})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/learn/topic", methods=["POST"])
def learn_topic():
    """
    Tell Kova to search the web and learn about a topic right now.
    Body: {"topic": "GDScript state machines", "max_pages": 5}
    """
    try:
        body = request.get_json(force=True) or {}
        topic = body.get("topic", "").strip()
        max_pages = int(body.get("max_pages", 5))
        if not topic:
            return _err("'topic' field is required.", 400)
        result = teacher.learn_topic(topic, max_pages=max_pages)
        return _ok(result)
    except Exception:
        return _err(traceback.format_exc())


@app.route("/learn/url", methods=["POST"])
def learn_url():
    """
    Tell Kova to crawl a specific URL and learn from it.
    Body: {"url": "https://docs.godotengine.org/...", "topic": "signals"}
    """
    try:
        body = request.get_json(force=True) or {}
        url = body.get("url", "").strip()
        topic = body.get("topic", "user-provided-url").strip()
        if not url:
            return _err("'url' field is required.", 400)
        result = teacher.learn_from_url(url, topic=topic)
        return _ok(result)
    except Exception:
        return _err(traceback.format_exc())


@app.route("/knowledge/search", methods=["POST"])
def knowledge_search():
    """
    Search Kova's knowledge base.
    Body: {"query": "pathfinding A*", "top_k": 5}
    """
    try:
        body = request.get_json(force=True) or {}
        query = body.get("query", "").strip()
        top_k = int(body.get("top_k", 5))
        if not query:
            return _err("'query' field is required.", 400)
        hits = kb.search(query, top_k=top_k)
        results = []
        for score, meta in hits:
            snippet = kb.get_content(meta["id"])[:400]
            results.append({"score": score, "meta": meta, "snippet": snippet})
        return _ok({"results": results, "total_hits": len(results)})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/knowledge/stats", methods=["GET"])
def knowledge_stats():
    return _ok({"stats": kb.stats(), "topics": kb.all_topics()})


# ── Self-update ───────────────────────────────────────────────────────────────

@app.route("/self_update", methods=["POST"])
def self_update():
    """
    Tell Kova to update one of its own files.
    Body: {"file": "core/generator.py", "content": "...", "reason": "..."}
    Requires KOVA_GITHUB_TOKEN to be set for the push to work.
    """
    try:
        body = request.get_json(force=True) or {}
        file_path = body.get("file", "").strip()
        content   = body.get("content", "")
        reason    = body.get("reason", "Manual update via API.").strip()
        if not file_path or not content:
            return _err("'file' and 'content' fields are required.", 400)
        result = updater.update_file(file_path, content, reason=reason)
        return _ok({"update_result": result})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/self_update/knowledge_snapshot", methods=["POST"])
def push_knowledge_snapshot():
    """Push the current knowledge snapshot to GitHub."""
    try:
        result = updater.update_knowledge_snapshot(kb.stats())
        return _ok({"update_result": result})
    except Exception:
        return _err(traceback.format_exc())


# ── Feedback ──────────────────────────────────────────────────────────────────

@app.route("/feedback", methods=["POST"])
def feedback():
    try:
        body = request.get_json(force=True) or {}
        prompt   = body.get("prompt", "").strip()
        response = body.get("response", "").strip()
        rating   = body.get("rating", 0)
        comment  = body.get("comment", "")
        if not prompt or not response:
            return _err("'prompt' and 'response' fields are required.", 400)
        from core.lora import KovaLoRA
        lora = KovaLoRA()
        lora.collect_feedback(prompt, response, int(rating), comment)
        # High-rated responses also go into the knowledge base.
        if int(rating) >= 4:
            kb.add(
                content=f"Q: {prompt}\n\nA: {response}",
                source="user-feedback",
                topic="high-quality-responses",
                tags=["feedback", "high-rating"],
            )
        return _ok({"recorded": True})
    except Exception:
        return _err(traceback.format_exc())


# ── Voice ─────────────────────────────────────────────────────────────────────

@app.route("/voice/start", methods=["POST"])
def voice_start():
    try:
        voice.start()
        return _ok({"recording": True})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/voice/stop", methods=["POST"])
def voice_stop():
    try:
        transcript = voice.stop_and_transcribe()
        return _ok({"transcript": transcript})
    except Exception:
        return _err(traceback.format_exc())


# ── Team endpoints ────────────────────────────────────────────────────────────

@app.route("/team/roster", methods=["GET"])
def team_roster():
    """List all team members."""
    return _ok({"roster": studio.roster()})


@app.route("/team/chat", methods=["POST"])
def team_chat():
    """
    Chat with a specific team member.
    Body: {"member_id": "rynn", "message": "How should I structure my player script?"}
    """
    try:
        body = request.get_json(force=True) or {}
        member_id = body.get("member_id", "").strip()
        message   = body.get("message", "").strip()
        if not member_id or not message:
            return _err("'member_id' and 'message' are required.", 400)
        reply = studio.chat_with(member_id, message)
        member = studio.get(member_id)
        return _ok({
            "member_id": member_id,
            "name": member.name if member else member_id,
            "emoji": member.emoji if member else "🤖",
            "reply": reply,
        })
    except Exception:
        return _err(traceback.format_exc())


@app.route("/team/meeting", methods=["POST"])
def team_meeting():
    """
    Run a team meeting on a topic.
    Body: {"topic": "How should we design the first boss?", "member_ids": ["drek","flux","vale"]}
    Omit member_ids to include the whole team.
    """
    try:
        body       = request.get_json(force=True) or {}
        topic      = body.get("topic", "").strip()
        member_ids = body.get("member_ids", None)
        max_turns  = int(body.get("max_turns", 1))
        if not topic:
            return _err("'topic' is required.", 400)
        transcript = studio.team_meeting(topic, member_ids=member_ids, max_turns=max_turns)
        return _ok({"topic": topic, "transcript": transcript})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/team/spawn", methods=["POST"])
def team_spawn():
    """
    Ask Kova to spawn a new AI team member.
    Body: {"reason": "We need a shader specialist for our visual effects system."}
    """
    try:
        body   = request.get_json(force=True) or {}
        reason = body.get("reason", "").strip()
        if not reason:
            return _err("'reason' is required.", 400)
        result = studio.spawn_member(reason)
        return _ok({"new_member": result})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/team/retire", methods=["POST"])
def team_retire():
    """
    Retire a spawned team member.
    Body: {"member_id": "shader_spec_a1b2c3", "reason": "Project complete."}
    """
    try:
        body      = request.get_json(force=True) or {}
        member_id = body.get("member_id", "").strip()
        reason    = body.get("reason", "")
        if not member_id:
            return _err("'member_id' is required.", 400)
        success = studio.retire_member(member_id, reason=reason)
        return _ok({"retired": success})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/team/error", methods=["POST"])
def team_error():
    """
    Report an error to a team member so they can fix it and learn from it.
    Body: {"member_id": "rynn", "error": "Invalid call to move_and_slide()", "context": "player.gd line 42"}
    """
    try:
        body      = request.get_json(force=True) or {}
        member_id = body.get("member_id", "rynn")
        error     = body.get("error", "").strip()
        context   = body.get("context", "")
        if not error:
            return _err("'error' is required.", 400)
        reply = studio.report_error(member_id, error, context)
        return _ok({"fix": reply})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/team/success", methods=["POST"])
def team_success():
    """
    Tell a team member something worked so they remember it.
    Body: {"member_id": "rynn", "what_worked": "Using CharacterBody2D with floor_snap_length fixed the jitter."}
    """
    try:
        body          = request.get_json(force=True) or {}
        member_id     = body.get("member_id", "").strip()
        what_worked   = body.get("what_worked", "").strip()
        context       = body.get("context", "")
        if not member_id or not what_worked:
            return _err("'member_id' and 'what_worked' are required.", 400)
        studio.report_success(member_id, what_worked, context)
        return _ok({"recorded": True})
    except Exception:
        return _err(traceback.format_exc())


@app.route("/team/weekly_review", methods=["GET"])
def team_weekly_review():
    """Get the weekly lesson summary from every team member."""
    try:
        report = studio.weekly_review()
        return _ok({"report": report})
    except Exception:
        return _err(traceback.format_exc())


# ── Voice endpoints ───────────────────────────────────────────────────────────

@app.route("/team/speak", methods=["POST"])
def team_speak():
    """
    Make a team member speak a line of text in their voice.
    Body: {"member_id": "vale", "text": "Every great story starts with a single honest moment."}
    Returns the path to the generated audio file.
    """
    try:
        body      = request.get_json(force=True) or {}
        member_id = body.get("member_id", "kova").strip()
        text      = body.get("text", "").strip()
        blocking  = body.get("blocking", False)
        if not text:
            return _err("'text' is required.", 400)
        member = studio.get(member_id)
        if not member:
            return _err(f"Team member '{member_id}' not found.", 404)
        audio_path = voice_director.speak(
            text=text,
            voice_profile=member.voice_profile,
            member_name=member.name,
            blocking=blocking,
        )
        return _ok({
            "member": member.name,
            "audio_path": str(audio_path) if audio_path else None,
            "played": audio_path is not None,
        })
    except Exception:
        return _err(traceback.format_exc())


@app.route("/team/meeting/spoken", methods=["POST"])
def team_meeting_spoken():
    """
    Run a team meeting and speak every line in each member's voice.
    Body: same as /team/meeting
    """
    try:
        body       = request.get_json(force=True) or {}
        topic      = body.get("topic", "").strip()
        member_ids = body.get("member_ids", None)
        if not topic:
            return _err("'topic' is required.", 400)
        transcript = studio.team_meeting(topic, member_ids=member_ids, max_turns=1)
        for entry in transcript:
            member = studio.get(entry["member_id"])
            if member:
                voice_director.speak(
                    text=entry["reply"],
                    voice_profile=member.voice_profile,
                    member_name=member.name,
                    blocking=True,  # Speak in sequence.
                )
        return _ok({"topic": topic, "transcript": transcript})
    except Exception:
        return _err(traceback.format_exc())


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    log.info("Starting Kova Veltrix server on http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)
