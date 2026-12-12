extends SceneTree
## Export posed creator meshes for the five-view armor fit audit.
## Run with -- OUTPUT.json [quick|catalogue|chest-only] after importing the project.
const Fit = preload("res://character/studio/armor_layer_fit.gd")
const Equipment = preload("res://character/studio/equipment.gd")
var errors := 0
var capture: Array = []

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.is_empty():
		printerr("Usage: -- output.json [quick|catalogue|chest-only]")
		quit(2)
		return
	for sex: String in ["female", "male"]:
		var before := capture.size()
		await _base(sex, args.has("quick"), args.has("catalogue"), args.has("chest-only"))
		if capture.size() == before:
			push_error(sex + ": no armor fit samples were captured")
			errors += 1
	if errors:
		quit(1)
		return
	var file := FileAccess.open(args[0], FileAccess.WRITE)
	if file == null:
		quit(2)
		return
	file.store_string(JSON.stringify(capture))
	file.close()
	print("Sampled %d creator loadout/pose combinations (%d mount errors)." % [capture.size(), errors])
	quit(1 if errors else 0)

func _base(sex: String, quick: bool, catalogue: bool, chest_only: bool) -> void:
	var male := sex == "male"
	var editor = load("res://character/studio/%s.tscn" % ("male_creator" if male else "creator")).instantiate()
	root.add_child(editor)
	await process_frame
	var body: PSXFemaleBody = editor.stage.body
	var eq: Equipment = editor.equipment
	var profiles := {
		"neutral": {"pose": 1, "height_cm": body.neutral_height(), "bust": 0.0, "waist": 0., "hips": 0., "thighs": 0., "arm_thickness": 0., "shoulder_width": 0.},
		"compact": {"pose": 1, "height_cm": 160 if male else 150, "bust": -1., "waist": -.4, "hips": -.4, "thighs": -.35, "arm_thickness": -.3, "shoulder_width": -.25},
		"broad": {"pose": 1, "height_cm": 190 if male else 175, "bust": 1., "waist": .7, "hips": .45, "thighs": .5, "arm_thickness": .4, "shoulder_width": .4},
		"a_pose": {"pose": 0, "height_cm": body.neutral_height(), "bust": .45, "waist": .2, "hips": .2, "thighs": .25, "arm_thickness": .2, "shoulder_width": .2},
	}
	var choices: Dictionary = eq.outfits_for("current").merged(eq.outfits_for("legacy"))
	var cases := {}
	var all_cloth := {"top": [], "bottom": []}
	for title: String in choices:
		var parts: Array = choices[title].items
		var armor := parts.filter(func(id: String) -> bool:
			return eq.entry(id).slots.any(func(slot: String) -> bool: return slot in Fit.ARMOR))
		if not armor.is_empty():
			cases[title] = parts
		for slot: String in all_cloth:
			for id: String in parts:
				if eq.entry(id).slots == [slot] and not id in all_cloth[slot]:
					all_cloth[slot].append(id)
	if not quick:
		var full_presets := cases.duplicate()
		var tech := "current/field_technician/%s/top" % sex
		var trousers := "current/comms_operator/%s/bottom" % sex
		var coat := "legacy/male/top_over/5" if male else "legacy/female/top_over/6"
		for title: String in full_presets:
			var armor: Array = full_presets[title].filter(func(id: String) -> bool:
				return eq.entry(id).slots.any(func(slot: String) -> bool: return slot in Fit.ARMOR))
			cases[title + " / base only"] = armor
			cases[title + " / mixed"] = armor + [tech, trousers, coat]
		# Exercise each available separate top and bottom as a mix with the
		# full-coverage Red-Lens plates, not only an outfit's matching liner.
		var red := "current/red_lens_armor/%s/" % sex
		for id: String in all_cloth.top:
			cases["Chest mix: " + id] = [id, red+"chest_armor", red+"shoulders", red+"arms"]
		for id: String in all_cloth.bottom:
			cases["Leg mix: " + id] = [id, red+"legs"]
	if catalogue:
		# Additional mixed-pair sweep: include every distinct solid armor item
		# and compatible stand-alone clothing item in the live catalogue, even
		# if neither belongs to a look preset. Other independent items/poses
		# are covered by the dressed, mixed and bare cases above.
		var gear_entries := eq.catalog.keys().filter(func(id: String) -> bool:
			return eq.entry(id).slots.any(func(slot: String) -> bool: return slot in Fit.ARMOR))
		var garment_entries := eq.catalog.keys().filter(func(id: String) -> bool:
			return eq.entry(id).slots.any(func(slot: String) -> bool: return slot in Fit.TARGETS))
		for armor: String in gear_entries:
			var armor_slots: Array = eq.entry(armor).slots
			for garment: String in garment_entries:
				var garment_slots: Array = eq.entry(garment).slots
				if eq._group_slots([armor,garment]) == null:
					continue
				var layers := garment_slots.any(func(slot: String) -> bool:
					return Fit.OVER.get(slot,[]).any(func(zone: String) -> bool: return zone in armor_slots))
				if layers:
					cases["catalogue " + armor + " / " + garment] = [armor,garment]
	if chest_only:
		cases.clear()
		var layers := [
			"current/flight_crew/%s/top"%sex, "current/field_technician/%s/top"%sex,
			"current/red_lens_armor/%s/top"%sex]
		if not male:
			layers.append("legacy/female/top_under/5")
		for top: String in layers:
			cases["Sleeves baseline / " + top] = [top]
			for name: String in ["flight_crew","cloaked_operator","red_lens_armor"]:
				cases["Chest only " + name + " / " + top] = [top,"current/%s/%s/chest_armor"%[name,sex]]
	for label: String in cases:
		if not eq.equip_outfit(cases[label]):
			errors += 1
			push_error(label + ": preset failed to mount")
			continue
		for fit: String in profiles:
			if label.begins_with("catalogue ") and fit != "neutral":
				continue
			if label.contains(" mix: ") and not fit in ["neutral", "broad"]:
				continue
			body.apply_profile(profiles[fit])
			Fit.apply(body, eq, editor.equipment_meshes)
			var grouped := Fit._find_items(body, eq, editor.equipment_meshes)
			if label.begins_with("Chest only "):
				var top: Node3D = grouped.get("top",grouped.get("underwear_top"))
				if top != null:
					_check_sleeves(top,body,"%s / %s / %s"%[sex,label,fit])
			var meshes := {}
			for slot: String in grouped:
				if slot not in ["chest_armor", "shoulders", "arms", "legs", "top", "bottom", "coat", "face", "underwear_top", "underwear_bottom"]:
					continue
				meshes[slot] = _parts(grouped[slot], body)
			var skin: Array[MeshInstance3D] = Fit._meshes(body.get_node("Geometry")).filter(
				func(m: MeshInstance3D) -> bool: return String(m.name).to_lower().ends_with("body"))
			if not skin.is_empty():
				meshes["skin"] = _parts(skin[0],body)
			if meshes.get("skin", []).is_empty():
				errors += 1
				push_error("%s / %s / %s: missing body geometry" % [sex,label,fit])
			var hidden := eq.hidden_by()
			for slot: String in Fit.ARMOR:
				var id := eq.owner_of(slot)
				if not id.is_empty() and not hidden.has(id) and meshes.get(slot, []).is_empty():
					errors += 1
					push_error("%s / %s / %s: %s has no visible geometry" % [sex,label,fit,slot])
			capture.append({"base": sex, "case": label, "fit": fit, "items": cases[label], "meshes": meshes})
	editor.queue_free()
	await process_frame

