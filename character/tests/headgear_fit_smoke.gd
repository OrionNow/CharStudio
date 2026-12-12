extends SceneTree

const STUDIO := preload("res://character/studio/creator.tscn")
var failed := false

func check(ok: bool, label: String) -> void:
	if not ok:
		failed = true
		push_error(label)

func weight(m: MeshInstance3D, key: String) -> float:
	var i := m.find_blend_shape_by_name(key)
	check(i >= 0, "Mesh has " + key)
	return m.get_blend_shape_value(i) if i >= 0 else NAN

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var studio := STUDIO.instantiate()
	root.add_child(studio)
	var body: PSXFemaleBody = studio.stage.body
	for style: int in range(1,6):
		body.set_parameter("hair_style",style)
		var hair: MeshInstance3D = body.get_node("Geometry/"+["Hair","Hair2","Hair3","Hair4","Hair5"][style-1])
		check(hair.visible, "Hair independently selectable")
		check(is_zero_approx(weight(hair,"CapFit")) and is_zero_approx(weight(hair,"VisorFit")), "No tuck without gear")
		body.set_parameter("head_under",1)
		check(is_equal_approx(weight(hair,"VisorFit"),1.0) and is_zero_approx(weight(hair,"CapFit")), "Visor tucks the selected fringe")
		body.set_parameter("head_over",1)
		check(is_equal_approx(weight(hair,"VisorFit"),1.0) and is_equal_approx(weight(hair,"CapFit"),1.0), "Both headgear slots can be used")
		check(body.equipped_meshes.has("head_under") and body.equipped_meshes.has("head_over"), "Both meshes equip together")
		for height: float in [150.0,175.0]:
			body.set_parameter("height_cm",height)
			var channel := "HeightMinus" if height < 168.0 else "HeightPlus"
			var expected := (168.0-height)/18.0 if height < 168.0 else (height-168.0)/22.0
			for slot: String in ["head_under","head_over"]:
				var gear: Node3D = body.equipped_meshes[slot]
				var instance: MeshInstance3D = gear.find_children("*","MeshInstance3D",true,false)[0]
				check(is_equal_approx(weight(instance,channel), expected) and is_equal_approx(weight(hair,channel), expected),"Hair and gear follow stature together")
		body.set_parameter("head_under",0)
		check(is_zero_approx(weight(hair,"VisorFit")) and is_equal_approx(weight(hair,"CapFit"),1.0), "Removing visor does not remove cap tuck")
		body.set_parameter("head_over",0)
		check(is_zero_approx(weight(hair,"CapFit")), "Removing cap restores base hair")
	if not failed:
		print("Both headgear slots, all hairstyles, height tracking and hair restoration passed.")
	studio.free()
	quit(1 if failed else 0)
