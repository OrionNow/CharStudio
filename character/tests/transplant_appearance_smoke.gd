extends SceneTree

const STUDIO := preload("res://character/studio/creator.tscn")
const MALE := preload("res://character/studio/male_creator.tscn")
const SHAPE_FILES := preload("res://character/studio/shape_files.gd")
var failed := false

func check(ok: bool, label: String) -> void:
	if not ok:
		failed = true
		push_error(label)

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var studio = STUDIO.instantiate()
	root.add_child(studio)
	var body: PSXFemaleBody = studio.stage.body
	var expected := {"eye_shape":["Rounded","Tapered","Half-lidded","Moe","Rectangular","Angular","Winged","Bright Oval"],
		"brow_style":["Soft Arch","Straight","Angular Arch","Innocent","Determined","Short"],
		"mouth_shape":["Neutral","Soft Smile","Slightly Open"],"makeup_style":["None","Soft Liner","Rose Shadow"],
		"light_blush":["Off","On"],"freckles":["Off","On"]}
	var material: ShaderMaterial = body.get("_material")
	check(body.get_profile().eye_shape==6 and body.get_profile().brow_style==3 and body.get_profile().face_shape==1, "Winged, Innocent and Lower chin are selected on startup")
	check(material.get_shader_parameter("eye_shape")==6 and material.get_shader_parameter("brow_style")==3, "New default eye and brow art are displayed on startup")
	var previous := {}
	for key: String in expected:
		var buttons: Array = studio.feature_choices.get(key, [])
		check(buttons.size()==expected[key].size(),"Choice count for "+key)
		check(buttons.map(func(b: Button) -> String: return b.text)==expected[key], "No duplicate or legacy labels for "+key)
		for i: int in range(buttons.size()):
			buttons[i].pressed.emit()
			check(int(body.get_profile()[key])==i and int(material.get_shader_parameter(key))==i, "Button selects the corresponding atlas slice: "+key)
			for prior: String in previous:
				check(body.get_profile()[prior]==previous[prior],key+" does not change "+prior)
		previous[key]=buttons.size()-1

	for param: String in ["retro_face","retro_features","retro_feature_masks","retro_extra_eyes","retro_extra_masks","retro_face_accents"]:
		var png := material.get_shader_parameter(param) as Texture2D
		check(png != null and png.get_size()==Vector2(256,256),"Face asset is 256x256: "+param)
	for param: String in ["atlas","regions","bare_atlas","tee_atlas","stocking_atlas"]:
		var tex := material.get_shader_parameter(param) as Texture2D
		check(tex != null and tex.get_size()==Vector2(512,512), "Original 512×512 body/underlayer atlas restored: "+param)
	# Original standalone boots/shoes keep the original 512px atlases.
	# The classic outfit refresh binds the newer glTF materials directly.
	for index in range(2,4):
		var cloth := body.garment_material("feet_over",index).get_shader_parameter("cloth_atlas") as Texture2D
		check(cloth != null and cloth.get_size()==Vector2(512,512),"Original 512×512 boot/shoe atlas restored: %d" % index)
	for i in range(1,6):
		body.apply_profile({"hair_style":i,"hair_color":-1})
		var hair: MeshInstance3D = body.get_node("Geometry/"+["Hair","Hair2","Hair3","Hair4","Hair5"][i-1])
		var mat := hair.material_override as ShaderMaterial
		var texture := mat.get_shader_parameter("retro_hair_atlas") as Texture2D
		check(hair.visible and mat.get_shader_parameter("retro_hair_active"),"Selected hair has its retro material")
		check(texture != null and texture.get_size()==Vector2(256,256) and texture.resource_path.ends_with("retro_hair_%d.png"%i),"Style uses its own 256x256 hair atlas")
		check(body.hair_index()==0,"Auto stays blonde")
		body.set_parameter("hair_color",1)
		var rose := Color(body.HAIR[1])
		check(mat.get_shader_parameter("hair_tint").is_equal_approx(rose) and material.get_shader_parameter("hair_tint").is_equal_approx(rose), "Brow and strand colors match the selected color")
	check(studio.styles.size()==11 and studio.styles[5].text=="Layered Shag", "New cut has a female hairstyle button")
	studio.styles[0].pressed.emit()
	studio.styles[5].pressed.emit()
	check(body.get_profile().hair_style==5 and body.get_node("Geometry/Hair5").visible, "Layered Shag button selects its mesh")
	body.set_parameter("eye_color",4)
	body.set_parameter("skin_color",5)
	check(material.get_shader_parameter("eye_tint").is_equal_approx(Color(body.EYES[4])), "Iris palette remains independent")
	check(material.get_shader_parameter("skin_tint").is_equal_approx(Color(body.SKIN[5])), "Skin palette remains independent")

	var path := "user://retro-face-appearance-smoke-%d.json" % OS.get_process_id()
	var files = SHAPE_FILES.new()
	files.body=body
	root.add_child(files)
	check(files.save_shape(path)==OK, "New combination saves")
	body.reset_profile()
	check(body.get_profile().mouth_shape==0 and body.get_profile().pose==1 and body.get_profile().makeup_style==0 and body.get_profile().light_blush==0 and body.get_profile().freckles==0, "Reset returns to neutral mouth, no cosmetics and Standing Idle")
	check(body.get_profile().eye_shape==6 and body.get_profile().brow_style==3 and body.get_profile().face_shape==1, "Reset restores new eye, brow and chin defaults")
	check(files.open_shape(path)==OK and body.get_profile().eye_shape==7 and body.get_profile().hair_style==5 and body.get_profile().brow_style==5 and body.get_profile().mouth_shape==2 and body.get_profile().makeup_style==2 and body.get_profile().light_blush==1 and body.get_profile().freckles==1, "Independent choices round-trip")
	var legacy := body.get_profile()
	legacy.erase("face_options_version")
	for key: String in ["mouth_shape","makeup_style","light_blush","freckles"]:
		legacy.erase(key)
	legacy.eye_shape = 1
	legacy.brow_style = 2
	var file := FileAccess.open(path,FileAccess.WRITE)
	file.store_string(JSON.stringify(legacy))
	file.close()
	check(files.open_shape(path)==OK and body.get_profile().eye_shape==0 and body.get_profile().brow_style==1 and body.get_profile().mouth_shape==0 and body.get_profile().freckles==0 and body.get_profile().makeup_style==0, "Legacy Rounded/Straight map to new designs, with neutral mouth and no added cosmetics")
	check(body.get_profile().pose==legacy.pose and body.get_profile().skin_color==legacy.skin_color, "Legacy face migration leaves other settings unchanged")
	DirAccess.remove_absolute(path)
	# A saved preset with the former defaults must not be silently upgraded.
	body.apply_profile({"eye_shape":0,"brow_style":0,"face_shape":0})
	check(files.save_shape(path)==OK, "Old explicit selections can still be saved")
	body.reset_profile()
	check(files.open_shape(path)==OK and body.get_profile().eye_shape==0 and body.get_profile().brow_style==0 and body.get_profile().face_shape==0, "Saved selections take precedence over new defaults")
	DirAccess.remove_absolute(path)
	var male = MALE.instantiate()
	root.add_child(male)
	for key: String in ["mouth_shape","makeup_style","light_blush","freckles"]:
		check(not male.feature_choices.has(key), "Male UI omits female option "+key)
	check(male.stage.body.profile_limits("eye_shape")==Vector2(0,7), "Male eye list includes the five new ref choices")
	var male_atlas: Texture2D = male.stage.body.get("_material").get_shader_parameter("atlas")
	check(male_atlas.get_size()==Vector2(512,512), "Male skin atlas stays at its original size")
	check(male.stage.body.get("_material").get_shader_parameter("male_model"), "Male creator uses the original appearance path")
	if not failed:
		print("Retro eye, brow and mouth choices, 256px assets, palettes and shape files passed.")
	files.free()
	male.free()
	studio.free()
	quit(1 if failed else 0)
