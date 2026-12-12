extends SceneTree

const STUDIO := preload("res://character/studio/creator.tscn")
const MALE := preload("res://character/studio/male_creator.tscn")
const FILES := preload("res://character/studio/shape_files.gd")
var failures := 0

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func shape(skin: MeshInstance3D, key: String) -> float:
	var i := skin.find_blend_shape_by_name(key)
	check(i >= 0, "Expected blend shape: " + key)
	return skin.get_blend_shape_value(i) if i >= 0 else NAN

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var studio := STUDIO.instantiate()
	root.add_child(studio)
	var body: PSXFemaleBody = studio.stage.body
	var skin: MeshInstance3D = body.get_node("Geometry/FemaleBody")
	check(body.get_profile().arm_thickness == 0.0 and studio.sliders.arm_thickness.value == 0.0,
			"Female Arm thickness reads zero by default")
	check(body.get_profile().pose == 1 and is_equal_approx(shape(skin,"IdleArms"),1.0),
			"Standing Idle is selected on launch")
	body.set_parameter("pose",0)
	check(is_equal_approx(shape(skin,"ArmThicknessMinus"),0.5),
			"New zero applies exactly the former -50 radial thickness")
	studio.sliders.arm_thickness.value = -50
	check(is_equal_approx(shape(skin,"ArmThicknessMinus"),0.75), "Negative values still slim the arms")
	studio.sliders.arm_thickness.value = 25
	check(is_equal_approx(shape(skin,"ArmThicknessPlus"),0.25), "Positive endpoint still reaches the former maximum")
	body.reset_profile()
	check(body.get_profile().pose == 1, "Reset restores Standing Idle")
	check(is_equal_approx(shape(skin,"IdleThicknessMinus"),0.5) and is_zero_approx(shape(skin,"ArmThicknessMinus")),
			"Idle uses its own thickness frame")
	body.apply_profile({"hips":0.5,"thighs":0.5})
	check(is_equal_approx(shape(skin,"IdleArms"),0.5) and is_equal_approx(shape(skin,"IdleWide"),0.5),
			"Both idle poses still blend with hip and thigh width")
	check(is_equal_approx(shape(skin,"WideThicknessMinus"),0.25), "Wide pose inherits the same thickness")
	for fit in ["Jacket outfit","Mechanic","Laboratory","Field fatigues","Parade officer","Field medic"]:
		body.set_clothes(fit)
		var top: Node3D = body.equipped_meshes.top_over
		var shell: MeshInstance3D = top.find_children("*","MeshInstance3D",true,false)[0]
		body.set_parameter("waist",-0.5)
		check(is_equal_approx(shape(skin,"WaistMinus"),0.5) and is_equal_approx(shape(shell,"WaistMinus"),0.5),fit+" follows low waist")
		body.set_parameter("waist",1.0)
		check(is_equal_approx(shape(skin,"WaistPlus"),1.0) and is_equal_approx(shape(shell,"WaistPlus"),1.0),fit+" follows high waist")

	var files := FILES.new()
	files.body = body
	root.add_child(files)
	var path := "user://wip-contour-%d.json" % OS.get_process_id()
	body.reset_profile()
	body.set_parameter("arm_thickness",-0.21)
	body.set_parameter("pose",0)
	check(files.save_shape(path) == OK, "Save a centered profile")
	body.reset_profile()
	check(files.open_shape(path) == OK and is_equal_approx(body.get_profile().arm_thickness,-0.21) and body.get_profile().pose == 0, "Centered shape round-trips without conversion")
	var old: Dictionary = body.get_profile()
	old.arm_thickness = -0.5
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(old))
	file.close()
	check(files.open_shape(path)==OK and is_zero_approx(body.get_profile().arm_thickness), "Old -50 saves load as today's 0")

	var male := MALE.instantiate()
	root.add_child(male)
	var male_body: PSXFemaleBody = male.stage.body
	check(male_body._arm_shape_value(0.0)==0.0 and male_body._arm_shape_value(-0.5)==-0.5,
			"Male arm setting keeps its previous response")
	DirAccess.remove_absolute(path)
	files.free()
	male.free()
	studio.free()
	if failures == 0:
		print("Arm zero, idle weights, garment waist response, and shape-file compatibility passed.")
	quit(1 if failures else 0)
