extends PSXFemaleBody

const MALE_SETS := {"Boxer briefs":{}, "Service uniform":{"top_over":1,"bottom_over":2,"feet_over":1},
	"Field fatigues":{"top_under":3,"hands_under":1,"top_over":2,"bottom_over":3,"feet_over":2},
	"Parade officer":{"head_over":2,"top_over":3,"bottom_over":4,"feet_over":3}}
const MALE_GARMENTS := {
	"head_under":[null,preload("res://character/assets/visor.gltf")],"head_over":[null,null,preload("res://character/assets/cap.gltf")],
	"top_over":[null,preload("res://character/assets/cadet_field.gltf"),preload("res://character/assets/cadet_fatigues.gltf"),preload("res://character/assets/cadet_officer.gltf")],
	"bottom_over":[null,null,preload("res://character/assets/cadet_cargo.gltf"),preload("res://character/assets/cadet_fatigues_pants.gltf"),preload("res://character/assets/cadet_parade_pants.gltf")],
	"feet_over":[null,preload("res://character/assets/cadet_boots.gltf"),preload("res://character/assets/cadet_combat.gltf"),preload("res://character/assets/cadet_combat.gltf")]}

func cap_equipped() -> bool:
	return _profile.head_over==2

func resolve_outfit_pairs(_next: Dictionary,_values: Dictionary) -> void:
	pass

func garments() -> Dictionary:
	return MALE_GARMENTS

func clothing_sets() -> Dictionary:
	return MALE_SETS

func clothing_slots() -> Dictionary:
	return {"head_under":["None","Pilot visor"],"head_over":["None","","Peaked officer cap"],"top_over":["None","Service jacket","Field jacket","Parade tunic"],"bottom_over":["None","","Uniform trousers","Field trousers","Parade trousers"],"feet_over":["None","Service boots","Field boots","Parade boots"],"hands_under":["None","Fingerless gloves"],"top_under":["","Bare chest","","Compression top"]}

func profile_defaults() -> Dictionary:
	var defaults:=STANDARD.duplicate()
	defaults.merge({"pose":1,"face_shape":0,"eye_shape":2,"brow_style":0,"hair_color":2,"eye_color":4,"height_cm":175.0,"rest_drop":0.0,"motion_strength":0.0},true)
	return defaults

func uses_retro_face() -> bool:
	return false

func profile_limits(key: String) -> Vector2:
	if key in ["mouth_shape","makeup_style","light_blush","freckles"]:
		return Vector2.ZERO
	if key in ["eye_shape","brow_style","hair_style"]:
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

func get_profile() -> Dictionary:
	var p:=super()
	p["body_model"]="male"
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
				p[slot]=3 if int(p[slot])==3 else 1
			elif not MALE_GARMENTS.has(slot):
				p[slot]=STANDARD[slot]
			elif int(p[slot])<0 or int(p[slot])>=MALE_GARMENTS[slot].size() or MALE_GARMENTS[slot][int(p[slot])]==null:
				p[slot]=0
	if p.has("hair_style"): p.hair_style=clampi(int(p.hair_style),0,2)
	super(p)

const MALE_FABRICS := {
	"top_over":[null,preload("res://character/assets/cadet_field_cloth.png"),preload("res://character/assets/field_cloth.png"),preload("res://character/assets/officer_cloth.png")],
	"bottom_over":[null,null,preload("res://character/assets/cadet_cargo_cloth.png"),preload("res://character/assets/cargo_cloth.png"),preload("res://character/assets/parade_pants_cloth.png")],
	"feet_over":[null,null,preload("res://character/assets/combat_cloth.png"),preload("res://character/assets/parade_boots_cloth.png")]
}

func garment_material(slot: String,index: int) -> ShaderMaterial:
	var mat:=ShaderMaterial.new()
	if slot in ["head_over","head_under"]:
		mat.shader=preload("res://character/assets/visor.gdshader") if slot=="head_under" else preload("res://character/assets/cap.gdshader")
		return mat
	mat.shader=preload("res://character/assets/garment.gdshader")
	if slot=="feet_over" and index==1:
		mat.set_shader_parameter("boot",true)
	else:
		mat.set_shader_parameter("style",2)
		mat.set_shader_parameter("cloth_atlas",MALE_FABRICS[slot][index])
		mat.set_shader_parameter("trouser_braid",slot=="bottom_over" and index==4)
	return mat
