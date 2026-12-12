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
	_synthetic_seating()
	_synthetic_sleeve_face()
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
		print("Body-seated armor, fabric compression/restoration, native morphs and stable saves passed.")
	quit(1 if failures else 0)

func _synthetic_seating() -> void:
	# This loose unregistered plate stands in for a future asset. Its correct
	# fit is discoverable from geometry and its slot, not an item name.
	var plate := PackedVector3Array([Vector3(-.06,1.14,.15),Vector3(.06,1.14,.15),Vector3(.0,1.28,.15)])
	var tris := PackedInt32Array([0,1,2])
	var skin = _synthetic_skin(.08)
	var AIR := .014
	var n := Fitter._fallback_normals(plate,PackedInt32Array([0,2,1]))
	check(n[0].is_equal_approx(Vector3.BACK) and n[2].is_equal_approx(Vector3.BACK),
		"A clockwise future plate with no authored normals can take part in clearance checks")
	var out := Fitter._seat_surface(plate,plate,tris,skin,"chest_armor",{},AIR)
	for i in out.size():
		check(out[i].z<-.011 and out[i].length()<=.0401,"A new loose chest plate automatically seats against the base")
	var raised = _synthetic_skin(.147)
	var floor := Fitter._seat_surface(plate,plate,tris,raised,"chest_armor",{},AIR)
	check(floor[0].length()<out[0].length()*.2,"A bulging face interior prevents sinking despite clearance at plate corners")
	var near := PackedVector3Array([Vector3(-.06,1.14,.09),Vector3(.06,1.14,.09),Vector3(.0,1.28,.09)])
	var near_move := Fitter._seat_surface(near,near,tris,skin,"chest_armor",{},AIR)
	check(near_move[0].is_zero_approx() and near_move[1].is_zero_approx() and near_move[2].is_zero_approx(),"A close plate is left alone")

func _synthetic_sleeve_face() -> void:
	# The corners all clear the skin, but the exposed face crosses a
	# convex upper-arm surface if nearby armor pulls the corners inward.
	var sleeve := PackedVector3Array([
		Vector3(.14,1.14,.15), Vector3(.26,1.14,.15), Vector3(.20,1.28,.15)])
	var tris := PackedInt32Array([0,1,2])
	var skin := _synthetic_skin(.147,.20)
	var pull := Vector3(0.,0.,-.018)
	var offset := PackedVector3Array([pull,pull,pull])
	for corner in sleeve:
		check(Fitter._within_skin(corner,pull,skin).is_equal_approx(pull),"A sleeve corner alone clears the skin")
	Fitter._fabric_face_guard(sleeve,sleeve,tris,offset,
		PackedVector3Array([pull,Vector3.ZERO,Vector3.ZERO]),skin,{},["shoulders","arms"])
	check(offset[1].length()<pull.length()*.5 and offset[2].length()<pull.length()*.5,
		"Exposed sleeve edges retain clearance across the face, not just at its corners")
	check(offset[0].length()<pull.length() and offset[0].length()>offset[1].length(),
		"The plate-facing edge also relaxes enough to protect the triangle it shares")

func _synthetic_skin(peak: float, lateral: float = 0.) -> RefCounted:
	var p := PackedVector3Array([Vector3(-.12,1.11,.08),Vector3(.12,1.11,.08),
		Vector3(.12,1.33,.08),Vector3(-.12,1.33,.08),Vector3(0.,1.1866667,peak)])
	for i in p.size():
		p[i].x += lateral
	var f := PackedInt32Array([0,1,4,1,2,4,2,3,4,3,0,4])
	var n := PackedVector3Array()
	n.resize(p.size())
	n.fill(Vector3.FORWARD * -1.)
	var s := Fitter.CollisionSurface.new()
	s.append(p,f,n)
	s.index()
	return s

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
				if slot=="coat":
					var pre := Fitter._pose_points(part,body,true,0)
					var now := Fitter._pose_points(part,body,false,0)
					var local := pre.size()==now.size()
					for i in mini(pre.size(),now.size()):
						local = local and pre[i].distance_to(now[i])<=.0106
					check(local and not part.has_meta(Fitter.ARMOR_ORIGINAL),label+" outer-coat relief is local and limited to 1 cm")
				if Fitter.ARMOR.has(slot):
					_assert_seat(part,body,slot,label)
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
	var seated := Fitter._pose_points(armor,body,false,0)
	eq.remove("top")
	Fitter.apply(body,eq,main.equipment_meshes)
	check(Fitter._pose_points(armor,body,false,0)==seated,"Removing the top cannot move the armor")
	check(eq.equip_group([tech]),"Reattach the jacket")
	Fitter.apply(body,eq,main.equipment_meshes)
	check(Fitter._pose_points(armor,body,false,0)==seated,"Adding cloth cannot expand the body-seated armor")
	fitted_top = Fitter._meshes(main.equipment_meshes[tech]).front()
	original_top = fitted_top.get_meta(Fitter.ORIGINAL,null)
	check(original_top != null and fitted_top.mesh!=original_top,"Underlying jacket tucks under the plate")
	eq.remove("chest_armor")
	check(fitted_top.mesh==original_top,"Removing armor restores the jacket in place")
	eq.restore([])
	check(eq.equip_group([red+"chest_armor",red+"arms",coat,tech]),"Fit an open outer coat on top of the armor")
	Fitter.apply(body,eq,main.equipment_meshes)
	var coat_mesh: MeshInstance3D = Fitter._meshes(main.equipment_meshes[coat]).front()
	var original_coat: ArrayMesh = coat_mesh.get_meta(Fitter.ORIGINAL,coat_mesh.mesh)
	eq.remove("chest_armor")
	eq.remove("arms")
	Fitter.apply(body,eq,main.equipment_meshes)
	check(is_instance_valid(coat_mesh) and coat_mesh.mesh == original_coat,"Removing every plate restores the coat in place")
	if not export_path.is_empty():
		evidence.append({"base":base,"cases":notes})
	main.queue_free()
	await process_frame

func _assert_seat(part: MeshInstance3D, body: PSXFemaleBody, slot: String, label: String) -> void:
	var original: ArrayMesh = part.get_meta(Fitter.ARMOR_ORIGINAL,part.mesh)
	var rails := Fitter._rails(body)
	check(original.get_blend_shape_count()==part.get_blend_shape_count(),label+" armor retains native morphs")
	for surface in original.get_surface_count():
		var before := Fitter._pose_points(part,body,true,surface)
		var after := Fitter._pose_points(part,body,false,surface)
		var in_only := before.size()==after.size()
		for i in mini(before.size(),after.size()):
			var offset := after[i]-before[i]
			if offset.length_squared()<.0000000025:
				continue
			if offset.dot(Fitter._ray(before[i],slot,rails))>.0005 or offset.length()>float(Fitter.SEAT_LIMIT[slot])+.0005:
				in_only = false
		check(in_only,label+" "+slot+" moves only inward within its allowance")
		check(original.surface_get_arrays(surface)[Mesh.ARRAY_INDEX] == part.mesh.surface_get_arrays(surface)[Mesh.ARRAY_INDEX],label+" armor retains indices")
		check(original.surface_get_arrays(surface)[Mesh.ARRAY_TEX_UV] == part.mesh.surface_get_arrays(surface)[Mesh.ARRAY_TEX_UV],label+" armor retains UVs")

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
