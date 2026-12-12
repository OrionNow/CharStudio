extends SceneTree

const SCENE := preload("res://character/studio/creator.tscn")
var failures: int = 0

func _initialize() -> void:
	call_deferred("_test")

func check(value: bool, msg: String) -> void:
	if not value:
		failures+=1
		push_error(msg)

func first_mesh(node: Node3D) -> MeshInstance3D:
	if node is MeshInstance3D:return node as MeshInstance3D
	return node.find_children("*","MeshInstance3D",true,false)[0] as MeshInstance3D

func weight(node: MeshInstance3D,key: String) -> float:
	var ix:=node.find_blend_shape_by_name(key)
	check(ix>=0,node.name+" has "+key)
	return node.get_blend_shape_value(ix) if ix>=0 else -1.0

func _test() -> void:
	var editor:=SCENE.instantiate()
	root.add_child(editor)
	var body: PSXFemaleBody=editor.stage.body
	body.set_clothes("Laboratory")
	check(body.equipped_meshes.has("top_over"),"Lab coat attaches in the single outer slot")
	var coat_owner: Node3D=body.equipped_meshes.top_over
	check(coat_owner.scene_file_path.ends_with("/lab.gltf"),"Original 1.1.5 lab geometry is active")
	var coat:=first_mesh(coat_owner)
	var gown_owner: Node3D=body.equipped_meshes.bottom_over
	var gown:=first_mesh(gown_owner)
	var skin_shader := (body.get_node("Geometry/FemaleBody") as MeshInstance3D).material_override as ShaderMaterial
	check(is_equal_approx(weight(gown,"LabUnderCoat"),1.0),"Only the dress tucks under the original-size coat")
	check(skin_shader.get_shader_parameter("lab_dress_active")==true,"Covered hip triangles are masked with dress")
	var glasses:=first_mesh(body.equipped_meshes.head_under)
	for combo: Dictionary in [
		{"height_cm":150,"pose":0,"bust":-0.5,"waist":-0.35,"hips":-0.4,"thighs":-0.4,"leg_ratio":-0.15},
		{"height_cm":175,"pose":1,"bust":0.5,"waist":0.35,"hips":0.6,"thighs":0.55,"leg_ratio":0.15}]:
		body.apply_profile(combo)
		var suffix: String="Plus" if combo.bust>0.0 else "Minus"
		for key: String in ["Bust","Waist","Hips","Thighs","LegRatio","Height"]:
			check(weight(coat,key+suffix)>0.0,"Single coat responds to "+key+suffix)
		check(weight(glasses,"Height"+suffix)>0.0,"Glasses follow stature")
		check(body.equipped_meshes.top_over==coat_owner,"Both regions remain one coat instance")
	body.set_parameter("bottom_over",0)
	check(body.equipped_meshes.top_over==coat_owner,"Removing dress does not detach the coat")
	body.set_clothes("Laboratory")
	check(skin_shader.get_shader_parameter("lab_dress_active")==true,"Dress is fitted again after restoring Laboratory")
	body.set_parameter("top_over",0)
	check(not body.equipped_meshes.has("top_over") and body.equipped_meshes.has("bottom_over") and body.equipped_meshes.has("head_under"),"Removing coat leaves independent dress and frames")
	check(is_zero_approx(weight(first_mesh(body.equipped_meshes.bottom_over),"LabUnderCoat")),"Coat-off dress restores standalone fit")
	body.set_parameter("bottom_over",0)
	check(skin_shader.get_shader_parameter("lab_dress_active")==false,"Removing the dress unmasks the body")
	body.set_clothes("Field medic")
	var tunic: Node3D=body.equipped_meshes.top_over
	check(tunic.scene_file_path.ends_with("/coat.gltf"),"Original 1.1.5 medic geometry is active")
	var body_mesh := body.get_node("Geometry/FemaleBody") as MeshInstance3D
	var material := body_mesh.material_override as ShaderMaterial
	check(int(body.get_profile().top_under)==3 and int(material.get_shader_parameter("top_under"))==3,"Medic presets the actual Compression top")
	body.set_parameter("top_under",0)
	check(int(material.get_shader_parameter("top_under"))==0,"Removing compression top removes the body sleeves")
	check(body.equipped_meshes.top_over==tunic,"Removing the underlayer leaves tunic and armband equipped")
	body.set_clothes("Mechanic")
	var coveralls:=first_mesh(body.equipped_meshes.top_over)
	check(body.get_profile().bottom_over==1 and not body.equipped_meshes.has("bottom_over"),"Slimmed coveralls are still one piece")
	check(weight(coveralls,"ThighsPlus")>0.0 and weight(coveralls,"CalvesPlus")>=0.0,"Coveralls preserve lower fit targets")
	editor.free()
	if failures==0: print("Unified morphing coat, separate glasses/dress, Medic sleeve toggle and Mechanic presets passed.")
	quit(1 if failures else 0)
