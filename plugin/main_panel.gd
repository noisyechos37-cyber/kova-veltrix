@tool
extends EditorPlugin

const PANEL_SCENE = preload("res://addons/kova_veltrix/panel.tscn")
const ONBOARDING_SCENE = preload("res://addons/kova_veltrix/onboarding.tscn")

var _panel: Control
var _onboarding: Control
var _dock_button: Button

const PREF_ONBOARDED = "kova_veltrix/onboarded"
const SERVER_URL = "http://localhost:5000"


func _enter_tree() -> void:
	_check_onboarding()


func _exit_tree() -> void:
	if _panel:
		remove_control_from_docks(_panel)
		_panel.queue_free()
	if _onboarding:
		_onboarding.queue_free()


# ── Onboarding ────────────────────────────────────────────────────────────────

func _check_onboarding() -> void:
	var cfg = EditorInterface.get_editor_settings()
	var done: bool = cfg.get_setting(PREF_ONBOARDED) if cfg.has_setting(PREF_ONBOARDED) else false
	if done:
		_launch_panel()
	else:
		_launch_onboarding()


func _launch_onboarding() -> void:
	_onboarding = ONBOARDING_SCENE.instantiate()
	EditorInterface.get_editor_main_screen().add_child(_onboarding)
	_onboarding.finished.connect(_on_onboarding_finished)


func _on_onboarding_finished() -> void:
	var cfg = EditorInterface.get_editor_settings()
	cfg.set_setting(PREF_ONBOARDED, true)
	_onboarding.queue_free()
	_launch_panel()


# ── Main panel ────────────────────────────────────────────────────────────────

func _launch_panel() -> void:
	_panel = PANEL_SCENE.instantiate()
	_panel.server_url = SERVER_URL
	add_control_to_dock(DOCK_SLOT_RIGHT_BL, _panel)
	_panel.set_meta("plugin_ref", self)
