extends PSXFemaleBody

var _facial_hair := 0
const MALE_HAIR_PAINT := [
	preload("res://character/assets/wm_male_hair_01.png"),
	preload("res://character/assets/wm_male_hair_02.png"),
	preload("res://character/assets/wm_male_hair_03.png"),
	preload("res://character/assets/wm_male_hair_04.png"),
	preload("res://character/assets/wm_male_hair_05.png"),
	preload("res://character/assets/wm_male_hair_06.png"),
	preload("res://character/assets/wm_male_hair_07.png")]

const MALE_SETS := {"Boxer briefs":{"top_under":0,"bottom_under":1},"Service uniform":{"top_over":1,"bottom_over":2,"feet_over":1,"top_under":3,"bottom_under":1,"hands_under":0},"Field fatigues":{"top_over":2,"bottom_over":3,"feet_over":2,"top_under":0,"bottom_under":1,"hands_under":1,"head_over":3},"Parade officer":{"top_over":3,"bottom_over":4,"feet_over":3,"top_under":0,"bottom_under":1,"hands_under":0,"head_over":2},"Maroon officer":{"top_over":4,"bottom_over":5,"feet_over":4,"top_under":0,"bottom_under":1,"hands_under":0},"Navy greatcoat":{"top_over":5,"bottom_over":6,"feet_over":5,"top_under":4,"bottom_under":1,"hands_under":1}}

const MALE_GARMENTS := {
	"top_under":[null,null,null,null,preload("res://character/assets/wm_blue_under_tunic.gltf")],
	"head_under":[null,preload("res://character/assets/visor.gltf")],
	"head_over":[null,null,preload("res://character/assets/wm_parade_cap.gltf"),preload("res://character/assets/wm_field_helmet.gltf")],
	"top_over":[null,preload("res://character/assets/wm_service_tunic.gltf"),preload("res://character/assets/wm_field_top.gltf"),preload("res://character/assets/wm_parade_tunic.gltf"),preload("res://character/assets/wm_red_tunic.gltf"),preload("res://character/assets/wm_blue_coat.gltf")],
	"bottom_over":[null,null,preload("res://character/assets/wm_service_trousers.gltf"),preload("res://character/assets/wm_field_pants.gltf"),preload("res://character/assets/wm_parade_trousers.gltf"),preload("res://character/assets/wm_red_trousers.gltf"),preload("res://character/assets/wm_blue_pants.gltf")],
	"feet_over":[null,preload("res://character/assets/wm_service_boots.gltf"),preload("res://character/assets/wm_field_boots.gltf"),preload("res://character/assets/wm_parade_boots.gltf"),preload("res://character/assets/wm_red_boots.gltf"),preload("res://character/assets/wm_blue_boots.gltf")],
}

func cap_equipped() -> bool:
	return _profile.head_over in [2,3]

func _update_clothing() -> void:
	super()
	var field := int(_profile.head_over)==3
	_write_weight("HelmetFit",float(field))
	# New cuts with a dedicated field helmet fit must not stack CapFit.
	for hair in _hair_nodes:
		if hair.find_blend_shape_by_name("HelmetFit")>=0:
			var cap := hair.find_blend_shape_by_name("CapFit")
			if cap>=0:
				hair.set_blend_shape_value(cap,float(int(_profile.head_over)==2))

func resolve_outfit_pairs(_next: Dictionary,_values: Dictionary) -> void:
	pass

func garments() -> Dictionary:
	return MALE_GARMENTS

func clothing_sets() -> Dictionary:
	return MALE_SETS

func clothing_slots() -> Dictionary:
	return {"head_under":["None","Pilot visor"],"head_over":["None","","Peaked officer cap","Field helmet"],"top_under":["None","","","Compression top","Blue button-up tunic"],"top_over":["None","Sand service tunic","Olive field jacket & vest","Ivory parade tunic","Maroon officer tunic","Navy greatcoat"],"bottom_under":["None","Boxer briefs"],"bottom_over":["None","","Service trousers","Field trousers & pads","Parade trousers","Maroon officer trousers","Cold-weather trousers"],"feet_over":["None","Service riding boots","Field combat boots","Parade boots","Officer riding boots","Cold-weather boots"],"hands_under":["None","Fingerless gloves"]}

func profile_defaults() -> Dictionary:
	var defaults:=STANDARD.duplicate()
	defaults.merge({"pose":1,"top_under":0,"face_shape":0,"eye_shape":2,"brow_style":0,"hair_color":2,"eye_color":0,"height_cm":175.0,"rest_drop":0.0,"motion_strength":0.0},true)
	return defaults

func uses_retro_face() -> bool:
	return false

func profile_limits(key: String) -> Vector2:
	if key in ["mouth_shape","makeup_style","light_blush","freckles"]:
		return Vector2.ZERO
	if key in ["eye_shape","brow_style","hair_style"]:
		return Vector2(0,7)
	if key == "facial_hair":
		return Vector2(0,2)
	if key == "face_shape":
		return Vector2(0,1)
	return super(key)

