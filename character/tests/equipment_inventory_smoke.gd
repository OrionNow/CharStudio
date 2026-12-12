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
	check(inv.rows.size() == 21 and inv.grid.columns == 2, "Twenty slots plus Outfits in a two-column tile browser")
	check(not inv.panel.visible and female.sidebar.visible, "Body editor opens normally")
	female.inventory_button.button_pressed = true
	await process_frame
	check(inv.panel.visible and not female.sidebar.visible, "Inventory opens the category browser")
	check(inv.panel.get_global_rect().end.x <= female.stage.get_global_rect().position.x
		and inv.rows["outfits"].get_global_rect().end.x <= inv.grid_scroll.get_global_rect().position.x,
		"Categories are left of the item tile grid and the live character")
	check(e.catalog.values().filter(func(item: Dictionary) -> bool: return item.category == "legacy").size() >= 54 and e.outfits_for("legacy").size() == 13, "Female archive includes all wardrobe and presets")
	check(e.equipped.size() == 2 and "Sports bra" in inv.rows["underwear_top"].tooltip_text
		and "Boyshorts" in inv.rows["underwear_bottom"].tooltip_text, "Female default underwear")
	check(e.items_for("top", "legacy").has("legacy/female/top_over/8")
		and not e.equip("legacy/female/bottom_over/1"),
		"Legacy dresses are mapped, but the duplicate Mechanic alias does not equip")
	inv.legacy_tab.pressed.emit()
	check(inv.selection == "outfits" and inv.category == "legacy" and inv.grid.get_child_count() == 14,
		"Show Nothing and all thirteen Legacy female presets")
	inv.tile_state["outfit/Laboratory"].button.pressed.emit()
	var profile: Dictionary = female.stage.body.get_profile()
	check(e.equipped.size() == 8 and profile.head_under == 2 and profile.top_over == 0
		and female.equipment_meshes.has("legacy/female/top_over/6")
		and profile.bottom_over == 3 and profile.feet_under == 2 and profile.feet_over == 3
		and profile.hands_under == 1 and profile.top_under == 0 and profile.bottom_under == 0,
		"Laboratory tile equips exactly the six intended legacy pieces")
	check(female.stage.body.equipped_meshes.size() == 3 and female.equipment_meshes.has("legacy/female/top_over/6"), "Laboratory glasses, independent coat, dress and shoes attach")
	check("Occupied by: Belted sheath dress" in inv.rows["bottom"].tooltip_text
		and "Hidden" in inv.rows["underwear_top"].text, "Dress occupies Bottom and hides but keeps underwear")
	e.remove("shoes")
	check(female.stage.body.get_profile().feet_under == 2, "Tights stay equipped when shoes are removed")
	e.remove("bottom")
	check(e.owner_of("top").is_empty() and female.stage.body.get_profile().top_under == 1
		and female.equipment_meshes.has("legacy/female/top_over/6"), "Removing dress keeps coat and restores underwear")
	check(e.equip_group(e.LAB_ITEMS) and e.owner_of("top") == e.owner_of("bottom"),
		"Repeated equip restores the complete preset without duplicates")
	var save_lab := "user://equipment_lab_check.json"
	check(female.files.save_shape(save_lab) == OK, "Save the laboratory loadout")
	e.restore(null)
	check(female.files.open_shape(save_lab) == OK and female.stage.body.get_profile().bottom_over == 3
		and female.stage.body.get_profile().feet_under == 2, "Laboratory loadout round-trips with its layers")
	DirAccess.remove_absolute(save_lab)
	inv.tile_state["outfit/Mechanic"].button.pressed.emit()
	if inv.confirm.visible:
		inv.confirm.confirmed.emit()
		inv.confirm.hide()
	var coveralls: String = e.owner_of("top")
	profile = female.stage.body.get_profile()
	var tank: String = e.owner_of("underwear_top")
	var gloves: String = e.owner_of("hands")
	check(coveralls == e.owner_of("bottom") and coveralls != tank and coveralls != gloves
		and not e.hidden_by().has(tank) and profile.feet_over == 10
		and female.equipment_meshes.has(coveralls) and female.equipment_meshes.has(tank)
		and female.equipment_meshes.has(gloves),
		"Mechanic coveralls, exposed black tank, gloves and work boots are independently equipped")
	e.remove("hands")
	check(female.equipment_meshes.has(coveralls) and female.equipment_meshes.has(tank)
		and not female.equipment_meshes.has(gloves), "Removing work gloves does not remove the outfit")
	e.remove("top")
	check(e.owner_of("bottom").is_empty() and female.equipment_meshes.has(tank),
		"Removing the jumpsuit frees both slots without removing the tank")
	inv.tile_state["outfit/Field fatigues"].button.pressed.emit()
	if inv.confirm.visible:
		inv.confirm.confirmed.emit()
		inv.confirm.hide()
	profile = female.stage.body.get_profile()
	check(e.owner_of("top") != e.owner_of("bottom") and profile.feet_over == 12 and profile.hands_under == 1
		and not e.owner_of("chest_armor").is_empty() and not e.owner_of("waist").is_empty()
		and not e.owner_of("legs").is_empty() and female.equipment_meshes.size() == 5,
		"Field Fatigues have separate clothing, field kit, gloves and boots")
	inv.tile_state["outfit/Parade officer"].button.pressed.emit()
	if inv.confirm.visible:
		inv.confirm.confirmed.emit()
		inv.confirm.hide()
	var tunic: String = e.owner_of("top")
	profile = female.stage.body.get_profile()
	check(tunic == e.owner_of("bottom") and tunic != e.owner_of("waist")
		and not e.owner_of("shoulders").is_empty() and profile.head_over == 1
		and profile.feet_over == 11 and profile.feet_under == 1 and female.equipment_meshes.size() == 3,
		"Parade tunic takes Top/Bottom; belt and epaulettes are separate")
	e.remove("shoes")
	check(female.stage.body.get_profile().feet_under == 1, "Parade thigh-highs remain after removing the boots")
	e.equip_outfit(e.LAB_ITEMS)

	var retained_height: float = female.stage.body.get_profile().height_cm
	inv.tile_state["outfit/Casual hoodie"].button.pressed.emit()
	await process_frame
	check(inv.confirm.visible and "Open lab coat" in inv.confirm.dialog_text,
		"Full outfit switch names lab pieces that will be removed")
	inv.confirm.confirmed.emit()
	inv.confirm.hide()
	profile = female.stage.body.get_profile()
	check(e.equipped.size() == 6 and profile.top_over == 7 and profile.bottom_over == 4
		and profile.feet_under == 3 and profile.feet_over == 4 and profile.bottom_under == 0
		and profile.head_under == 0 and profile.hands_under == 0 and e.owner_of("coat").is_empty(),
		"Casual Hoodie equips its six pieces and clears unrelated lab clothing")
	check("Hidden by: Casual hoodie" in inv.rows["underwear_top"].tooltip_text,
		"Striped bra is retained but hidden under the hoodie")
	inv.tile_state["outfit/Nothing"].button.pressed.emit()
	await process_frame
	check(inv.confirm.visible and "Casual hoodie" in inv.confirm.dialog_text,
		"Nothing confirms clearing the current outfit")
	inv.confirm.confirmed.emit()
	inv.confirm.hide()
	profile = female.stage.body.get_profile()
	check(e.equipped == e.defaults and profile.top_under == 1 and profile.bottom_under == 1
		and profile.top_over == 0 and profile.feet_over == 0 and profile.height_cm == retained_height,
		"Nothing restores only base underwear without changing height")
	inv.open_slot("underwear_top")
	await process_frame
	check(inv.category == "current" and inv.tile_state.has("current/field_technician/female/underwear_top"),
		"Underwear Top opens the Current tab with the mapped tee")
	inv.legacy_tab.pressed.emit()
	check(inv.category == "legacy" and inv.tile_state.has("legacy/female/mechanic/tank") and inv.tile_state.has(""),
		"Underwear Top lists the new Mechanic tank and remove")
	inv.current_tab.pressed.emit()
	check(not inv.empty.visible and inv.tile_state.has("current/field_technician/female/underwear_top")
		and inv.tile_state.has("current/dress_uniform/female/underwear_top") and inv.tile_state.has(""),
		"Current tab contains both fitted shirts and remove")

	# Coat layering uses independent fitted meshes, never the old one-mesh channel.
	var striped := "legacy/female/bottom_under/3"
	check(e.equip_outfit(e.CASUAL_ITEMS), "Equip the Casual Hoodie baseline before coat checks")
	check(e.owner_of("underwear_bottom") == striped and e.hidden_by().get(striped) == "legacy/female/bottom_over/4",
		"Default Bottom coverage hides striped underwear without unequipping it")
	e.remove("bottom")
	check(e.owner_of("underwear_bottom") == striped and female.stage.body.get_profile().bottom_under == 3,
		"Removing the shorts restores the selected underwear")
	var coat := "legacy/female/top_over/6"
	var hoodie := "legacy/female/top_over/7"
	var shorts := "legacy/female/bottom_over/4"
	check(e.equip_outfit(e.CASUAL_ITEMS) and e.equip(coat), "Coat equips over Casual Hoodie")
	var coated: Dictionary = e.visible_scene_items()
	check(coated.has(hoodie) and coated.has(shorts) and coated.has(coat) and female.equipment_meshes.size() == 3,
		"Coat mounts both independently fitted underlayers")
	check(e.hidden_by().get(striped) == shorts and not female.stage.body.equipped_meshes.has("bottom_under")
		and female.stage.body.get_profile().feet_under == 3,
		"Layered shorts still hide underwear but socks remain visible")

	check(female.stage.body.get_profile().top_over == 0 and female.stage.body.get_profile().bottom_over == 0
		and not female.stage.body.equipped_meshes.has("top_over") and not female.stage.body.equipped_meshes.has("bottom_over"),
		"Original full meshes do not render in addition to fitted ones")
	var hoodie_root: Node3D = female.equipment_meshes[hoodie]
	var hoodie_fit := hoodie_root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var bust_index := hoodie_fit.find_blend_shape_by_name("BustPlus")
	female.stage.body.set_parameter("bust", .5)
	check(bust_index >= 0 and hoodie_fit.get_blend_shape_value(bust_index) > 0,
		"The fitted hoodie follows the body slider")
	var coat_path := "user://equipment_coat_check.json"
	check(female.files.save_shape(coat_path) == OK, "Save the layered outfit")
	e.remove("coat")
	check(female.equipment_meshes.is_empty() and female.stage.body.get_profile().top_over == 7
		and female.stage.body.get_profile().bottom_over == 4, "Removing Coat restores both original garments")
	check(female.files.open_shape(coat_path) == OK and female.equipment_meshes.size() == 3,
		"Reloading reconstructs both layered fits")
	DirAccess.remove_absolute(coat_path)
	e.catalog["unfitted"] = {"name": "Unfitted sweater", "category": "current", "slots": ["top"]}
	check(e.equip("unfitted", true) and not e.hidden_by().has("unfitted"),
		"An open coat keeps the selected top visible")
	e.remove("coat")
	check(e.owner_of("top") == "unfitted" and not e.hidden_by().has("unfitted"),
		"Removing an open coat leaves the selected top alone")
	e.restore(null)

	e.catalog["flared_skirt"] = {"name": "Sample open skirt", "category": "current",
		"slots": ["bottom"], "reveals_slots": ["underwear_bottom"]}
	check(e.equip("flared_skirt") and e.hidden_by().is_empty(),
		"Authored openings can opt out of the default occlusion")
	e.restore(null)

	# Test-only pieces exercise the rules without mapping any production outfit.
	e.catalog["dress"] = {"name": "Sample dress", "category": "current", "slots": ["top", "bottom"]}
	e.catalog["trousers"] = {"name": "Sample trousers", "category": "current", "slots": ["bottom"]}
	e.catalog["glasses"] = {"name": "Sample glasses", "category": "current", "slots": ["eyewear"], "render": {"head_under":2}}
	e.catalog["helmet"] = {"name": "Sample helmet", "category": "current", "slots": ["helmet"], "hides": ["eyewear"], "priority": 10}
	check(e.equip("dress"), "Equip a two-slot item")
	check(e.owner_of("bottom") == e.owner_of("top") and "Occupied by: Sample dress" in inv.rows["bottom"].tooltip_text,
		"Both slots point to the same item and the secondary slot is visibly occupied")
	inv.open_slot("bottom")
	await process_frame
	check(inv.info.text.contains("Top + Bottom"), "Secondary slot opens the same dress details")
	inv._pick(["trousers"])
	await process_frame
	check(inv.confirm.visible and "Sample dress (Top, Bottom)" in inv.confirm.dialog_text
		and e.owner_of("top") == "dress", "Show both affected slots before replacing")
	inv.confirm.confirmed.emit()
	inv.confirm.hide()
	check(e.owner_of("top").is_empty() and e.owner_of("bottom") == "trousers",
		"Replacing Bottom releases the dress from both slots")
	check(e.equip("glasses") and e.equip("helmet"), "Helmet and glasses can both stay equipped")
	check("Hidden by: Sample helmet" in inv.rows["eyewear"].tooltip_text
		and e.owner_of("eyewear") == "glasses"
		and female.stage.body.get_profile().head_under == 0, "Helmet hides instead of removing glasses")
	e.remove("helmet")
	check("Sample glasses" in inv.rows["eyewear"].tooltip_text and female.stage.body.get_profile().head_under == 2,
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
	check(male.equipment.catalog.values().filter(func(item: Dictionary) -> bool: return item.category == "legacy").size() >= 22 and male.equipment.outfits_for("legacy").size() == 6, "Male archive intact")
	check(male.equipment.equipped.size() == 1 and "Boxer briefs" in male.inventory.rows["underwear_bottom"].tooltip_text
		and "Empty" in male.inventory.rows["underwear_top"].tooltip_text, "Male default underwear")
	male.inventory_button.button_pressed = true
	check(male.inventory.tile_state.has("outfit/Nothing"), "Nothing is available for male base too")
	male.inventory.tile_state["outfit/Nothing"].button.pressed.emit()
	check(male.equipment.equipped == male.equipment.defaults, "Nothing keeps default boxer briefs")
	male.queue_free()
	await process_frame
	if failures == 0:
		print("Equipment inventory checks passed.")
	quit(1 if failures else 0)
