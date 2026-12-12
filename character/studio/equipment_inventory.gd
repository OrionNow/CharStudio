extends Node
## Category list, preview tile grid, and the creator's live model are separate panes.
const Equipment = preload("res://character/studio/equipment.gd")
const Stage = preload("res://character/studio/stage.gd")
const OUTFITS := "outfits"

var loadout: Equipment
var host: Control
var panel: Control
var search: LineEdit
var _remove: Button
var _remembered := {}
var _scroll_positions := {}
var rows := {}
var grid: GridContainer
var grid_scroll: ScrollContainer
var title: Label
var info: Label
var empty: Label
var selection := OUTFITS
var category := "legacy"
var _opened := false
var current_tab: Button
var legacy_tab: Button
var confirm: ConfirmationDialog
var pending: Array = []
var pending_outfit := false
var tile_state := {}
var _thumbnail_stage: Stage
var _thumbnail_loadout := Equipment.new()
var _thumbnail_meshes := {}
var _thumbnail_cache := {}
var _thumbnail_queue := {}
var _thumbnail_running := false

func build(parent: Control) -> void:
	panel = HBoxContainer.new()
	panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	panel.name = "EquipmentBrowser"
	panel.add_theme_constant_override("separation", 0)
	parent.add_child(panel)
	var menu := VBoxContainer.new()
	menu.custom_minimum_size.x = 178
	panel.add_child(menu)
	var nav: MarginContainer = host._margin(menu, 12, 12, 12, 8)
	nav.add_child(host._text("Equipment", 12, Color("#bdaafb"), true))
	host._rule(menu)
	var categories := _scroll(menu)
	var stack: VBoxContainer = _stack(categories)
	stack.add_theme_constant_override("separation", 3)
	var groups := {"helmet":"Head", "back":"Upper body", "waist":"Lower body",
		"underwear_top":"Base layers"}
	var order := [OUTFITS, "helmet", "hat", "eyewear", "face", "ears",
		"back", "cloak", "shoulders", "chest_armor", "coat", "top", "arms", "hands",
		"waist", "bottom", "legs", "shoes", "socks", "underwear_top", "underwear_bottom"]
	for slot: String in Equipment.SLOTS:
		if slot not in order:
			order.append(slot)
	for slot: String in order:
		if groups.has(slot):
			var group: MarginContainer = host._margin(stack, 10, 8, 0, 2)
			group.add_child(host._text(groups[slot], 13, Color("#b3b4c9"), true))
		var button: Button = host._button("")
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		button.custom_minimum_size.y = 28
		button.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		button.pressed.connect(open_slot.bind(slot))
		stack.add_child(button)
		rows[slot] = button
	host._rule(panel, true)
	var page := VBoxContainer.new()
	page.custom_minimum_size.x = 292
	page.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	panel.add_child(page)
	var main: MarginContainer = host._margin(page, 14, 14, 14, 14)
	main.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 9)
	main.add_child(content)
	title = host._text("Outfits", 23, Color("#f4f2fb"), true)
	var heading := HBoxContainer.new()
	content.add_child(heading)
	heading.add_child(title)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	_remove = host._button("Unequip")
	_remove.pressed.connect(func() -> void: loadout.remove(selection))
	heading.add_child(_remove)
	info = host._text("", 13, Color("#b3b4c9"))
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	content.add_child(info)
	var tabs := HBoxContainer.new()
	content.add_child(tabs)
	current_tab = host._button("Current")
	legacy_tab = host._button("Legacy")
	for tab in [current_tab, legacy_tab]:
		tabs.add_child(tab)
		tab.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	current_tab.pressed.connect(_set_category.bind("current"))
	legacy_tab.pressed.connect(_set_category.bind("legacy"))
	search = LineEdit.new()
	search.placeholder_text = "Filter items"
	search.accessibility_name = "Filter visible equipment"
	search.clear_button_enabled = true
	search.custom_minimum_size.y = 34
	search.text_changed.connect(func(_text: String) -> void:
		grid_scroll.scroll_vertical = 0
		_filter())
	search.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
			search.clear()
			_filter()
			search.release_focus()
			search.accept_event())
	content.add_child(search)
	empty = host._text("", 14, Color("#b3b4c9"))
	empty.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	content.add_child(empty)
	grid_scroll = _scroll(content)
	grid = GridContainer.new()
	grid.columns = 2
	grid_scroll.resized.connect(_resize_grid)
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 8)
	grid_scroll.add_child(grid)
	confirm = ConfirmationDialog.new()
	confirm.title = "Replace equipment?"
	confirm.ok_button_text = "Replace"
	confirm.confirmed.connect(_replace)
	add_child(confirm)
	panel.hide()

