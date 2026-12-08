extends SceneTree

var problems := 0

func check(ok: bool, note: String) -> void:
	if not ok:
		problems += 1
		push_error(note)

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var studio = load("res://character/studio/creator.tscn").instantiate()
	root.add_child(studio)
	var body: PSXFemaleBody = studio.stage.body
	var skin: MeshInstance3D = body.get_node("Geometry/FemaleBody")
	var imported := skin.mesh.surface_get_arrays(0)
	var uv: PackedVector2Array = imported[Mesh.ARRAY_TEX_UV]
	var n := [0, 0, 0]
	for value in uv:
		var part := 0 if value.x < 1.5 else 1 if value.x < 3.5 else 2
		n[part] += 1
	check(n[0] > 600 and n[1] > 200 and n[2] > 30, "Godot imports both skin charts and the collar bridge")
	var vertices: PackedVector3Array = imported[Mesh.ARRAY_VERTEX]
	var highest := -INF
	var lowest := INF
	for point in vertices:
		highest = maxf(highest, point.y)
		lowest = minf(lowest, point.y)
	check(is_equal_approx(highest-lowest, 1.68), "Neutral body remains at 168 cm")
	for slot in ["head_under","head_over"]:
		body.set_parameter(slot, 1)
		check(body.equipped_meshes.has(slot), "Fitted headgear instantiates: "+slot)
		if body.equipped_meshes.has(slot):
			var scene: Node = body.equipped_meshes[slot]
			check(scene.scene_file_path.ends_with("female_visor.gltf") or scene.scene_file_path.ends_with("w115_classic_parade_cap.gltf"),"Female headgear uses the registered donor fit")
		body.set_parameter(slot, 0)
	for outfit in ["Jacket outfit","Mechanic","Laboratory","Field fatigues","Parade officer","Field medic"]:
		body.set_clothes(outfit)
		check(not body.equipped_meshes.is_empty(), "The original body outfit still equips: "+outfit)
	body.set_parameter("height_cm", 175.0)
	var height_index := skin.find_blend_shape_by_name("HeightPlus")
	check(height_index >= 0 and is_equal_approx(skin.get_blend_shape_value(height_index),7.0/22.0), "Original Height target still drives the body")
	for name in ["Hair","Hair2","Hair3","Hair4","Hair5"]:
		var hair: MeshInstance3D = body.get_node("Geometry/"+name)
		var i := hair.find_blend_shape_by_name("HeightPlus")
		check(i >= 0 and is_equal_approx(hair.get_blend_shape_value(i),7.0/22.0), "Height tracks "+name)
	if problems == 0:
		print("Head transplant geometry, crown height, and original outfit bindings passed.")
	studio.free()
	quit(0 if problems == 0 else 1)
