extends SceneTree
## Run with godot --headless -s res://character/tests/head_remodel_smoke.gd after import.
const Fit := preload("res://character/studio/armor_layer_fit.gd")
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	if not ok:
		push_error(label)
		failures += 1

func _run() -> void:
	change_scene_to_file(ProjectSettings.get_setting("application/run/main_scene"))
	await scene_changed
	for male: bool in [true, false]:
		# Let the creator finish its deferred session and scroll restoration.
		await process_frame
		await process_frame
		var editor = current_scene
		check(editor.male_base == male, "Creator opened the expected base")
		_check_head(editor, male)
		if male:
			var picker: OptionButton
			for button: OptionButton in editor.find_children("*", "OptionButton", true, false):
				if button.item_count == 2 and button.get_item_text(0) == "Female base":
					picker = button
					break
			if not picker:
				push_error("Missing creator base picker")
				quit(1)
				return
			picker.item_selected.emit(0)
			await scene_changed
	if failures == 0:
		print("Both remodeled heads, jaw options, neck joins and rigid height tracking passed.")
	quit(int(failures > 0))

func _check_head(editor, male: bool) -> void:
	var body: PSXFemaleBody = editor.stage.body
	var skin: MeshInstance3D = body.get_node("Geometry/MaleBody" if male else "Geometry/FemaleBody")
	var arrays := skin.mesh.surface_get_arrays(0)
	var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var rest: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var collar := {}
	var head := {}
	for i in uv.size():
		if uv[i].x >= 3.5:
			collar[rest[i]] = i
		elif uv[i].x > 1.5:
			head[rest[i]] = i
	var joins: Array[Vector2i] = []
	for point: Vector3 in collar:
		if head.has(point):
			joins.append(Vector2i(head[point], collar[point]))
	check(joins.size() == (24 if male else 16), "Full neck weld retained")
	var default_face := 0 if male else 1
	check(int(body.get_profile().face_shape) == default_face, "Default face ID")
	var first_shelf := 0.0
	var first_tip := 0.0
	for option in 2:
		editor.feature_choices.face_shape[option].pressed.emit()
		check(int(body.get_profile().face_shape) == option, "Creator applies the selected face")
		var neutral := Fit._pose_points(skin, body, false, 0)
		var chin := Vector3(0, INF, 0)
		var shelf := 0.0
		for i: int in head.values():
			if absf(neutral[i].x) < .002 and neutral[i].z > .090 and neutral[i].y < chin.y:
				chin = neutral[i]
		for i: int in head.values():
			if neutral[i].z > .090 and neutral[i].y < chin.y + .004:
				shelf = maxf(shelf, absf(neutral[i].x))
		check(is_finite(chin.y) and chin.z > .100, "Chin stays forward of the throat")
		if option == 0:
			first_shelf = shelf
			first_tip = chin.y
		elif male:
			check(shelf > first_shelf + .004, "Square jaw widens the chin")
		else:
			check(chin.y < first_tip - .005, "Lower chin moves the tip down")
		if option == default_face:
			check(shelf > .023 if male else shelf < .021, "Flat male chin and tapered female chin")
		for end in 2:
			var limits := {"pose": end}
			for key: String in body.rules.bounds:
				limits[key] = float(body.rules.bounds[key][end]) / PSXFemaleBody.Rules.scale_for(key)
			body.apply_profile(limits)
			var posed := Fit._pose_points(skin, body, false, 0)
			var travel := Vector3.UP * (float(body.get_profile().height_cm) - body.neutral_height()) * .01 / body.neutral_height_scale()
			var gap := 0.0
			var drift := 0.0
			for pair in joins:
				gap = maxf(gap, posed[pair.x].distance_to(posed[pair.y]))
			for i: int in head.values():
				if neutral[i].z > .06 or neutral[i].y > 1.48:
					drift = maxf(drift, (posed[i] - neutral[i]).distance_to(travel))
			check(gap < .00001, "Neck remains closed at slider limits")
			check(drift < .00001, "Height moves the head without distorting it")
		body.reset_profile()