func _scroll(parent: Control) -> ScrollContainer:
	var result := ScrollContainer.new()
	result.size_flags_vertical = Control.SIZE_EXPAND_FILL
	result.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	result.follow_focus = true
	parent.add_child(result)
	return result

func _stack(parent: Control) -> VBoxContainer:
	var result := VBoxContainer.new()
	result.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	parent.add_child(result)
	return result

func set_active(on: bool) -> void:
	panel.visible = on
	if on:
		if not _opened:
			_opened = true
			open_slot(OUTFITS)
		else:
			_rebuild_grid()

func refresh() -> void:
	var hidden := loadout.hidden_by()
	for slot: String in rows:
		var row: Button = rows[slot]
		var label: String = Equipment.LABELS.get(slot, "Outfits")
		var state := "Equip a full outfit" if slot == OUTFITS else loadout.slot_status(slot, hidden)
		var owner := loadout.owner_of(slot)
		var detail := str(loadout.entry(owner).get("name", ""))
		row.text = label
		if state.begins_with("Occupied by:"):
			row.text += "  ↳ " + detail
		elif state.begins_with("No fit over:"):
			row.text += "  · No fit"
		elif hidden.has(owner):
			row.text += "  · Hidden"
		elif owner != "":
			row.text += "  ✓"
		row.tooltip_text = "%s: %s" % [label, state]
		row.accessibility_name = row.tooltip_text
		host._button_state(row, slot == selection)
	if panel.visible:
		_rebuild_grid()

func _resize_grid() -> void:
	grid.columns = clampi(int((grid_scroll.size.x - 12) / 130.0), 2, 4)


func _filter() -> void:
	var query := search.text.strip_edges()
	var matches := 0
	for entry: Dictionary in tile_state.values():
		var show: bool = query.is_empty() or entry.label.containsn(query)
		entry.button.visible = show
		matches += int(show)
	if not query.is_empty():
		empty.text = "No matching items"
	else:
		empty.text = "No items in this collection"
	empty.visible = matches == 0


func open_slot(slot: String) -> void:
	if not tile_state.is_empty():
		_scroll_positions[selection + category] = grid_scroll.scroll_vertical
	search.clear()
	selection = slot
	if _remembered.has(slot):
		category = _remembered[slot]
	elif slot == OUTFITS:
		category = "legacy" if loadout.outfits_for("current").is_empty() and not loadout.outfits_for("legacy").is_empty() else "current"
	elif loadout.items_for(slot, "current").is_empty() and not loadout.items_for(slot, "legacy").is_empty():
		category = "legacy"
	else:
		category = "current"
	refresh()
	_restore_scroll.call_deferred(slot + category)

func _set_category(value: String) -> void:
	_scroll_positions[selection + category] = grid_scroll.scroll_vertical
	category = value
	_remembered[selection] = value
	_rebuild_grid()
	_restore_scroll.call_deferred(selection + category)


func _restore_scroll(key: String) -> void:
	await get_tree().process_frame
	if is_inside_tree() and key == selection + category:
		grid_scroll.scroll_vertical = _scroll_positions.get(key, 0) if search.text.is_empty() else 0

