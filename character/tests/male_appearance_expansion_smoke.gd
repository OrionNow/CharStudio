extends SceneTree

const MALE := preload("res://character/studio/male_creator.tscn")
const FEMALE := preload("res://character/studio/creator.tscn")
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool,msg: String) -> void:
	if not ok:
		failures+=1
		push_error(msg)

func _run() -> void:
	var studio := MALE.instantiate()
	root.add_child(studio)
	var body: PSXFemaleBody=studio.stage.body
	var geometry := body.get_node("Geometry")
	var skin: MeshInstance3D=geometry.get_node("MaleBody")
	var shader:=skin.material_override as ShaderMaterial
	check(studio.styles.size()==8,"Male menu: bald, original two cuts and five new ones")
	check(studio.feature_choices.eye_shape.size()==8 and studio.feature_choices.brow_style.size()==8,
		"Five independent eye and brow options, originals retained")
	check(studio.feature_choices.facial_hair.size()==3,"Clean-shaven plus two reference beards")
	for key: String in ["wm_male_eyes","wm_male_eye_tints","wm_male_brows","wm_male_beards"]:
		check(shader.get_shader_parameter(key) is Texture2D,key+" is bound to the male shader")
	for i: int in range(3,8):
		var n:=geometry.get_node("Hair"+str(i)) as MeshInstance3D
		body.apply_profile({"hair_style":i,"eye_shape":i,"brow_style":10-i,"eye_color":i-3,"hair_color":i-3})
		check(n.visible and not geometry.get_node("Hair").visible,"Exactly the selected new hair shows")
		check(int(shader.get_shader_parameter("eye_shape"))==i,"New eye tile is addressable")
		check(int(shader.get_shader_parameter("brow_style"))==int(body.get_profile().brow_style),"Brow choice independent of eye")
		for head: int in [0,2,3]:
			body.apply_profile({"head_over":head,"height_cm":160.0 if head==3 else 190.0})
			var field:=n.find_blend_shape_by_name("HelmetFit")
			var cap:=n.find_blend_shape_by_name("CapFit")
			var plus:=n.find_blend_shape_by_name("HeightPlus")
			var minus:=n.find_blend_shape_by_name("HeightMinus")
			check(plus>=0 and minus>=0 and cap>=0,"New hair morph schema intact")
			if plus<0 or minus<0 or cap<0: continue
			check(n.get_blend_shape_value(minus if head==3 else plus)>0.0,"New hairs follow stature")
			check(is_equal_approx(n.get_blend_shape_value(cap),float(head==2 or (head==3 and field<0))),"Cap morph from selection")
			if field>=0:
				check(is_equal_approx(n.get_blend_shape_value(field),float(head==3)),"Separate helmet morph, no double-fit")
		body.apply_profile({"head_over":0,"head_under":1})
		var visor:=n.find_blend_shape_by_name("VisorFit")
		check(visor>=0 and is_equal_approx(n.get_blend_shape_value(visor),1.0),"New cut follows visor bridge")
	body.apply_profile({"hair_style":7,"eye_shape":7,"brow_style":3,"facial_hair":2})
	body.set_clothes("Service uniform")
	check(body.get_profile().facial_hair==2 and body.get_profile().hair_style==7,"Clothing never changes independent face choices")
	check(int(shader.get_shader_parameter("facial_hair"))==2,"Beard selector addresses Navy mask")
	var path:="user://male_reference_options_smoke.json"
	check(studio.files.save_shape(path)==OK,"Save reference appearance choices")
	body.reset_profile()
	check(body.get_profile().facial_hair==0,"Reset returns to clean-shaven")
	check(studio.files.open_shape(path)==OK,"Load complete new appearance configuration")
	check(body.get_profile().facial_hair==2 and body.get_profile().hair_style==7 and
		body.get_profile().eye_shape==7 and body.get_profile().brow_style==3,"Style selections round-trip")
	DirAccess.remove_absolute(path)
	studio.free()
	var other := FEMALE.instantiate()
	root.add_child(other)
	check(other.styles.size()==11 and not other.feature_choices.has("facial_hair"),"Female hairstyle and appearance menus unchanged")
	other.free()
	if failures==0:
		print("Five hair, five eye and five brow options, two beard masks, headgear fits and appearance save migration passed.")
	quit(1 if failures else 0)
