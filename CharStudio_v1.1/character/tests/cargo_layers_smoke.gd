extends SceneTree

const EDITOR := preload("res://character/studio/creator.tscn")
const FILES := preload("res://character/studio/shape_files.gd")
var failures := 0

func _initialize() -> void:
	call_deferred("_test")

func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)

func mesh_for(n: Node3D) -> MeshInstance3D:
	return (n as MeshInstance3D) if n is MeshInstance3D else n.find_children("*","MeshInstance3D",true,false)[0]

func weight(n: MeshInstance3D, key: String) -> float:
	var ix := n.find_blend_shape_by_name(key)
	return n.get_blend_shape_value(ix) if ix >= 0 else -1.0

func _test() -> void:
	var editor := EDITOR.instantiate()
	root.add_child(editor)
	var body: PSXFemaleBody = editor.stage.body
	var files := FILES.new()
	files.body = body
	root.add_child(files)
	check(ProjectSettings.get_setting("application/config/name")=="CharStudio v1.1.6","Visible project version")
	check(ProjectSettings.get_setting("application/config/version")=="1.1.6","Stored project version")
	body.set_clothes("Cropped jacket & cargos")
	var jacket: Node3D = body.equipped_meshes.top_over
	var crop: Node3D = body.equipped_meshes.top_under
	var trousers: Node3D = body.equipped_meshes.bottom_over
	check(body.clothing_slots().top_under[6]=="Black crop top","Crop top is listed independently")
	check(jacket.scene_file_path.ends_with("/w115_cargo_top.gltf") and crop.scene_file_path.ends_with("/w115_cargo_crop.gltf"),"Preset equips both assets independently")
	var coat_mesh := mesh_for(jacket)
	var crop_mesh := mesh_for(crop)
	var pants_mesh := mesh_for(trousers)
	for case: Dictionary in [
		{"pose":0,"height_cm":150,"bust":-0.5,"arm_thickness":-0.5,"thighs":-0.25,"hips":-0.5},
		{"pose":1,"height_cm":175,"bust":0.5,"arm_thickness":0.25,"thighs":0.5,"hips":0.5}
	]:
		body.apply_profile(case)
		var sign := "Plus" if case.bust>0 else "Minus"
		for garment in [coat_mesh,crop_mesh]:
			check(weight(garment,"Height"+sign)>0.0 and weight(garment,"Bust"+sign)>0.0,"Both tops morph independently")
		check(weight(pants_mesh,"Thighs"+sign)>0.0 and weight(pants_mesh,"Height"+sign)>0.0,"Trouser fit follows body sliders")
	body.set_parameter("top_over",0)
	check(body.equipped_meshes.top_under==crop and not body.equipped_meshes.has("top_over"),"Removing jacket leaves crop top")
	body.set_parameter("top_over",11)
	body.set_parameter("top_under",0)
	check(body.equipped_meshes.has("top_over") and not body.equipped_meshes.has("top_under"),"Removing crop leaves jacket")

	var path := "user://cargo-layers-%d.json" % OS.get_process_id()
	check(files.save_shape(path)==OK,"Save v1.1.6 shape with both layers independently chosen")
	body.set_clothes("Laboratory")
	check(files.open_shape(path)==OK and body.get_profile().top_over==11 and body.get_profile().top_under==0,"Don't restore the crop top on a new save that excluded it")
	var old := body.get_profile()
	old.erase("cargo_layers_version")
	old["arm_thickness_scale"]=1
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string(JSON.stringify(old))
	f.close()
	check(files.open_shape(path)==OK and body.get_profile().top_under==6,"Migrate older cargo sets to their original layered appearance")
	DirAccess.remove_absolute(path)
	body.set_clothes("Laboratory")
	check(body.get_profile().top_under==0 and body.equipped_meshes.top_over.scene_file_path.ends_with("/lab.gltf"),"Keeps approved lab outfit")
	files.free()
	editor.free()
	if failures==0:
		print("v1.1.6 cargo preset, independent layers, both poses, legacy migration and new saves passed.")
	quit(1 if failures else 0)
