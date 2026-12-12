extends Node
## Two paper-doll rails live beside the existing orbitable character stage.
const Equipment = preload("res://character/studio/equipment.gd")

var loadout: Equipment
var host: Control
var rails: Array[Control] = []
var rows := {}
var picker: AcceptDialog
var list: VBoxContainer
var info: Label
var selection := ""
var category := "current"
var current_tab: Button
var legacy_tab: Button
var confirm: ConfirmationDialog

func make_rail(parent: Control, slots: Array) -> Control:
	var rail := PanelContainer.new()
	rail.custom_minimum_size.x = 174
	rail.add_theme_stylebox_override("panel", host._style(Color("#252735"), Color("#44485c"), 0))
	parent.add_child(rail)
	var pad: MarginContainer = host._margin(rail, 8, 12, 8, 12)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	pad.add_child(scroll)
	var stack := VBoxContainer.new()
	stack.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stack.add_theme_constant_override("separation", 5)
	scroll.add_child(stack)
	for slot: String in slots:
		var button: Button = host._button("")
		button.name = slot
		button.custom_minimum_size.y = 43
		button.pressed.connect(open_slot.bind(slot))
		stack.add_child(button)
		var content := VBoxContainer.new()
		content.add_theme_constant_override("separation", 0)
		content.mouse_filter = Control.MOUSE_FILTER_IGNORE
		button.add_child(content)
		content.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		content.offset_left = 9
		content.offset_right = -9
		content.offset_top = 4
		content.offset_bottom = -4
		var title_label: Label = host._text(Equipment.LABELS[slot], 12, Color("#bdaafb"), true)
		content.add_child(title_label)
		var state: Label = host._text("Empty", 13, Color("#e5e4f1"))
		state.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		content.add_child(state)
		rows[slot] = {"button": button, "state": state}
	rails.append(rail)
	rail.hide()
	return rail

func setup_picker() -> void:
	picker = AcceptDialog.new()
	picker.exclusive = false
	picker.ok_button_text = "Close"
	picker.min_size = Vector2i(360, 300)
	add_child(picker)
	var panel := VBoxContainer.new()
	panel.add_theme_constant_override("separation", 10)
	picker.add_child(panel)
	info = host._text("", 14, Color("#e5e4f1"))
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panel.add_child(info)
	var tabs := HBoxContainer.new()
	panel.add_child(tabs)
	current_tab = host._button("Current")
	legacy_tab = host._button("Legacy")
	for tab in [current_tab, legacy_tab]:
		tabs.add_child(tab)
		tab.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	current_tab.pressed.connect(_set_category.bind("current"))
	legacy_tab.pressed.connect(_set_category.bind("legacy"))
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size.y = 168
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	panel.add_child(scroll)
	list = VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(list)
	confirm = ConfirmationDialog.new()
	confirm.exclusive = false
	confirm.title = "Replace equipment?"
	confirm.ok_button_text = "Replace"
	picker.add_child(confirm)

func show_rails(on: bool) -> void:
	for rail in rails:
		rail.visible = on

func refresh() -> void:
	var hidden := loadout.hidden_by()
	for slot: String in rows:
		var state := loadout.slot_status(slot, hidden)
		var owner := loadout.owner_of(slot)
		var title := str(loadout.entry(owner).get("name", ""))
		rows[slot].state.text = ("↳ " if state.begins_with("Occupied by:") else "") + state
		rows[slot].button.tooltip_text = "%s · %s%s" % [Equipment.LABELS[slot], state,
			" (" + title + ")" if hidden.has(owner) else ""]
		rows[slot].button.accessibility_name = rows[slot].button.tooltip_text
	if picker.visible and not selection.is_empty():
		_rebuild_picker()

func open_slot(slot: String) -> void:
	selection = slot
	category = "legacy" if loadout.items_for(slot, "current").is_empty() and not loadout.items_for(slot, "legacy").is_empty() else "current"
	picker.title = Equipment.LABELS[slot]
	_rebuild_picker()
	picker.popup_centered(Vector2i(430, 370))

func _set_category(value: String) -> void:
	category = value
	_rebuild_picker()

func _rebuild_picker() -> void:
	for previous in list.get_children():
		list.remove_child(previous)
		previous.queue_free()
	host._button_state(current_tab, category == "current")
	host._button_state(legacy_tab, category == "legacy")
	var owner := loadout.owner_of(selection)
	info.text = loadout.slot_status(selection, loadout.hidden_by())
	if not owner.is_empty():
		var data := loadout.entry(owner)
		var labels := PackedStringArray()
		for slot: String in data.slots:
			labels.append(Equipment.LABELS[slot])
		info.text = "%s\n%s · %s" % [info.text, data.name, ", ".join(labels)]
	var available := loadout.items_for(selection, category)
	if available.is_empty():
		var label: Label = host._text("No current items for this slot yet." if category == "current" else "No legacy items mapped to this slot yet.", 14, Color("#b3b4c9"))
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		list.add_child(label)
	for id: String in available:
		var item: Button = host._button(str(loadout.entry(id).name) + ("  ·  Equipped" if id == owner else ""))
		item.disabled = id == owner
		item.pressed.connect(_pick.bind(id))
		list.add_child(item)
	if owner != "":
		var remove: Button = host._button("Unequip " + str(loadout.entry(owner).name))
		remove.pressed.connect(_remove_selected)
		list.add_child(remove)

func _remove_selected() -> void:
	loadout.remove(selection)

func _pick(id: String) -> void:
	var conflicts := loadout.conflicts(id)
	if conflicts.is_empty():
		loadout.equip(id)
		return
	var displaced := PackedStringArray()
	for other: String in conflicts:
		var slots := PackedStringArray()
		for slot: String in loadout.entry(other).slots:
			slots.append(Equipment.LABELS[slot])
		displaced.append("%s (%s)" % [loadout.entry(other).name, ", ".join(slots)])
	confirm.dialog_text = "Equip %s and remove %s?" % [loadout.entry(id).name, "; ".join(displaced)]
	confirm.set_meta("replacement", id)
	if not confirm.confirmed.is_connected(_replace):
		confirm.confirmed.connect(_replace)
	confirm.popup_centered()

func _replace() -> void:
	loadout.equip(str(confirm.get_meta("replacement", "")), true)
