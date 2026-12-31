@tool
extends Button

## Toggles between a dark and a light editor theme for the Kova panel.
## Attach this script to a Button node inside the panel toolbar.

var _dark_mode: bool = true

const DARK_BG   := Color(0.13, 0.14, 0.18)
const DARK_FG   := Color(0.90, 0.92, 0.95)
const LIGHT_BG  := Color(0.95, 0.95, 0.96)
const LIGHT_FG  := Color(0.10, 0.10, 0.12)


func _ready() -> void:
	text = "🌙"
	tooltip_text = "Toggle dark / light theme"
	pressed.connect(toggle)


func toggle() -> void:
	_dark_mode = not _dark_mode
	text = "🌙" if _dark_mode else "☀"
	_apply_theme()


func _apply_theme() -> void:
	var panel: Control = _find_panel()
	if panel == null:
		return

	var bg := DARK_BG if _dark_mode else LIGHT_BG
	var fg := DARK_FG if _dark_mode else LIGHT_FG

	var style := StyleBoxFlat.new()
	style.bg_color = bg
	panel.add_theme_stylebox_override("panel", style)

	# Apply text colour to all Label and RichTextLabel children.
	for child in _all_children(panel):
		if child is Label or child is RichTextLabel:
			child.add_theme_color_override("font_color", fg)


func _find_panel() -> Control:
	var node: Node = self
	while node != null:
		if node.get_script() and node.get_script().resource_path.ends_with("panel.gd"):
			return node as Control
		node = node.get_parent()
	return null


func _all_children(root: Node) -> Array:
	var result := []
	for child in root.get_children():
		result.append(child)
		result.append_array(_all_children(child))
	return result
