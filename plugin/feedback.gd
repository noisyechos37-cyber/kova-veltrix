@tool
extends Control

## Feedback widget — lets the user rate an AI response and add a comment.
## Call `open(prompt, response)` to populate and show it.

signal submitted(rating, comment)

const SERVER_URL := "http://localhost:5000"

@onready var _prompt_label: Label       = $VBox/PromptLabel
@onready var _response_label: RichTextLabel = $VBox/ResponseLabel
@onready var _rating_slider: HSlider    = $VBox/RatingRow/RatingSlider
@onready var _rating_value: Label       = $VBox/RatingRow/RatingValue
@onready var _comment_input: TextEdit   = $VBox/CommentInput
@onready var _submit_btn: Button        = $VBox/SubmitBtn
@onready var _cancel_btn: Button        = $VBox/CancelBtn

var _prompt: String = ""
var _response: String = ""
var _http: HTTPRequest


func _ready() -> void:
	_http = HTTPRequest.new()
	add_child(_http)
	_http.request_completed.connect(_on_request_completed)

	_rating_slider.min_value = 1
	_rating_slider.max_value = 5
	_rating_slider.step = 1
	_rating_slider.value = 3
	_rating_slider.value_changed.connect(func(v): _rating_value.text = str(int(v)))
	_rating_value.text = "3"

	_submit_btn.pressed.connect(_on_submit)
	_cancel_btn.pressed.connect(func(): hide())
	hide()


func open(prompt: String, response: String) -> void:
	_prompt = prompt
	_response = response
	_prompt_label.text = "Prompt: " + prompt.left(120)
	_response_label.text = "Response: " + response.left(240)
	_comment_input.text = ""
	show()


func _on_submit() -> void:
	var rating := int(_rating_slider.value)
	var comment := _comment_input.text.strip_edges()
	var body := {
		"prompt": _prompt,
		"response": _response,
		"rating": rating,
		"comment": comment,
	}
	var headers := ["Content-Type: application/json"]
	_http.request(SERVER_URL + "/feedback", headers, HTTPClient.METHOD_POST, JSON.stringify(body))
	submitted.emit(rating, comment)
	hide()


func _on_request_completed(
	_result: int,
	_response_code: int,
	_headers: PackedStringArray,
	_body: PackedByteArray
) -> void:
	pass  # Fire and forget — feedback is best-effort.
