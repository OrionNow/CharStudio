extends SceneTree

const Fitter = preload("res://character/studio/armor_layer_fit.gd")
var failures := 0
var export_path := ""
var evidence := []

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() == 2 and args[0] == "--export":
		export_path = args[1]
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func _run() -> void:
	for base: String in ["female", "male"]:
		await _base(base)
	if not export_path.is_empty():
		var file := FileAccess.open(export_path,FileAccess.WRITE)
		if file:
			file.store_string(JSON.stringify(evidence))
			file.close()
		else:
			failures += 1
	if failures == 0:
		print("Original armor mesh, fabric compression/restoration, native morphs and stable saves passed.")
	quit(1 if failures else 0)

func _base(base: String) -> void:
	var male := base == "male"
	var main := (load("res://character/studio/%s.tscn" % ("male_creator" if male else "creator")) as PackedScene).instantiate()
	root.add_child(main)
	await process_frame
	var body: PSXFemaleBody = main.stage.body
	var eq = main.equipment
	var red := "current/red_lens_armor/" + base + "/"
	var tech := "current/field_technician/" + base + "/top"
	var comms := "current/comms_operator/" + base + "/bottom"
	var cloak := "current/cloaked_operator/" + base + "/bottom"
	var coat := "legacy/male/top_over/5" if male else "legacy/female/top_over/6"
	var thick := "legacy/male/bottom_over/3" if male else "legacy/female/top_over/7"
	var cases: Array = [[tech,red+"chest_armor"],[comms,red+"legs"],[cloak,red+"legs"],[tech,red+"arms"],["current/dress_uniform/"+base+"/top",red+"arms"],
		[tech,comms,red+"chest_armor",red+"arms",red+"legs",coat]]
	if male:
		cases.append([thick,red+"legs"])
	else:
		cases.append([thick,red+"chest_armor"])
		cases.append([thick,red+"arms",coat])
	var notes := []
	for ids: Array in cases:
		eq.restore([])
		var label := " / ".join(ids)
		check(eq.equip_group(ids), label + " selects all layers")
		for id: String in ids:
			check(not eq.hidden_by().has(id), label + " keeps visible " + id)
		for shape: Dictionary in [
			{"label":"neutral","pose":1,"bust":0., "height_cm":body.neutral_height(),"waist":0.,"hips":0.,"thighs":0.,"arm_thickness":0.},
			{"label":"small_a","pose":0,"bust":-1.,"height_cm":160 if male else 150,"waist":-.4,"hips":-.5,"thighs":-.25,"arm_thickness":-.3},
			{"label":"wide_idle","pose":1,"bust":1.,"height_cm":190 if male else 175,"waist":.75,"hips":.42,"thighs":.4,"arm_thickness":.2}]:
			var profile := shape.duplicate()
			profile.erase("label")
			body.apply_profile(profile)
			var start := Time.get_ticks_usec()
			Fitter.apply(body,eq,main.equipment_meshes)
			var grouped: Dictionary = Fitter._find_items(body,eq,main.equipment_meshes)
			var sample := {}
			for slot: String in grouped:
				var part: MeshInstance3D = Fitter._meshes(grouped[slot]).front()
				if Fitter.ARMOR.has(slot) or slot=="coat":
					check(not part.has_meta(Fitter.ORIGINAL),label+" leaves authored armor and outer-coat resources untouched")
					check(Fitter._pose_points(part,body,true,0)==Fitter._pose_points(part,body,false,0),label+" preserves armor and outer-coat silhouette")
				if Fitter.TARGETS.has(slot):
					var original := part.get_meta(Fitter.ORIGINAL,part.mesh) as ArrayMesh
					check(original.get_blend_shape_count()==part.mesh.get_blend_shape_count(), label + " retains native morphs")
					check(original.surface_get_arrays(0)[Mesh.ARRAY_INDEX] == part.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX],label+" retains triangles")
					check(original.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV] == part.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV], label+" retains UVs")
				if not export_path.is_empty():
					sample[slot] = _record(part,body)
			if not export_path.is_empty():
				notes.append({"ids":ids,"pose":shape.label,"meshes":sample,"fit_usec":Time.get_ticks_usec()-start})
		var file := "user://armor-fitting-test.json"
		var saved: Array = eq.equipped.duplicate()
		check(main.files.save_shape(file)==OK,label+" saves")
		eq.restore([])
		check(main.files.open_shape(file)==OK and saved==eq.equipped,label+" reloads exact equipment IDs")
		DirAccess.remove_absolute(file)
	eq.restore([])
	check(eq.equip_group([red+"chest_armor",tech]),"Attach chest over a jacket")
	var armor: MeshInstance3D = Fitter._meshes(main.equipment_meshes[red+"chest_armor"]).front()
	var fitted_top: MeshInstance3D = Fitter._meshes(main.equipment_meshes[tech]).front()
	var original_top: ArrayMesh = fitted_top.get_meta(Fitter.ORIGINAL,null)
	check(not armor.has_meta(Fitter.ORIGINAL),"Armor keeps its original mesh")
	check(original_top != null and fitted_top.mesh!=original_top,"Underlying jacket tucks rather than expanding armor")
	eq.remove("chest_armor")
	check(fitted_top.mesh==original_top,"Removing armor restores the jacket in place")
	if not export_path.is_empty():
		evidence.append({"base":base,"cases":notes})
	main.queue_free()
	await process_frame

func _record(part: MeshInstance3D, body: PSXFemaleBody) -> Dictionary:
	var before := Fitter._pose_points(part,body,true,0)
	var after := Fitter._pose_points(part,body,false,0)
	var indices: PackedInt32Array = part.mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX]
	return {"before":_flat(before),"after":_flat(after),"indices":Array(indices)}
func _flat(v: PackedVector3Array) -> Array:
	var out := []
	out.resize(v.size()*3)
	for i in v.size():
		out[i*3] = snappedf(v[i].x,.00001)
		out[i*3+1] = snappedf(v[i].y,.00001)
		out[i*3+2] = snappedf(v[i].z,.00001)
	return out
