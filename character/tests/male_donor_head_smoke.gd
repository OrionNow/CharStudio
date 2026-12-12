extends SceneTree
const STUDIO := preload("res://character/studio/male_creator.tscn")
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, msg: String) -> void:
	if not ok:
		failures += 1
		push_error(msg)

func first_mesh(n: Node3D) -> MeshInstance3D:
	return (n as MeshInstance3D) if n is MeshInstance3D else n.find_children("*","MeshInstance3D",true,false)[0]

func _run() -> void:
	var studio := STUDIO.instantiate()
	root.add_child(studio)
	var body: PSXFemaleBody = studio.stage.body
	var geometry := body.get_node("Geometry")
	var skin := geometry.get_node("MaleBody") as MeshInstance3D
	var mat := skin.material_override as ShaderMaterial
	check(mat.get_shader_parameter("male_model")==true,"Male atlas pipeline still selected")
	var graft: Texture2D = mat.get_shader_parameter("retro_face")
	check(graft != null and graft.get_width()==256,"Female donor atlas is bound on the new male head")
	var uv: PackedVector2Array = skin.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]
	var face_uv := false
	var collar_uv := false
	for q: Vector2 in uv:
		face_uv = face_uv or (q.x>2.0 and q.x<3.5)
		collar_uv = collar_uv or q.x>=3.5
	check(face_uv,"Runtime mesh contains donor faces")
	check(collar_uv,"Runtime neck stitch survived import")
	check(int(body.get_profile().eye_shape)==2 and int(body.get_profile().face_shape)==0,"Matched mockup is default")
	body.set_parameter("hair_style",0)
	check(not geometry.get_node("Hair").visible and not geometry.get_node("Hair2").visible,"Bald mode")
	var square := skin.find_blend_shape_by_name("LowerChin")
	check(square>=0,"Square jaw option remains mapped")
	body.set_parameter("face_shape",1)
	if square>=0:
		check(is_equal_approx(skin.get_blend_shape_value(square),1.0),"Optional square jaw deforms the new mesh")
	body.set_parameter("face_shape",0)
	for option: int in [0,1,2]:
		body.set_parameter("eye_shape",option)
		check(int(mat.get_shader_parameter("eye_shape"))==option,"All three male eye buttons address their own sprite")
	for i: int in [1,2]:
		body.set_parameter("hair_style",i)
		var hair: MeshInstance3D = geometry.get_node("Hair" if i==1 else "Hair2")
		var cap_id := hair.find_blend_shape_by_name("CapFit")
		var visor_id := hair.find_blend_shape_by_name("VisorFit")
		check(hair.visible and cap_id>=0 and visor_id>=0,"Both existing hairstyles have both headwear fits")
		if cap_id<0 or visor_id<0: continue
		for cm: float in [160.0,175.0,190.0]:
			body.apply_profile({"height_cm":cm,"head_over":2,"head_under":0})
			check(is_equal_approx(hair.get_blend_shape_value(cap_id),1.0) and body.equipped_meshes.has("head_over"),"Cap and taller/shorter settings remain compatible")
			var cap := first_mesh(body.equipped_meshes.head_over)
			var rise := cap.find_blend_shape_by_name("HeightPlus" if cm>=175.0 else "HeightMinus")
			check(rise>=0,"Cap keeps Height morph")
			if rise>=0:
				check((cap.get_blend_shape_value(rise)>0.0)==(cm!=175.0),"Cap follows global height")
			body.apply_profile({"head_over":0,"head_under":1})
			check(is_zero_approx(hair.get_blend_shape_value(cap_id)) and is_equal_approx(hair.get_blend_shape_value(visor_id),1.0) and body.equipped_meshes.has("head_under"),"Visor fit works without the cap")
	body.set_clothes("Service uniform")
	check(body.equipped_meshes.has("top_over") and body.equipped_meshes.has("bottom_over"),"Existing uniforms remain in male creator")
	studio.free()
	if failures==0:
		print("Male donor head, atlas, jaw toggle, eye options, hair and headwear passed.")
	quit(1 if failures else 0)
