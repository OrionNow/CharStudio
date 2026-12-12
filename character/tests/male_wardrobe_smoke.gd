extends SceneTree

const STUDIO := preload("res://character/studio/male_creator.tscn")
const NAMES := ["Service uniform", "Field fatigues", "Parade officer", "Maroon officer", "Navy greatcoat"]
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func meshes(node: Node3D) -> Array:
	var result := node.find_children("*", "MeshInstance3D", true, false)
	if node is MeshInstance3D:
		result.push_front(node)
	return result

func _run() -> void:
	var studio := STUDIO.instantiate()
	root.add_child(studio)
	var body: PSXFemaleBody = studio.stage.body
	var skin := body.get_node("Geometry/MaleBody") as MeshInstance3D
	var mat := skin.material_override as ShaderMaterial
	check(body.clothing_sets().size()==6,"Five uniforms plus boxer baseline in runtime catalog")
	check(studio.equipment.outfits_for("legacy").size()==6 and not studio.equipment.items_for("top","legacy").is_empty(), "Legacy uniforms available in the studio")
	for i: int in NAMES.size():
		var name_: String = NAMES[i]
		body.apply_profile({"height_cm":175.0,"pose":1,"waist":0.0,"hips":0.0,"thighs":0.0,"shoulder_width":0.0,"hair_style":2})
		body.set_clothes(name_)
		var p := body.get_profile()
		var expected_top := 3 if i==0 else (4 if i==4 else 0)
		check(p.top_under==expected_top and p.bottom_under==1,name_+": selected base layers")
		check(int(mat.get_shader_parameter("top_under"))==expected_top,name_+": base top reaches body shader")
		var preset: Dictionary = studio.equipment.outfits_for("legacy")[name_]
		check(preset.mapped and not preset.items.is_empty(), name_+" available in Inventory")
		for slot: String in ["top_over","bottom_over","feet_over"]:
			check(body.equipped_meshes.has(slot),name_+": independent "+slot)
			if not body.equipped_meshes.has(slot):
				continue
			var g: Node3D = body.equipped_meshes[slot]
			var parts := meshes(g)
			check(not parts.is_empty(),name_+": visible geometry for "+slot)
			var has_height := false
			for m: MeshInstance3D in parts:
				var material := m.get_active_material(0)
				check(material is BaseMaterial3D,name_+": imported garment material for "+slot)
				var plus := m.find_blend_shape_by_name("HeightPlus")
				var minus := m.find_blend_shape_by_name("HeightMinus")
				if plus>=0 and minus>=0:
					has_height = true
					body.apply_profile({"height_cm":190.0,"pose":0,"upper_torso":0.6,"shoulder_width":0.45})
					check(m.get_blend_shape_value(plus)>0.0,name_+": taller T-pose morph "+slot)
					body.apply_profile({"height_cm":160.0,"pose":1,"hips":0.35,"thighs":0.3,"arm_thickness":0.35})
					check(m.get_blend_shape_value(minus)>0.0,name_+": shorter idle morph "+slot)
			check(has_height,name_+": has height morphs for "+slot)
		if i in [1,2]:
			check(body.equipped_meshes.has("head_over"),name_+": separate headwear")
			if body.equipped_meshes.has("head_over"):
				var head := meshes(body.equipped_meshes.head_over)
				if not head.is_empty():
					var m: MeshInstance3D = head[0]
					var index := m.find_blend_shape_by_name("HeightMinus")
					check(index>=0 and m.get_blend_shape_value(index)>0.0,name_+": headwear follows body height")
		var before: Node3D = body.equipped_meshes.get("top_over")
		body.set_parameter("top_under",0 if i in [0,4] else 3)
		check(is_instance_valid(before) and body.equipped_meshes.get("top_over")==before,name_+": shirt toggle doesn't replace coat")
		body.set_parameter("top_over",0)
		check(not body.equipped_meshes.has("top_over") and body.equipped_meshes.has("bottom_over"),name_+": separates coat and trousers")
		check(body.get_profile().bottom_under==1,name_+": removing coat keeps boxers")
		body.set_parameter("bottom_under",0)
		check(body.get_profile().bottom_under==0 and body.equipped_meshes.has("bottom_over"),name_+": boxer toggle doesn't affect outer layers")
		body.set_parameter("head_over",0)
		check(not body.equipped_meshes.has("head_over"),name_+": removable headwear")
	body.apply_profile({"top_under":1})
	check(body.get_profile().top_under==0,"Legacy bare-chest value migrates to None")
	body.set_clothes("Service uniform")
	var p := body.get_profile()
	body.set_clothes("Boxer briefs")
	body.apply_profile(p)
	check(body.get_profile().top_over==1 and body.get_profile().top_under==3,"Preset round-trips in shape profile")
	studio.free()
	if failures==0:
		print("Five male uniforms: runtime presets, independent layers, both poses, height extremes, and profile migration passed.")
	quit(1 if failures else 0)
