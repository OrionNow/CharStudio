extends SceneTree

var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func check(value: bool, message: String) -> void:
	if not value:
		failures += 1
		push_error(message)


func settle() -> void:
	for i in 4:
		await process_frame


func _run() -> void:
	root.size = Vector2i(1200,760)
	for scene in ["creator", "male_creator"]:
		var studio = load("res://character/studio/" + scene + ".tscn").instantiate()
		root.add_child(studio)
		await settle()
		var frame: Rect2 = studio.stage.get_global_rect()
		var inv = studio.inventory
		for tab in ["Body", "Face", "Eyes", "Hair", "Inventory", "FX", "Body"]:
			studio._select_tab(tab)
			await settle()
			check(studio.stage.get_global_rect().is_equal_approx(frame), "Fixed stage on " + tab)
			check(studio.sidebar.visible == (tab != "Inventory"), "Correct panel on " + tab)
			if tab in ["Face", "Eyes", "Hair"]:
				check(studio.stage.zoom > 2.0, "Face framing")
			if tab != "Inventory":
				check(studio.scroll.get_h_scroll_bar().max_value <= studio.scroll.size.x + 1.0, "Fits inspector " + tab)
		studio.range_toggle.button_pressed = true
		await settle()
		studio.scroll.scroll_vertical = 125
		studio._select_tab("Hair")
		await settle()
		studio._select_tab("Body")
		await settle()
		check(studio.scroll.scroll_vertical == 125, "Body scroll restored")
		studio.range_toggle.button_pressed = false
		var body = studio.stage.body
		var original: float = body.get_profile().height_cm
		var height: LineEdit = studio.readouts.height_cm
		height.grab_focus()
		height.text = "166"
		height.text_submitted.emit(height.text)
		await settle()
		check(body.get_profile().height_cm == 166 and height.text == "166 cm", "Numeric entry and units")
		studio._travel(-1)
		await settle()
		check(body.get_profile().height_cm == original and not studio._redo.disabled, "Undo restores original height")
		studio._travel(1)
		await settle()
		check(body.get_profile().height_cm == 166, "Redo numeric edit")
		var prev: float = body.get_profile().waist
		var slider: HSlider = studio.sliders.waist
		slider.drag_started.emit()
		slider.value = 14
		await process_frame
		slider.value = 20
		slider.drag_ended.emit(true)
		await settle()
		studio._travel(-1)
		await settle()
		check(is_equal_approx(body.get_profile().waist, prev), "Drag grouped into one change")
		studio._select_tab("Inventory")
		await settle()
		inv.search.text = "xyz unavailable"
		inv.search.text_changed.emit(inv.search.text)
		check(inv.empty.visible, "Empty search state")
		inv.search.text = "nothing"
		inv.search.text_changed.emit(inv.search.text)
		check(not inv.empty.visible and inv.tile_state["outfit/Nothing"].button.visible, "Case insensitive search")
		inv.open_slot("underwear_bottom")
		check(inv.search.text.is_empty() and inv._remove.visible, "Clear filter on slot change")
		var previous: String = studio.equipment.owner_of("underwear_bottom")
		inv._remove.pressed.emit()
		await settle()
		check(studio.equipment.owner_of("underwear_bottom").is_empty(), "Unequip from header")
		studio._travel(-1)
		await settle()
		check(studio.equipment.owner_of("underwear_bottom") == previous, "Undo restores equipment")
		studio.queue_free()
		await settle()
	if not failures:
		print("Studio layout, numeric editing, history and filtering passed on both bases.")
	quit(1 if failures else 0)