func _rebuild_grid() -> void:
	for previous in grid.get_children():
		grid.remove_child(previous)
		previous.queue_free()
	tile_state.clear()
	_thumbnail_queue.clear()
	_remove.visible = selection != OUTFITS and not loadout.owner_of(selection).is_empty()
	for tab: Button in [current_tab, legacy_tab]:
		var group := "current" if tab == current_tab else "legacy"
		var count := loadout.outfits_for(group).size() if selection == OUTFITS else loadout.items_for(selection, group).size()
		tab.text = "%s (%d)" % [group.capitalize(), count]
	search.placeholder_text = "Filter " + str(Equipment.LABELS.get(selection, "Outfits")).to_lower()
	host._button_state(current_tab, category == "current")
	host._button_state(legacy_tab, category == "legacy")
	title.text = Equipment.LABELS.get(selection, "Outfits")
	title.tooltip_text = title.text
	if selection == OUTFITS:
		info.text = "Replaces all equipment"
		_tile("Nothing", "outfit/Nothing", [], "Base underwear only", _outfit_active([]), true)
		var presets := loadout.outfits_for(category)
		for name_: String in presets:
			var data: Dictionary = presets[name_]
			var preset: Array = data.items
			var active := _outfit_active(preset)
			var label := "Casual Hoodie" if name_ == "Casual hoodie" else name_
			_tile(label, "outfit/" + name_, preset, "Equipped" if active else "%d pieces" % preset.size(), active, true)
		_filter()
		return
	var owner := loadout.owner_of(selection)
	info.text = loadout.slot_status(selection, loadout.hidden_by())
	if not owner.is_empty():
		var data := loadout.entry(owner)
		if info.text.begins_with("Hidden by:") or info.text.begins_with("No fit over:") or info.text.begins_with("Needs:"):
			info.text = str(data.name) + " · " + info.text
		if data.slots.size() > 1:
			var labels := PackedStringArray()
			for slot: String in data.slots:
				labels.append(Equipment.LABELS[slot])
			info.text += " · Uses " + " + ".join(labels)
	var available := loadout.items_for(selection, category)
	for id: String in available:
		_tile(str(loadout.entry(id).name), id, [id], "Equipped" if id == owner else "", id == owner)
	_filter()

func _outfit_active(items: Array) -> bool:
	var target := loadout.outfit_loadout(items)
	return target.size() == loadout.equipped.size() and target.all(func(id: String) -> bool: return id in loadout.equipped)

func _tile(item_name: String, key: String, items: Array, status: String, active: bool, outfit := false) -> void:
	var card: Button = host._button("")
	card.custom_minimum_size = Vector2(112, 151)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	host._button_state(card, active)
	card.tooltip_text = item_name + (" · " + status if status != "" else "")
	card.accessibility_name = card.tooltip_text
	grid.add_child(card)
	var content := VBoxContainer.new()
	content.mouse_filter = Control.MOUSE_FILTER_IGNORE
	content.add_theme_constant_override("separation", 3)
	card.add_child(content)
	content.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	content.offset_left = 6
	content.offset_right = -6
	content.offset_top = 6
	content.offset_bottom = -6
	var image := TextureRect.new()
	image.mouse_filter = Control.MOUSE_FILTER_IGNORE
	image.custom_minimum_size.y = 93
	image.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	image.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	content.add_child(image)
	var placeholder: Label = host._text("◇", 26, Color("#bdaafb"), true)
	placeholder.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	placeholder.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	image.add_child(placeholder)
	placeholder.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var caption: Label = host._text(item_name, 13, Color("#1e202b" if active else "#f4f2fb"), true)
	caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	caption.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	content.add_child(caption)
	var foot: Label = host._text(status, 11, Color("#313447" if active else "#bdaafb"))
	foot.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	foot.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	content.add_child(foot)
	tile_state[key] = {"label":item_name, "image": image, "placeholder": placeholder, "button": card}
	card.pressed.connect(_pick.bind(items, outfit))
	_thumbnail(key, items)

func _pick(items: Array, outfit := false) -> void:
	var conflicts := loadout.group_conflicts(items)
	if outfit:
		var target := loadout.outfit_loadout(items)
		conflicts = loadout.equipped.filter(func(id: String) -> bool: return id not in target)
	if conflicts.is_empty():
		if outfit:
			loadout.equip_outfit(items)
		else:
			loadout.equip_group(items)
		return
	var displaced := PackedStringArray()
	for other: String in conflicts:
		var slots := PackedStringArray()
		for slot: String in loadout.entry(other).slots:
			slots.append(Equipment.LABELS[slot])
		displaced.append("%s (%s)" % [loadout.entry(other).name, ", ".join(slots)])
	pending = items.duplicate()
	pending_outfit = outfit
	confirm.dialog_text = "Remove these items?\n\n" + "\n".join(displaced)
	confirm.popup_centered()

