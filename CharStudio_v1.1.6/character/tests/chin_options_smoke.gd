extends SceneTree

const STUDIO := preload("res://character/studio/creator.tscn")
const MALE := preload("res://character/studio/male_creator.tscn")
const SHAPE_FILES := preload("res://character/studio/shape_files.gd")
var problems := 0

func check(ok: bool, label: String) -> void:
	if not ok:
		problems += 1
		push_error(label)

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var studio := STUDIO.instantiate()
	root.add_child(studio)
	var body: PSXFemaleBody = studio.stage.body
	var buttons: Array = studio.feature_choices.get("face_shape", [])
	var skin: MeshInstance3D = body.get_node("Geometry/FemaleBody")
	var lower := skin.find_blend_shape_by_name("LowerChin")
	check(buttons.size() == 2 and buttons[0].text == "Original" and buttons[1].text == "Lower chin", "Two female chin options")
	check(body.profile_limits("face_shape") == Vector2(0,1) and int(body.get_profile().face_shape) == 1, "Lower chin is the new default")
	check(lower >= 0 and skin.find_blend_shape_by_name("HigherChin") < 0, "Only the original chin target remains")
	check(lower>=0 and is_equal_approx(skin.get_blend_shape_value(lower),1.0), "Lower chin actually deforms the startup mesh")
	if buttons.size() == 2 and lower >= 0:
		buttons[1].pressed.emit()
		check(int(body.get_profile().face_shape) == 1 and is_equal_approx(skin.get_blend_shape_value(lower),1.0), "Lower chin still applies")
		buttons[0].pressed.emit()
		check(int(body.get_profile().face_shape) == 0 and is_zero_approx(skin.get_blend_shape_value(lower)), "Original restores the neutral mesh")
	for chin_id: int in [0,1]:
		body.set_parameter("face_shape",chin_id)
		for height: float in [150.0,168.0,175.0]:
			studio.sliders.height_cm.value=height
			check(body.get_profile().height_cm==height, "Height slider still edits stature")
			check(body.get_profile().face_shape==chin_id and is_equal_approx(skin.get_blend_shape_value(lower),float(chin_id)), "Height never changes the chosen chin")
	body.reset_profile()
	var files := SHAPE_FILES.new()
	files.body = body
	root.add_child(files)
	var path := "user://retired-chin-%d.json" % OS.get_process_id()
	body.apply_profile({"face_shape":1,"eye_shape":1,"brow_style":2,"eye_color":3,"waist":0.15})
	check(files.save_shape(path) == OK, "Save Lower chin")
	body.reset_profile()
	check(files.open_shape(path) == OK and int(body.get_profile().face_shape) == 1, "Lower chin retains its saved ID")
	var prior: Dictionary = body.get_profile()
	prior.face_shape = 2
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(prior))
		file.close()
		check(files.open_shape(path) == OK, "An older preset using retired ID 2 still opens")
		var loaded := body.get_profile()
		check(int(loaded.face_shape) == 0, "Retired preset falls back to Original")
		check(loaded.eye_shape==prior.eye_shape and loaded.brow_style==prior.brow_style and loaded.eye_color==prior.eye_color and is_equal_approx(loaded.waist,prior.waist), "Fallback preserves other settings")
	else:
		check(false, "Write retired preset fixture")
	DirAccess.remove_absolute(path)
	var male := MALE.instantiate()
	root.add_child(male)
	var male_buttons: Array = male.feature_choices.get("face_shape",[])
	check(male_buttons.size() == 2 and male_buttons[0].text == "Tapered" and male_buttons[1].text == "Square jaw", "Male controls unchanged")
	files.free()
	studio.free()
	male.free()
	if problems == 0:
		print("Two chin options verified; retired saves open with Original.")
	quit(0 if problems == 0 else 1)