func _arm_shape_value(value: float) -> float:
	return value

func neutral_height_scale() -> float:
	return 1.75/1.656900715

func neutral_height() -> float:
	return 175.0

func default_rules():
	var result:=Rules.new()
	result.height_bounds=[160,190]
	result.bounds.height_cm=[160,190]
	return result

func _ready() -> void:
	scale=Vector3.ONE*neutral_height_scale()
	rules=default_rules()
	_profile=profile_defaults()
	motion_enabled=false
	super()
	_material.set_shader_parameter("male_model",true)
	_material.set_shader_parameter("atlas",preload("res://character/assets/male_512.png"))
	_material.set_shader_parameter("regions",preload("res://character/assets/male_regions.png"))
	_material.set_shader_parameter("retro_face",preload("res://character/assets/retro_face_256.png"))
	_material.set_shader_parameter("retro_features",preload("res://character/assets/retro_features_256.png"))
	_material.set_shader_parameter("retro_feature_masks",preload("res://character/assets/retro_feature_masks_256.png"))
	_material.set_shader_parameter("retro_extra_masks",preload("res://character/assets/retro_extra_masks_256.png"))

	_material.set_shader_parameter("wm_male_eyes",preload("res://character/assets/wm_male_eyes_256.png"))
	_material.set_shader_parameter("wm_male_eye_tints",preload("res://character/assets/wm_male_eye_tints_256.png"))
	_material.set_shader_parameter("wm_male_brows",preload("res://character/assets/wm_male_brows.png"))
	_material.set_shader_parameter("wm_male_beards",preload("res://character/assets/wm_male_beards.png"))

	for hair: MeshInstance3D in _hair_nodes:
		var i := HAIR_MESH_NAMES.find(hair.name)
		if i < 0 or i >= MALE_HAIR_PAINT.size(): continue
		var paint := ShaderMaterial.new()
		paint.shader = MATERIAL
		paint.set_shader_parameter("male_painted_hair_active",true)
		paint.set_shader_parameter("male_painted_hair_atlas",MALE_HAIR_PAINT[i])
		hair.material_override=paint
	_apply_appearance()

func _apply_appearance() -> void:
	super()
	for hair: MeshInstance3D in _hair_nodes:
		var mat := hair.material_override as ShaderMaterial
		if mat != null and mat != _material:
			mat.set_shader_parameter("hair_tint",Color(HAIR[hair_index()]))

func get_profile() -> Dictionary:
	var p:=super()
	p["body_model"]="male"
	p["facial_hair"]=_facial_hair
	return p

func apply_profile(values: Dictionary) -> void:
	var p:=values.duplicate(true)
	if p.get("head_over",0)==1:
		p.head_under=1
		p.head_over=0
	if p.has("slider_settings"):
		var b:Array=p.slider_settings.bounds.height_cm
		p.slider_settings.bounds.height_cm=[160,190] if b==[150,175] else [clampi(int(b[0]),160,190),clampi(int(b[1]),160,190)]
	p.merge({"bust":0.0,"rest_drop":0.0,"motion_strength":0.0,"motion_enabled":false},true)
	for slot: String in CLOTHING:
		if p.has(slot):
			if slot=="hands_under":
				p[slot]=clampi(int(p[slot]),0,1)
			elif slot=="top_under":
				p[slot]=int(p[slot]) if int(p[slot]) in [3,4] else 0
			elif slot=="bottom_under":
				p[slot]=clampi(int(p[slot]),0,1)
			elif not MALE_GARMENTS.has(slot):
				p[slot]=STANDARD[slot]
			elif int(p[slot])<0 or int(p[slot])>=MALE_GARMENTS[slot].size() or MALE_GARMENTS[slot][int(p[slot])]==null:
				p[slot]=0
	if p.has("hair_style"): p.hair_style=clampi(int(p.hair_style),0,7)
	var beard_changed := false
	if p.has("facial_hair") and typeof(p.facial_hair) in [TYPE_INT,TYPE_FLOAT]:
		var n := float(p.facial_hair)
		if is_finite(n):
			var style := roundi(clampf(n,0.0,2.0))
			beard_changed = style != _facial_hair
			_facial_hair = style
			if is_node_ready():
				_material.set_shader_parameter("facial_hair",_facial_hair)
	super(p)
	if beard_changed:
		profile_changed.emit(get_profile())

func reset_profile() -> void:
	_facial_hair=0
	_material.set_shader_parameter("facial_hair",0)
	super()
	profile_changed.emit(get_profile())

func garment_material(slot: String,_index: int) -> ShaderMaterial:
	# These wardrobe pieces carry their own painted atlas and native UVs.
	if slot!="head_under":
		return null
	var mat:=ShaderMaterial.new()
	mat.shader=preload("res://character/assets/visor.gdshader")
	return mat