func _replace() -> void:
	if pending_outfit:
		loadout.equip_outfit(pending)
	else:
		loadout.equip_group(pending, true)
	pending.clear()

func _thumbnail(key: String, items: Array) -> void:
	if _thumbnail_cache.has(key):
		_show_thumbnail(key)
	elif DisplayServer.get_name() != "headless":
		_thumbnail_queue[key] = items.duplicate()
		if not _thumbnail_running:
			_thumbnail_running = true
			_render_thumbnails.call_deferred()

func _show_thumbnail(key: String) -> void:
	if tile_state.has(key):
		tile_state[key].image.texture = _thumbnail_cache[key]
		tile_state[key].placeholder.hide()

func _render_thumbnails() -> void:
	if not is_instance_valid(_thumbnail_stage):
		_thumbnail_stage = Stage.new()
		_thumbnail_stage.male_base = host.male_base
		_thumbnail_stage.editor_blink_enabled = false
		_thumbnail_stage.size = Vector2(160, 128)
		_thumbnail_stage.position = Vector2(-256, -256)
		_thumbnail_stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(_thumbnail_stage)
		_thumbnail_stage.viewport_3d.render_target_update_mode = SubViewport.UPDATE_DISABLED
	while not _thumbnail_queue.is_empty() and panel.visible:
		var key: String = _thumbnail_queue.keys()[0]
		var items: Array = _thumbnail_queue[key]
		_thumbnail_queue.erase(key)
		if _thumbnail_cache.has(key):
			continue
		_thumbnail_loadout.catalog = loadout.catalog
		_thumbnail_loadout.restore(loadout.defaults)
		if key.begins_with("outfit/"):
			_thumbnail_loadout.equip_outfit(items)
		else:
			var fittings: Array = items.duplicate()
			for id: String in items:
				var anchor: String = loadout.entry(id).get("requires_visible", "")
				if anchor != "" and anchor not in fittings:
					fittings.append(anchor)
			_thumbnail_loadout.equip_group(fittings, true)
		_thumbnail_stage.body.apply_profile(_thumbnail_loadout.legacy_profile())
		host.sync_equipment_meshes(_thumbnail_stage.body, _thumbnail_loadout, _thumbnail_meshes)
		var height := float(_thumbnail_stage.body.get_profile().height_cm) * 0.01
		var slot: String = "" if items.size() != 1 else loadout.entry(items[0]).slots[0]
		var framing := Vector2(0.5, 1.18)
		if slot == "ears":
			framing = Vector2(.96, .32)
		elif slot in ["eyewear", "hat", "helmet", "face"]:
			framing = Vector2(.92, .24)
		elif slot == "shoes":
			framing = Vector2(.11, .27)
		elif slot in ["socks", "legs", "bottom"]:
			framing = Vector2(.27, .60)
		elif slot in ["top", "coat", "chest_armor"]:
			framing = Vector2(.56, .81)
		elif slot in ["underwear_top", "shoulders"]:
			framing = Vector2(.73, .39)
		elif slot in ["waist", "underwear_bottom", "hands", "arms"]:
			framing = Vector2(.51, .44)
		var focus := Vector3(0, height * framing.x, 0)
		var camera := _thumbnail_stage.camera
		camera.size = height * framing.y
		camera.position = focus + Vector3(1.5, .12, 3.4)
		camera.look_at(focus)
		_thumbnail_stage.viewport_3d.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		var shot := _thumbnail_stage.viewport_3d.get_texture().get_image()
		if shot != null and not shot.is_empty():
			_thumbnail_cache[key] = ImageTexture.create_from_image(shot)
			_show_thumbnail(key)
	_thumbnail_running = false
