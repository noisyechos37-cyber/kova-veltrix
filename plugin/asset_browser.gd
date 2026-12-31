@tool
extends Control

## Asset Browser — lists generated scripts and scenes created this session,
## letting the user open or insert them into the current scene.

@onready var _list: ItemList     = $VBox/AssetList
@onready var _open_btn: Button   = $VBox/Toolbar/OpenBtn
@onready var _insert_btn: Button = $VBox/Toolbar/InsertBtn
@onready var _clear_btn: Button  = $VBox/Toolbar/ClearBtn

var _assets: Array[Dictionary] = []  # [{name, type, content}]


func _ready() -> void:
	_open_btn.pressed.connect(_on_open_pressed)
	_insert_btn.pressed.connect(_on_insert_pressed)
	_clear_btn.pressed.connect(_on_clear_pressed)


# ── Public API ────────────────────────────────────────────────────────────────

func add_asset(name: String, asset_type: String, content: String) -> void:
	"""Register a generated asset so it appears in the browser."""
	_assets.append({"name": name, "type": asset_type, "content": content})
	_list.add_item("[%s] %s" % [asset_type.to_upper(), name])


func clear() -> void:
	_assets.clear()
	_list.clear()


# ── Button handlers ───────────────────────────────────────────────────────────

func _on_open_pressed() -> void:
	var idx := _list.get_selected_items()
	if idx.is_empty():
		return
	var asset: Dictionary = _assets[idx[0]]
	_show_content_dialog(asset["name"], asset["content"])


func _on_insert_pressed() -> void:
	var idx := _list.get_selected_items()
	if idx.is_empty():
		return
	var asset: Dictionary = _assets[idx[0]]
	# Write to a temp file and open it in the script editor.
	var path := "res://" + asset["name"].replace(" ", "_") + ".gd"
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file:
		file.store_string(asset["content"])
		file.close()
		EditorInterface.edit_script(load(path))


func _on_clear_pressed() -> void:
	clear()


# ── Helpers ───────────────────────────────────────────────────────────────────

func _show_content_dialog(title: String, content: String) -> void:
	var dialog := AcceptDialog.new()
	dialog.title = title
	var txt := TextEdit.new()
	txt.text = content
	txt.custom_minimum_size = Vector2(600, 400)
	dialog.add_child(txt)
	add_child(dialog)
	dialog.popup_centered()
