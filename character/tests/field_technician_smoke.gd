extends "res://character/tests/cloaked_operator_parity_smoke.gd"

const FIELD_SLOTS := ["eyewear", "underwear_top", "top", "bottom", "legs"]
const TITLE := "Field Technician"

func _run() -> void:
	for slot: String in FIELD_SLOTS:
		var first := _field_doc("female", slot)
		var second := _field_doc("male", slot)
		if first.is_empty() or second.is_empty():
			check(false, slot + ": both fitted assets exist")
			continue
		var fp: Dictionary = first.meshes[0].primitives[0]
		var mp: Dictionary = second.meshes[0].primitives[0]
		check(_bytes(first, fp.indices) == _bytes(second, mp.indices), slot + ": same triangle indices")
		check(_bytes(first, fp.attributes.TEXCOORD_0) == _bytes(second, mp.attributes.TEXCOORD_0), slot + ": same UVs")
		check(_materials(first, fp) == _materials(second, mp), slot + ": same paint and material")
		var fem := _bytes(first, fp.attributes.POSITION)
		var male := _bytes(second, mp.attributes.POSITION)
		check(fem.size() == male.size() and fem != male, slot + ": body-specific fit on identical topology")
	for base: String in ["female", "male"]:
		await _fit(base)
	if failures == 0:
		print("Field Technician equipment and design parity passed on both bases.")
	quit(1 if failures else 0)

func _field_doc(base: String, slot: String) -> Dictionary:
	var dir := "res://character/assets/field_technician_" + base
	var content := FileAccess.get_file_as_string(dir.path_join(slot + ".gltf"))
	if content.is_empty():
		return {}
	var doc := JSON.parse_string(content) as Dictionary
	doc["_folder"] = dir
	return doc

func _fit(base: String) -> void:
	var male := base == "male"
	var name_ := "male_creator" if male else "creator"
	var editor := (load("res://character/studio/%s.tscn" % name_) as PackedScene).instantiate()
	root.add_child(editor)
	await process_frame
	var body: PSXFemaleBody = editor.stage.body
	body.set_parameter("hair_style", 2)
	var eq = editor.equipment
	var inv = editor.inventory
	editor.inventory_button.button_pressed = true
	if not inv.tile_state.has("outfit/" + TITLE):
		check(false, base + ": outfit has a real Current inventory tile")
		editor.queue_free()
		await process_frame
		return
	inv.tile_state["outfit/" + TITLE].button.pressed.emit()
	if inv.confirm.visible:
		inv.confirm.confirmed.emit()
		inv.confirm.hide()
	await process_frame
	var prefix := "current/field_technician/" + base + "/"
	check(editor.equipment_meshes.size() == 8 and eq.owner_of("chest_armor") == "",
		base + ": eight fitted parts attach, without Comms plate harness")
	for slot: String in FIELD_SLOTS:
		var id := prefix + slot
		check(eq.owner_of(slot) == id and id in eq.items_for(slot, "current"), base + ": " + slot + " has independent Field Technician item")
		if not editor.equipment_meshes.has(id):
			continue
		var node: Node3D = editor.equipment_meshes[id]
		var mesh := node as MeshInstance3D if node is MeshInstance3D else node.find_children("*", "MeshInstance3D", true, false).front() as MeshInstance3D
		var tall := mesh.find_blend_shape_by_name("HeightPlus")
		var short := mesh.find_blend_shape_by_name("HeightMinus")
		check(tall >= 0 and short >= 0, base + ": " + slot + " has both height morphs")
		if tall >= 0 and short >= 0:
			body.apply_profile({"pose":0,"height_cm":190 if male else 175,"waist":.20,"hips":.25,"shoulder_width":.25})
			check(mesh.get_blend_shape_value(tall) > 0, base + ": taller A-pose reaches " + slot)
			body.apply_profile({"pose":1,"height_cm":160 if male else 150,"waist":-.20,"hips":-.25,"shoulder_width":-.25})
			check(mesh.get_blend_shape_value(short) > 0, base + ": shorter idle reaches " + slot)
	check(eq.owner_of("waist") == "current/comms_operator/%s/waist" % base and
		eq.owner_of("hands") == "current/cloaked_operator/%s/hands" % base and
		eq.owner_of("shoes") == "current/cloaked_operator/%s/shoes" % base,
		base + ": belt, gloves and boots are reused without duplicate slots")
	check(body._hair_nodes.any(func(node: Node3D) -> bool: return node.visible), base + ": glasses leave hair visible")
	check(not eq.hidden_by().has(prefix + "underwear_top"), base + ": open collar shows the specifically fitted tee")
	if not male:
		var bra := "legacy/female/top_under/4"
		check(eq.equip(bra, true) and eq.hidden_by().get(bra) == prefix + "top",
			"An unrelated underlayer is still hidden by the jacket's default rule")
		eq.equip(prefix + "underwear_top", true)
	check(eq.equip("current/cloaked_operator/%s/helmet" % base)
		and eq.hidden_by().has(prefix + "eyewear") and eq.owner_of("eyewear") == prefix + "eyewear",
		base + ": a closed helmet hides the glasses without unequipping them")
	eq.remove("helmet")
	check(editor.equipment_meshes.has(prefix + "eyewear"), base + ": glasses return after removing helmet")
	eq.remove("top")
	check(editor.equipment_meshes.has(prefix + "underwear_top"), base + ": tee stays after removing jacket")
	var saved := "user://field_tech_%s_check.json" % base
	var items: Array = eq.equipped.duplicate()
	check(editor.files.save_shape(saved) == OK, base + ": save Field Technician IDs")
	eq.equip_outfit([])
	check(editor.equipment_meshes.is_empty(), base + ": Nothing clears Field Technician")
	check(editor.files.open_shape(saved) == OK and eq.equipped == items, base + ": loadout IDs round-trip")
	DirAccess.remove_absolute(saved)
	editor.queue_free()
	await process_frame
