extends SceneTree

const EDITOR := preload("res://character/studio/creator.tscn")
var failed := 0

func _initialize() -> void:
	call_deferred("_run")

func ok(state: bool, label: String) -> void:
	if not state:
		failed+=1
		push_error(label)

func _run() -> void:
	var editor := EDITOR.instantiate()
	root.add_child(editor)
	var body: PSXFemaleBody = editor.stage.body
	var order: Array[String] = ["Casual hoodie","Sleeveless tactical","Maid uniform","Armored patrol","Cropped jacket & cargos"]
	var bounds: Array[Dictionary] = [
		{"height_cm":150,"pose":0,"bust":-0.50,"hips":-0.35,"thighs":-0.35,"arm_thickness":-0.5},
		{"height_cm":175,"pose":1,"bust":0.50,"hips":0.60,"thighs":0.60,"arm_thickness":0.45}
	]
	for i: int in range(order.size()):
		body.set_parameter("hair_style",float(i+5))
		var hair: MeshInstance3D = body.get_node("Geometry/Hair"+str(i+5))
		body.set_clothes(order[i])
		ok(hair.visible and int(body.get_profile().hair_style)==i+5,order[i]+" keeps the selected hair")
		for morph: String in ["HeightPlus","HeightMinus","CapFit","VisorFit","ArmorFit"]:
			ok(hair.find_blend_shape_by_name(morph)>=0,hair.name+" supports "+morph)
		for profile: Dictionary in bounds:
			body.apply_profile(profile)
			ok(body.get_profile().height_cm==profile.height_cm,"Height still responsive")
			ok(body.get_profile().bust==profile.bust,"Bust extremes stay available")
			ok(body.get_profile().pose==profile.pose,"Both poses still available")
			for slot: String in body.clothing_sets()[order[i]]:
				var item:=int(body.get_profile()[slot])
				var desired_path := body._wardrobe_path(slot,item)
				if desired_path.is_empty():continue
				ok(body.equipped_meshes.has(slot),order[i]+" binds "+slot+" through profile changes")
				if not body.equipped_meshes.has(slot):continue
				var piece: Node3D=body.equipped_meshes[slot]
				for mesh: MeshInstance3D in piece.find_children("*","MeshInstance3D",true,false):
					ok(mesh.mesh.get_surface_count()>0,"Imported fabric or plate surfaces")
		if i==3:
			ok(is_equal_approx(hair.get_blend_shape_value(hair.find_blend_shape_by_name("ArmorFit")),1.0),"Patrol Bob uses its revised armor fit")
		body.set_parameter("head_over",1)
		ok(is_equal_approx(hair.get_blend_shape_value(hair.find_blend_shape_by_name("CapFit")),1.0),"Cap morph still binds")
		body.apply_profile({"head_over":0,"head_under":1})
		ok(is_equal_approx(hair.get_blend_shape_value(hair.find_blend_shape_by_name("VisorFit")),1.0),"Visor morph still binds")
	body.set_clothes("Charcoal armor")
	ok(body.equipped_meshes.has("top_over") and int(body.get_profile().top_over)==12,"Charcoal Armor benchmark unchanged")
	editor.free()
	if not failed: print("Refined outfits and hair: five presets, both poses, height/bust range, cap/visor and armor fit passed.")
	quit(1 if failed else 0)