func _check_sleeves(node: Node3D, body: PSXFemaleBody, label: String) -> void:
	var rails := Fit._rails(body)
	for part: MeshInstance3D in Fit._meshes(node):
		if not part.visible or not part.mesh is ArrayMesh:
			continue
		for surface in part.mesh.get_surface_count():
			var authored := Fit._pose_points(part,body,true,surface)
			var fitted := Fit._pose_points(part,body,false,surface)
			for i in mini(authored.size(),fitted.size()):
				if Fit._on_sleeve(authored[i],rails) and authored[i].distance_squared_to(fitted[i])>.00000025:
					errors += 1
					push_error(label+": torso-only armor moved an uncovered sleeve vertex")
					return

func _parts(node: Node3D, body: PSXFemaleBody) -> Array:
	var result := []
	for part: MeshInstance3D in Fit._meshes(node):
		if not part.visible or not part.mesh is ArrayMesh:
			continue
		for surface in part.mesh.get_surface_count():
			var a: Array = part.mesh.surface_get_arrays(surface)
			var v := Fit._pose_points(part, body, false, surface)
			var ids: PackedInt32Array = a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
			if ids.is_empty():
				ids.resize(v.size())
				for i in v.size():
					ids[i] = i
			var pos := []
			pos.resize(v.size()*3)
			for i in v.size():
				pos[3*i] = snappedf(v[i].x,.00001)
				pos[3*i+1] = snappedf(v[i].y,.00001)
				pos[3*i+2] = snappedf(v[i].z,.00001)
			result.append({"p":pos,"f":Array(ids)})
	return result
