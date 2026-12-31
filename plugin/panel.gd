@tool
extends Control

## Main Kova Veltrix dock panel.
## Handles chat, code generation, and all AI interactions.

var server_url: String = "http://localhost:5000"

@onready var _chat_log: RichTextLabel     = $VBox/ChatLog
@onready var _input: LineEdit             = $VBox/InputRow/Input
@onready var _send_btn: Button            = $VBox/InputRow/SendBtn
@onready var _gen_script_btn: Button      = $VBox/Toolbar/GenScriptBtn
@onready var _gen_scene_btn: Button       = $VBox/Toolbar/GenSceneBtn
@onready var _gen_game_btn: Button        = $VBox/Toolbar/GenGameBtn
@onready var _gen_enemy_btn: Button       = $VBox/Toolbar/GenEnemyBtn
@onready var _gen_weapon_btn: Button      = $VBox/Toolbar/GenWeaponBtn
@onready var _voice_btn: Button           = $VBox/Toolbar/VoiceBtn
@onready var _status_label: Label         = $VBox/StatusBar/StatusLabel
@onready var _theme_toggle: Button        = $VBox/Toolbar/ThemeToggle
@onready var _asset_browser: Control      = $VBox/AssetBrowser

var _http: HTTPRequest
var _voice_active: bool = false
var _pending_action: String = ""


func _ready() -> void:
	_http = HTTPRequest.new()
	add_child(_http)
	_http.request_completed.connect(_on_request_completed)

	_send_btn.pressed.connect(_on_send_pressed)
	_input.text_submitted.connect(func(_t): _on_send_pressed())
	_gen_script_btn.pressed.connect(func(): _prompt_and_generate("script"))
	_gen_scene_btn.pressed.connect(func(): _prompt_and_generate("scene"))
	_gen_game_btn.pressed.connect(func(): _prompt_and_generate("game"))
	_gen_enemy_btn.pressed.connect(func(): _prompt_and_generate("enemy"))
	_gen_weapon_btn.pressed.connect(func(): _prompt_and_generate("weapon"))
	_voice_btn.pressed.connect(_on_voice_pressed)
	_theme_toggle.pressed.connect(_on_theme_toggle)

	_set_status("Ready — Kova Veltrix v0.1.0")
	_ping_server()


# ── Server ping ───────────────────────────────────────────────────────────────

func _ping_server() -> void:
	_set_status("Connecting to AI server…")
	var err = _http.request(server_url + "/status")
	if err != OK:
		_set_status("⚠ Could not reach server. Is it running?")


# ── Chat ──────────────────────────────────────────────────────────────────────

func _on_send_pressed() -> void:
	var text := _input.text.strip_edges()
	if text.is_empty():
		return
	_append_message("You", text, Color(0.6, 0.9, 1.0))
	_input.clear()
	_pending_action = "chat"
	_post("/chat", {"message": text})


# ── Generation ────────────────────────────────────────────────────────────────

func _prompt_and_generate(action: String) -> void:
	var dialog := AcceptDialog.new()
	var label_map := {
		"script": "Describe the GDScript you need:",
		"scene":  "Describe the scene:",
		"game":   "Describe your game concept:",
		"enemy":  "Describe the enemy:",
		"weapon": "Describe the weapon:",
	}
	dialog.title = "Kova — Generate " + action.capitalize()
	var vbox := VBoxContainer.new()
	var lbl := Label.new()
	lbl.text = label_map.get(action, "Enter a description:")
	var edit := TextEdit.new()
	edit.custom_minimum_size = Vector2(400, 100)
	vbox.add_child(lbl)
	vbox.add_child(edit)
	dialog.add_child(vbox)
	add_child(dialog)
	dialog.popup_centered()
	await dialog.confirmed
	var desc := edit.text.strip_edges()
	dialog.queue_free()
	if desc.is_empty():
		return
	_pending_action = action
	_post("/generate/" + action, {"description": desc})


# ── Voice ─────────────────────────────────────────────────────────────────────

func _on_voice_pressed() -> void:
	if not _voice_active:
		_voice_active = true
		_voice_btn.text = "⏹ Stop"
		_pending_action = "voice_start"
		_post("/voice/start", {})
	else:
		_voice_active = false
		_voice_btn.text = "🎤 Voice"
		_pending_action = "voice_stop"
		_post("/voice/stop", {})


# ── Theme toggle ──────────────────────────────────────────────────────────────

func _on_theme_toggle() -> void:
	var toggle: ThemeToggle = _theme_toggle.get_node_or_null("ThemeToggleScript")
	if toggle:
		toggle.toggle()


# ── HTTP helpers ──────────────────────────────────────────────────────────────

func _post(endpoint: String, body: Dictionary) -> void:
	var json_body := JSON.stringify(body)
	var headers := ["Content-Type: application/json"]
	var err := _http.request(
		server_url + endpoint,
		headers,
		HTTPClient.METHOD_POST,
		json_body
	)
	if err != OK:
		_set_status("⚠ Request failed (error %d)" % err)


func _on_request_completed(
	result: int,
	response_code: int,
	_headers: PackedStringArray,
	body: PackedByteArray
) -> void:
	if result != HTTPRequest.RESULT_SUCCESS or response_code != 200:
		_set_status("⚠ Server error (HTTP %d)" % response_code)
		return

	var text := body.get_string_from_utf8()
	var parsed = JSON.parse_string(text)
	if parsed == null:
		_set_status("⚠ Invalid JSON from server.")
		return

	_handle_response(parsed)


func _handle_response(data: Dictionary) -> void:
	match _pending_action:
		"chat":
			_append_message("Kova", data.get("reply", ""), Color(0.8, 1.0, 0.7))
		"script":
			_show_code_dialog("Generated GDScript", data.get("script", ""))
		"scene":
			_show_code_dialog("Generated Scene", JSON.stringify(data.get("scene", {}), "\t"))
		"game":
			_show_code_dialog("Game Plan", data.get("plan", ""))
		"enemy":
			_show_code_dialog("Generated Enemy", data.get("enemy", ""))
		"weapon":
			_show_code_dialog("Generated Weapon", data.get("weapon", ""))
		"voice_stop":
			var transcript: String = data.get("transcript", "")
			if not transcript.is_empty():
				_input.text = transcript
		"status", _:
			var ver: String = data.get("version", "?")
			_set_status("✓ Connected — Kova Veltrix " + ver)

	_pending_action = ""


# ── UI helpers ────────────────────────────────────────────────────────────────

func _append_message(sender: String, text: String, color: Color) -> void:
	_chat_log.push_color(color)
	_chat_log.append_text("[b]%s:[/b] %s\n" % [sender, text])
	_chat_log.pop()


func _show_code_dialog(title: String, content: String) -> void:
	var dialog := AcceptDialog.new()
	dialog.title = title
	var txt := TextEdit.new()
	txt.text = content
	txt.editable = true
	txt.custom_minimum_size = Vector2(600, 400)
	dialog.add_child(txt)
	add_child(dialog)
	dialog.popup_centered()


func _set_status(msg: String) -> void:
	if _status_label:
		_status_label.text = msg
