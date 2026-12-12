extends SceneTree

var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func _run() -> void:
	var female := (load("res://character/studio/creator.tscn") as PackedScene).instantiate()
	root.add_child(female)
	await process_frame
	var e = female.equipment
	var inv = female.inventory
	check(inv.rows.size() == 20 and inv.rails.size() == 2, "All twenty slots are present on two rails")
	check(not inv.rails[0].visible and female.sidebar.visible, "Body editor opens normally")
	female.inventory_button.button_pressed = true
	await process_frame
	check(inv.rails[0].visible and inv.rails[1].visible and not female.sidebar.visible, "Inventory opens both rails")
	check(inv.rails[0].get_global_rect().end.x <= female.stage.get_global_rect().position.x
		and inv.rails[1].get_global_rect().position.x >= female.stage.get_global_rect().end.x,
		"Equipment rails flank the actual character stage")
	check(e.catalog.size() == 54 and e.archived_presets.size() == 13, "Female archive includes all wardrobe and presets")
	check(e.equipped.size() == 2 and inv.rows["underwear_top"].state.text == "Sports bra"
		and inv.rows["underwear_bottom"].state.text == "Boyshorts", "Female default underwear")
	check(e.items_for("top", "legacy").is_empty() and not e.equip("legacy/female/top_over/8"),
		"Unmapped legacy outfit cannot be selected")
	inv.open_slot("underwear_top")
	await process_frame
	check(inv.picker.visible and inv.category == "legacy" and inv.list.get_child_count() == 2,
		"Slot picker shows only compatible Legacy item and remove action")
	inv.current_tab.pressed.emit()
	check(inv.category == "current" and inv.list.get_child(0) is Label, "Current tab shows empty state")
	inv.picker.hide()

	# Test-only pieces exercise the rules without mapping any production outfit.
	e.catalog["dress"] = {"name": "Sample dress", "category": "current", "slots": ["top", "bottom"]}
	e.catalog["trousers"] = {"name": "Sample trousers", "category": "current", "slots": ["bottom"]}
	e.catalog["glasses"] = {"name": "Sample glasses", "category": "current", "slots": ["eyewear"], "render": {"head_under":2}}
	e.catalog["helmet"] = {"name": "Sample helmet", "category": "current", "slots": ["helmet"], "hides": ["eyewear"], "priority": 10}
	check(e.equip("dress"), "Equip a two-slot item")
	check(e.owner_of("bottom") == e.owner_of("top") and "Occupied by: Sample dress" in inv.rows["bottom"].state.text,
		"Both slots point to the same item and the secondary slot is visibly occupied")
	inv.open_slot("bottom")
	await process_frame
	check(inv.info.text.contains("Top, Bottom"), "Secondary slot opens the same dress details")
	inv._pick("trousers")
	await process_frame
	check(inv.confirm.visible and "Sample dress (Top, Bottom)" in inv.confirm.dialog_text
		and e.owner_of("top") == "dress", "Show both affected slots before replacing")
	inv.confirm.confirmed.emit()
	inv.confirm.hide()
	inv.picker.hide()
	check(e.owner_of("top").is_empty() and e.owner_of("bottom") == "trousers",
		"Replacing Bottom releases the dress from both slots")
	check(e.equip("glasses") and e.equip("helmet"), "Helmet and glasses can both stay equipped")
	check(inv.rows["eyewear"].state.text == "Hidden by: Sample helmet"
		and e.owner_of("eyewear") == "glasses"
		and female.stage.body.get_profile().head_under == 0, "Helmet hides instead of removing glasses")
	e.remove("helmet")
	check(inv.rows["eyewear"].state.text == "Sample glasses" and female.stage.body.get_profile().head_under == 2,
		"Removing Helmet restores eyewear geometry")
	var path := "user://equipment_inventory_check.json"
	check(female.files.save_shape(path) == OK, "Save equipment in shape file")
	e.restore([])
	check(female.files.open_shape(path) == OK and e.owner_of("eyewear") == "glasses"
		and e.owner_of("bottom") == "trousers", "Restore equipment from shape file")
	var old: Dictionary = female.stage.body.get_profile()
	old["top_over"] = 8
	old["head_under"] = 2
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(old))
	file.close()
	check(female.files.open_shape(path) == OK and e.equipped.size() == 2
		and female.stage.body.get_profile().top_over == 0 and female.stage.body.get_profile().head_under == 0,
		"Legacy save opens without resurrecting the old wardrobe")
	DirAccess.remove_absolute(path)
	female.queue_free()
	await process_frame
	var male := (load("res://character/studio/male_creator.tscn") as PackedScene).instantiate()
	root.add_child(male)
	await process_frame
	check(male.equipment.catalog.size() == 22 and male.equipment.archived_presets.size() == 6, "Male archive intact")
	check(male.equipment.equipped.size() == 1 and male.inventory.rows["underwear_bottom"].state.text == "Boxer briefs"
		and male.inventory.rows["underwear_top"].state.text == "Empty", "Male default underwear")
	male.queue_free()
	await process_frame
	if failures == 0:
		print("Equipment inventory checks passed.")
	quit(1 if failures else 0)
