extends SceneTree
const MALE := preload("res://character/studio/male_creator.tscn")
var failures := 0
func _initialize() -> void:
	call_deferred("_run")
func check(ok: bool,message: String) -> void:
	if not ok:
		failures+=1
		push_error(message)
func find_mesh(what: Node3D) -> MeshInstance3D:
	if what is MeshInstance3D:
		return what as MeshInstance3D
	var parts:=what.find_children("*","MeshInstance3D",true,false)
	return parts[0] as MeshInstance3D if not parts.is_empty() else null
func _run() -> void:
	var s:=MALE.instantiate()
	root.add_child(s)
	var body: PSXFemaleBody=s.stage.body
	var geo:=body.get_node("Geometry")
	var skin:=geo.get_node("MaleBody") as MeshInstance3D
	var mat:=skin.material_override as ShaderMaterial
	var unique_textures := {}
	for i: int in range(1,8):
		body.apply_profile({"hair_style":i,"hair_color":i%8,"eye_shape":i})
		var hair:=geo.get_node("Hair" if i==1 else "Hair"+str(i)) as MeshInstance3D
		var paint:=hair.material_override as ShaderMaterial
		var atlas:=paint.get_shader_parameter("male_painted_hair_atlas") as Texture2D
		check(hair.visible and paint!=mat and paint.get_shader_parameter("male_painted_hair_active") and atlas!=null,
			"Selected haircut carries its own paint material")
		if atlas!=null:
			check(atlas.get_size()==Vector2(256,256),"Paint atlas has native 256px resolution")
			unique_textures[atlas.resource_path]=true
		check(paint.get_shader_parameter("hair_tint")==Color(PSXFemaleBody.HAIR[i%8]),"The new paint remains tintable")
		check(int(mat.get_shader_parameter("eye_shape"))==i,"All eye styles still addressable")
	check(unique_textures.size()==7,"Seven separate painted maps")
	body.set_clothes("Navy greatcoat")
	check(body.get_profile().top_under==4 and body.equipped_meshes.has("top_under") and body.equipped_meshes.has("top_over"),
		"Navy preset equips independently attached tunic and greatcoat")
	if body.equipped_meshes.has_all(["top_under","top_over"]):
		var tunic: Node3D=body.equipped_meshes.top_under
		var coat: Node3D=body.equipped_meshes.top_over
		var a:=find_mesh(tunic)
		var b:=find_mesh(coat)
		check(a!=null and b!=null and a.get_active_material(0) is BaseMaterial3D and b.get_active_material(0) is BaseMaterial3D,
			"Tunic and coat use their own material")
		for cm: float in [160.,175.,190.]:
			for pose: int in [0,1]:
				for v: float in [-1.,0.,1.]:
					body.apply_profile({"height_cm":cm,"pose":pose,"waist":v,"arm_thickness":v})
					var i:=skin.find_blend_shape_by_name("WaistPlus" if v>=0. else "WaistMinus")
					var j:=a.find_blend_shape_by_name("WaistPlus" if v>=0. else "WaistMinus")
					var k:=b.find_blend_shape_by_name("WaistPlus" if v>=0. else "WaistMinus")
					check(i>=0 and j>=0 and k>=0 and is_equal_approx(skin.get_blend_shape_value(i),a.get_blend_shape_value(j))
						and is_equal_approx(a.get_blend_shape_value(j),b.get_blend_shape_value(k)),
						"Skin, tunic, and coat follow the same waist slider setting")
		body.set_parameter("top_over",0)
		check(body.equipped_meshes.get("top_under")==tunic,"Removing coat leaves tunic intact")
		body.set_parameter("top_over",5)
		body.set_parameter("top_under",0)
		check(not body.equipped_meshes.has("top_under") and body.equipped_meshes.has("top_over"),
			"Removing tunic doesn't remove coat")
		body.set_clothes("Navy greatcoat")
		var path:="user://navy_layers_review_shape.json"
		# Direct body presets retain both legacy channels without the inventory bridge.
		var direct := preload("res://character/studio/shape_files.gd").new()
		direct.body = body
		check(direct.save_shape(path)==OK,"Layered outfit saves")
		body.set_clothes("Service uniform")
		check(direct.open_shape(path)==OK and body.get_profile().top_under==4 and body.get_profile().top_over==5,
			"New top-under stays independent and survives reload")
		direct.free()
		# In the studio the overcoat is now a separate fitted equipment scene.
		var uniforms: Dictionary = s.equipment.outfits_for("legacy")
		s.equipment.equip_outfit(uniforms["Navy greatcoat"].items)
		check(s.files.save_shape(path) == OK, "Inventory outfit saves")
		s.equipment.equip_outfit(uniforms["Service uniform"].items)
		check(s.files.open_shape(path) == OK and s.equipment.owner_of("coat") == "legacy/male/top_over/5"
			and s.equipment.owner_of("underwear_top") == "legacy/male/top_under/4"
			and s.equipment_meshes.has("legacy/male/top_over/5"), "Inventory restores both layers")
		DirAccess.remove_absolute(path)
	s.free()
	if failures==0: print("Seven tintable painted cuts, eight eye options, and separate Navy layers passed.")
	quit(1 if failures else 0)
