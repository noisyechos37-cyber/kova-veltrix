@tool
extends Control

## First-run onboarding wizard.
## Collects AI name, philosophy, and preferred language, then emits `finished`.

signal finished

@onready var _ai_name_input: LineEdit  = $VBox/AINameRow/AINameInput
@onready var _philosophy_input: TextEdit = $VBox/PhilosophyRow/PhilosophyInput
@onready var _language_option: OptionButton = $VBox/LanguageRow/LanguageOption
@onready var _finish_btn: Button       = $VBox/FinishBtn
@onready var _status_label: Label      = $VBox/StatusLabel

const SERVER_URL := "http://localhost:5000"

const LANGUAGES := [
	"English", "Español", "Français", "Deutsch", "中文", "日本語",
	"Português", "العربية", "हिन्दी", "Русский", "한국어", "Italiano",
	"Türkçe", "Nederlands", "Polski", "Svenska"
]

var _http: HTTPRequest
var _pending: String = ""


func _ready() -> void:
	_http = HTTPRequest.new()
	add_child(_http)
	_http.request_completed.connect(_on_request_completed)

	for lang in LANGUAGES:
		_language_option.add_item(lang)

	_ai_name_input.placeholder_text = "e.g. Kova"
	_philosophy_input.placeholder_text = "e.g. Build games that are fun, accessible, and technically excellent."
	_finish_btn.pressed.connect(_on_finish_pressed)


func _on_finish_pressed() -> void:
	var ai_name := _ai_name_input.text.strip_edges()
	var philosophy := _philosophy_input.text.strip_edges()
	var language := LANGUAGES[_language_option.selected]

	if ai_name.is_empty():
		ai_name = "Kova"
	if philosophy.is_empty():
		philosophy = "Build games that are fun, accessible, and technically excellent."

	_status_label.text = "Saving settings…"
	_finish_btn.disabled = true

	# Chain three requests: ai_name → philosophy → language → done
	_pending = "ai_name"
	_post("/ai_name", {"name": ai_name})


func _post(endpoint: String, body: Dictionary) -> void:
	var headers := ["Content-Type: application/json"]
	_http.request(SERVER_URL + endpoint, headers, HTTPClient.METHOD_POST, JSON.stringify(body))


func _on_request_completed(
	result: int,
	response_code: int,
	_headers: PackedStringArray,
	_body: PackedByteArray
) -> void:
	if result != HTTPRequest.RESULT_SUCCESS or response_code != 200:
		_status_label.text = "⚠ Could not reach server. Settings will apply when the server starts."
		finished.emit()
		return

	match _pending:
		"ai_name":
			_pending = "philosophy"
			_post("/philosophy", {"philosophy": _philosophy_input.text.strip_edges()})
		"philosophy":
			_pending = "language"
			_post("/language", {"language": LANGUAGES[_language_option.selected]})
		"language":
			_status_label.text = "All set! Welcome to Kova Veltrix."
			await get_tree().create_timer(1.0).timeout
			finished.emit()
