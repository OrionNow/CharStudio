extends "res://character/tests/cloaked_operator_parity_smoke.gd"

const Catalog = preload("res://character/studio/faction_outfit_catalog.gd")

func _run() -> void:
	for key: String in Catalog.DESIGNS:
		_verify_parity(key)
	for base: String in ["female", "male"]:
		await _verify_inventory(base)
	if failures == 0:
		print("Five faction outfits: artwork and body-specific uniform pieces, slot independence, and fitting passed on both bases.")
	quit(1 if failures else 0)

func _asset(base: String, key: String, slot: String) -> Dictionary:
	var dir := "res://character/assets/%s_%s" % [key, base]
	var path := dir.path_join(slot + ".gltf")
	if not FileAccess.file_exists(path):
		return {}
	var doc := JSON.parse_string(FileAccess.get_file_as_string(path)) as Dictionary
	doc["_folder"] = dir
	return doc

func _verify_parity(key: String) -> void:
	var spec: Dictionary = Catalog.DESIGNS[key]
	for slot: String in spec.parts:
		var f := _asset("female", key, slot)
		var m := _asset("male", key, slot)
		var which := "%s/%s" % [key, slot]
		if f.is_empty() or m.is_empty():
			check(f.is_empty() and m.is_empty() and slot not in spec.required, which + ": fitted on both bases")
			continue
		if key == "dress_uniform" and slot == "bottom":
			var fp: Dictionary = f.meshes[0].primitives[0]
			var mp: Dictionary = m.meshes[0].primitives[0]
			var fem_accessor: Dictionary = f.accessors[int(fp.attributes.POSITION)]
			var male_accessor: Dictionary = m.accessors[int(mp.attributes.POSITION)]
			check(float(fem_accessor.min[1]) > .55, "Female Dress Uniform keeps its knee skirt")
			check(float(male_accessor.min[1]) < .16 and float(male_accessor.max[1]) > .97,
				"Male Dress Uniform trousers span waist to boots")
			check(m.meshes[0].name == "DressTrousers" and m.images[0].uri == "dress_trousers.png",
				"Male Dress Uniform uses the separately textured trouser mesh")
			continue
		check(f.meshes.size() == m.meshes.size(), which + ": same mesh count")
		for i in mini(f.meshes.size(), m.meshes.size()):
			var fp: Array = f.meshes[i].primitives
			var mp: Array = m.meshes[i].primitives
			check(fp.size() == mp.size(), which + ": same material partitions")
			for j in mini(fp.size(), mp.size()):
				var a: Dictionary = fp[j]
				var b: Dictionary = mp[j]
				var edges := _bytes(f, a.indices)
				var uv := _bytes(f, a.attributes.TEXCOORD_0)
				check(not edges.is_empty() and edges == _bytes(m, b.indices), which + ": same index stream")
				check(not uv.is_empty() and uv == _bytes(m, b.attributes.TEXCOORD_0), which + ": same UVs")
				check(_materials(f,a) == _materials(m,b), which + ": same material/atlas")
				var female := _bytes(f,a.attributes.POSITION)
				var male := _bytes(m,b.attributes.POSITION)
				check(female.size() == male.size() and female != male, which + ": body-specific positions")

func _verify_inventory(base: String) -> void:
	var male := base == "male"
	var editor := (load("res://character/studio/%s.tscn" % ("male_creator" if male else "creator")) as PackedScene).instantiate()
	root.add_child(editor)
	await process_frame
	var body: PSXFemaleBody = editor.stage.body
	var eq = editor.equipment
	var inv = editor.inventory
	body.set_parameter("hair_style", 2)
	editor.inventory_button.button_pressed = true
	for key: String in Catalog.DESIGNS:
		var def: Dictionary = Catalog.DESIGNS[key]
		var title: String = def.name
		check(inv.tile_state.has("outfit/" + title), base + " " + title + ": selectable Current preset")
		if not inv.tile_state.has("outfit/" + title):
			continue
		inv.tile_state["outfit/" + title].button.pressed.emit()
		if inv.confirm.visible:
			inv.confirm.confirmed.emit()
			inv.confirm.hide()
		await process_frame
		var prefix := "current/%s/%s/" % [key, base]
		check(not editor.equipment_meshes.is_empty(), base + " " + title + ": actual fitted scenes attach")
		var preset := inv.tile_state["outfit/" + title].button as Button
		check("Equipped" in preset.tooltip_text, base + " " + title + ": preset marked equipped")
		for slot: String in def.required:
			var id := prefix + slot
			check(eq.owner_of(slot) == id and editor.equipment_meshes.has(id), base + " " + title + ": independent " + slot)
			if not editor.equipment_meshes.has(id):
				continue
			var node: Node3D = editor.equipment_meshes[id]
			var mesh := node as MeshInstance3D if node is MeshInstance3D else node.find_children("*","MeshInstance3D",true,false).front() as MeshInstance3D
			var tall := mesh.find_blend_shape_by_name("HeightPlus")
			var short := mesh.find_blend_shape_by_name("HeightMinus")
			check(tall >= 0 and short >= 0, base + " " + title + ": height morphs on " + slot)
			if tall >= 0 and short >= 0:
				body.apply_profile({"pose":0,"height_cm":190 if male else 175,"waist":.25,"hips":.22,"shoulder_width":.25})
				check(mesh.get_blend_shape_value(tall) > 0, base + " " + title + ": tall A-pose")
				body.apply_profile({"pose":1,"height_cm":160 if male else 150,"waist":-.2,"hips":-.25,"shoulder_width":-.25})
				check(mesh.get_blend_shape_value(short) > 0, base + " " + title + ": short idle")
		var hair_shown := body._hair_nodes.any(func(node: Node3D) -> bool: return node.visible)
		check(hair_shown == (key != "red_lens_armor"), title + ": only closed helmet covers hair")
		if key == "dress_uniform":
			var bottom: Dictionary = eq.catalog[prefix + "bottom"]
			check(bottom.name == ("Striped Dress Trousers" if male else "Striped Dress Skirt"),
				base + ": bottom tile names the correct garment")
			check(eq.owner_of("shoes") == prefix + "shoes", base + ": matching dress boots stay equipped")
			var shirt := prefix + "underwear_top"
			if eq.catalog.has(shirt):
				check(not eq.hidden_by().has(shirt) and editor.equipment_meshes.has(shirt),
					"Dress jacket allows its fitted collared shirt in the opening")
		for other: String in Catalog.DESIGNS:
			if other != key:
				check(not eq.equipped.any(func(id: String) -> bool: return id.begins_with("current/" + other + "/")),
					title + ": no unrelated faction items carried across presets")
		var path := "user://faction_%s_%s.json" % [base, key]
		var chosen: Array = eq.equipped.duplicate()
		check(editor.files.save_shape(path) == OK, title + ": fitted IDs can be saved")
		eq.equip_outfit([])
		check(editor.equipment_meshes.is_empty(), title + ": Nothing clears this preset")
		check(editor.files.open_shape(path) == OK and eq.equipped == chosen, title + ": IDs round-trip")
		DirAccess.remove_absolute(path)
	editor.queue_free()
	await process_frame
