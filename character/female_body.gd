class_name PSXFemaleBody
extends Node3D
## A shared body, fitted clothing shapes, and local chest spring response.

signal profile_changed(profile: Dictionary)

const Rules = preload("res://character/slider_rules.gd")
var rules := Rules.new()

const CLOTHING := {"head_under": ["None","Pilot visor","Lab glasses"], "head_over": ["None","Peaked officer cap","Maid headband","Patrol helmet"], "top_under": ["None", "Sports bra", "Fitted tee","Compression top","Blue-striped bra","Charcoal undersuit top","Black crop top"], "top_over": ["None", "Open cropped jacket","Mechanic jumpsuit","Medic coat","Field jacket","Officer tunic","Open lab coat","Casual hoodie","Maid dress","Sleeveless tactical suit","Armored patrol top","Cropped utility jacket","Charcoal upper armor"], "bottom_under": ["None", "Boyshorts","Compression shorts","Blue-striped panties","Charcoal undersuit leggings"], "bottom_over": ["None","Mechanic jumpsuit","Field cargo trousers","Belted sheath dress","Casual shorts","Tactical trousers","Armored patrol trousers","Wide cargo trousers","Charcoal leg armor & pouches","Field medic shorts"], "feet_under": ["None", "Thigh-highs","Sheer tights","White ankle socks","Maid stockings"], "feet_over": ["None", "Ankle boots","Field boots","Court shoes","Canvas sneakers","Maid strap shoes","Tactical boots","Armored patrol boots","Cargo lace-up boots","Charcoal armor boots","Mechanic work boots","White parade boots","Field combat boots","Medic ankle boots"], "hands_under": ["None","Fingerless gloves"], "hands_over": ["None"]}
const WARDROBE_MESHES := {
	"head_under":{2:"w115_classic_lab_glasses"},
	"head_over":{1:"w115_classic_parade_cap",2:"w115_maid_headband",3:"w115_armor_helmet"},
	"top_under":{4:"w115_casual_bra",5:"w115_charcoal_under_top",6:"w115_cargo_crop"},
	"top_over":{2:"w115_classic_mechanic_coveralls",4:"w115_classic_fatigues_top",5:"w115_classic_parade_tunic",7:"w115_casual_hoodie",8:"w115_maid_dress",9:"w115_tactical_top",10:"w115_armor_top",11:"w115_cargo_top",12:"w115_charcoal_plate_top"},
	"bottom_under":{3:"w115_casual_panties",4:"w115_charcoal_under_legs"},
	"bottom_over":{2:"w115_classic_fatigues_pants",3:"w115_classic_lab_dress",4:"w115_casual_shorts",5:"w115_tactical_pants",6:"w115_armor_pants",7:"w115_cargo_pants",8:"w115_charcoal_plate_legs",9:"w115_classic_medic_shorts"},
	"feet_under":{3:"w115_casual_socks",4:"w115_maid_stockings"},
	"feet_over":{4:"w115_casual_sneakers",5:"w115_maid_shoes",6:"w115_tactical_boots",7:"w115_armor_boots",8:"w115_cargo_boots",9:"w115_charcoal_boots",10:"w115_classic_mechanic_boots",11:"w115_classic_parade_boots",12:"w115_classic_fatigues_boots",13:"w115_classic_medic_boots"}
}
const STANDARD := {"head_under":0, "head_over":0, "top_under":1, "top_over":0, "bottom_under":1, "bottom_over":0, "feet_under":0, "feet_over":0, "hands_under":0, "hands_over":0, "calves":0.0, "face_shape":1, "eye_shape":6, "brow_style":3, "mouth_shape":0, "makeup_style":0, "light_blush":0, "freckles":0, "shoulder_width":0.0, "upper_torso":0.0, "bust": 0.0, "arm_thickness": 0.0, "waist": 0.0, "hips": 0.0, "thighs": 0.0,
		"butt": 0.0, "leg_ratio": 0.0, "height_cm": 168.0, "rest_drop": 1.0,
		"motion_strength": 3.0, "hair_style": 1, "hair_color": -1, "skin_color": 0, "eye_color": 0, "pose": 1}
const CHANNELS := {"calves":"Calves", "shoulder_width":"ShoulderWidth", "upper_torso":"UpperTorso", "bust": "Bust", "waist": "Waist", "hips": "Hips",
		"thighs": "Thighs", "butt": "Butt", "leg_ratio": "LegRatio", "height_cm": "Height"}
const HAIR := ["b0a179","cf89a1","46312b","282733","a4533f","b6a0ce","718cb2","dedbd6"]
const SKIN := ["ebcfb9","f5ded5","dcb19f","c89577","b77b58","985c42","794534","512f27"]
const EYES := ["576367","527a9a","587f66","857649","765143","474052","807093","a8824d"]
const TRAVEL_M := 0.07
const SPRING_MASS := 2.0
const MATERIAL := preload("res://character/assets/appearance.gdshader")
const HAIR_MESH_NAMES := [&"Hair",&"Hair2",&"Hair3",&"Hair4",&"Hair5",&"Hair6",&"Hair7",&"Hair8",&"Hair9",&"Hair10"]
const RETRO_HAIR := [
	preload("res://character/assets/retro_hair_1.png"),
	preload("res://character/assets/retro_hair_2.png"),
	preload("res://character/assets/retro_hair_3.png"),
	preload("res://character/assets/retro_hair_4.png"),
	preload("res://character/assets/retro_hair_5.png"),
	preload("res://character/assets/retro_hair_6.png"),
	preload("res://character/assets/retro_hair_7.png"),
	preload("res://character/assets/retro_hair_8.png"),
	preload("res://character/assets/retro_hair_9.png"),
	preload("res://character/assets/retro_hair_10.png")]

## Assign a chest BoneAttachment3D when using an animated torso.
@export var motion_anchor: Node3D
@export var motion_enabled := true:
	set(value):
		motion_enabled = value
		if is_node_ready():
			reset_motion()

const SETS := {
	"Athletic base":{},
	"Jacket outfit":{"top_under":2,"top_over":1,"feet_under":1,"feet_over":1},
	"Mechanic":{"top_under":0,"bottom_under":0,"top_over":2,"bottom_over":1,"feet_over":10,"hands_under":0},
	"Laboratory":{"head_under":2,"top_under":0,"bottom_under":0,"top_over":6,"bottom_over":3,"feet_under":2,"feet_over":3,"hands_under":1},
	"Field fatigues":{"top_under":0,"bottom_under":0,"top_over":4,"bottom_over":2,"feet_over":12,"hands_under":1},
	"Parade officer":{"top_under":0,"bottom_under":2,"head_over":1,"top_over":5,"feet_over":11,"feet_under":1},
	"Field medic":{"top_under":3,"top_over":3,"bottom_under":0,"bottom_over":9,"feet_under":1,"feet_over":13,"hands_under":1},
	"Casual hoodie":{"top_under":4,"top_over":7,"bottom_under":3,"bottom_over":4,"feet_under":3,"feet_over":4},
	"Maid uniform":{"head_over":2,"top_under":0,"top_over":8,"feet_under":4,"feet_over":5},
	"Sleeveless tactical":{"top_under":0,"top_over":9,"bottom_under":0,"bottom_over":5,"feet_over":6,"hands_under":1},
	"Armored patrol":{"head_over":3,"top_under":0,"top_over":10,"bottom_under":0,"bottom_over":6,"feet_over":7,"hands_under":1},
	"Cropped jacket & cargos":{"top_under":6,"top_over":11,"bottom_under":0,"bottom_over":7,"feet_over":8,"hands_under":1},
	"Charcoal armor":{"top_under":5,"top_over":12,"bottom_under":4,"bottom_over":8,"feet_over":9,"hands_under":1}}
const GARMENTS := {"head_under":[null,preload("res://character/assets/female_visor.gltf")],"top_over":[null,preload("res://character/assets/jacket.gltf"),preload("res://character/assets/suit.gltf"),preload("res://character/assets/coat.gltf"),preload("res://character/assets/field.gltf"),preload("res://character/assets/officer.gltf"),preload("res://character/assets/lab.gltf")],"bottom_over":[null,null,preload("res://character/assets/cargo.gltf"),preload("res://character/assets/dress.gltf")],"head_over":[null,preload("res://character/assets/female_cap.gltf")],"feet_over":[null,preload("res://character/assets/boots.gltf"),preload("res://character/assets/combat.gltf"),preload("res://character/assets/pumps.gltf")]}

func set_clothes(title: String) -> void:
	var presets:=clothing_sets()
	if not presets.has(title): return
	var pieces := {}
	for slot: String in CLOTHING: pieces[slot]=presets[title].get(slot,profile_defaults()[slot])
	apply_profile(pieces)

var equipped_meshes := {}
var _profile: Dictionary = STANDARD.duplicate()
var _bindings: Array[Dictionary] = []
const StandingBlink = preload("res://character/studio/standing_blink.gd")
var editor_blink_enabled := false
var _standing_blink: StandingBlink
var _blink_sent := 0.0
var _material := ShaderMaterial.new()
var _hair_nodes: Array[MeshInstance3D] = []
var _equipment_hair_covered := false
var _equipment_lab_coat := false
var _last_position: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
var _last_velocity: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
var _drop := Vector2.ZERO
var _speed := Vector2.ZERO
var _breath_phase := 0.0
var _published := Vector2(INF, INF)

func _ready() -> void:
	_bind_tree($Geometry)
	_material.shader = StandingBlink.material_shader(MATERIAL) if editor_blink_enabled else MATERIAL
	if _material.shader != MATERIAL:
		_standing_blink = StandingBlink.new()
		_material.set_shader_parameter("studio_blink", 0.0)
	_material.set_shader_parameter("bare_atlas",preload("res://character/assets/skin_base.png"))
	_material.set_shader_parameter("tee_atlas",preload("res://character/assets/tee.png"))
	_material.set_shader_parameter("stocking_atlas",preload("res://character/assets/stockings.png"))
	_material.set_shader_parameter("atlas", preload("res://character/assets/female_512.png"))
	_material.set_shader_parameter("regions", preload("res://character/assets/regions.png"))
	if uses_retro_face():
		_material.set_shader_parameter("retro_face", preload("res://character/assets/retro_face_256.png"))
		_material.set_shader_parameter("retro_features", preload("res://character/assets/retro_features_256.png"))
		_material.set_shader_parameter("retro_feature_masks", preload("res://character/assets/retro_feature_masks_256.png"))
		_material.set_shader_parameter("retro_extra_eyes", preload("res://character/assets/retro_extra_eyes_256.png"))
		_material.set_shader_parameter("retro_extra_masks", preload("res://character/assets/retro_extra_masks_256.png"))
		_material.set_shader_parameter("retro_face_accents", preload("res://character/assets/retro_face_accents_256.png"))
	for mesh: MeshInstance3D in $Geometry.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = _material
		mesh.extra_cull_margin = 0.30
		if mesh.name in HAIR_MESH_NAMES:
			_hair_nodes.append(mesh)
			if uses_retro_face():
				var index := HAIR_MESH_NAMES.find(mesh.name)
				var material := ShaderMaterial.new()
				material.shader = MATERIAL
				material.set_shader_parameter("retro_hair_active",true)
				material.set_shader_parameter("retro_hair_atlas",RETRO_HAIR[index])
				mesh.material_override = material
	_apply_appearance()
	_update_clothing()
	_apply_all()
	reset_motion()

func uses_retro_face() -> bool:
	return true

func garments() -> Dictionary:
	return GARMENTS

func clothing_sets() -> Dictionary:
	return SETS

func clothing_slots() -> Dictionary:
	return CLOTHING

func profile_defaults() -> Dictionary:
	return STANDARD

func cap_equipped() -> bool:
	return _profile.head_over==1

func resolve_outfit_pairs(next: Dictionary,values: Dictionary) -> void:
	if values.has("top_over"):
		if next.top_over==2: next.bottom_over=1
		elif next.bottom_over==1: next.bottom_over=0
	elif values.has("bottom_over"):
		if next.bottom_over==1: next.top_over=2
		elif next.top_over==2: next.top_over=0

func profile_limits(key: String) -> Vector2:
	var slots:=clothing_slots()
	if slots.has(key):return Vector2(0,slots[key].size()-1)
	return limits(key)

func _wardrobe_path(slot: String, index: int) -> String:
	if not uses_retro_face():
		return ""
	var stem: String = WARDROBE_MESHES.get(slot, {}).get(index, "")
	return "" if stem.is_empty() else "res://character/assets/" + stem + ".gltf"

func _update_clothing() -> void:
	_write_weight("CapFit",float(cap_equipped()))
	_write_weight("VisorFit",float(_profile.head_under==1))
	_write_weight("ArmorFit",float(uses_retro_face() and _profile.head_over==3))
	for slot: String in ["top_under","bottom_under","feet_under","hands_under"]:
		var under_index := int(_profile[slot])
		_material.set_shader_parameter(slot, under_index if _wardrobe_path(slot, under_index).is_empty() else 0)
	var catalog:=garments()
	var keys:=catalog.keys()
	if uses_retro_face():
		for slot: String in WARDROBE_MESHES:
			if not keys.has(slot): keys.append(slot)
	for slot: String in keys:
		var index:=int(_profile[slot])
		if slot=="bottom_over" and index==1: index=0
		if equipped_meshes.has(slot):
			var previous: Node3D=equipped_meshes[slot]
			if previous.get_meta("item")==index: continue
			detach_outfit(previous)
			equipped_meshes.erase(slot)
			previous.queue_free()
		var path:=_wardrobe_path(slot,index)
		var scene: PackedScene
		if not path.is_empty():
			scene=load(path) as PackedScene
		elif index>0 and catalog.has(slot) and index<catalog[slot].size():
			scene=catalog[slot][index] as PackedScene
		if scene!=null:
			var garment: Node3D=scene.instantiate()
			garment.set_meta("item",index)
			var material: ShaderMaterial = garment_material(slot,index) if path.is_empty() else null
			var parts:=garment.find_children("*","MeshInstance3D",true,false)
			if garment is MeshInstance3D: parts.append(garment)
			for part: MeshInstance3D in parts:
				
				if material!=null: part.material_override=material
				part.extra_cull_margin=0.3
			if attach_outfit(garment):
				equipped_meshes[slot]=garment
			else:
				garment.free()
	# The hoodie is opaque. Keep the bra selected as a base layer, but
	# avoid tiny z-fights at the covered armholes at extreme slider values.
	if uses_retro_face() and equipped_meshes.has("top_under") and int(_profile.top_under)==4:
		(equipped_meshes.top_under as Node3D).visible = int(_profile.top_over)!=7

	# The fitted dress tucks under this coat only, without enlarging the coat.
	var sheath := uses_retro_face() and int(_profile.bottom_over)==3
	_material.set_shader_parameter("lab_dress_active", sheath)
	_apply_lab_dress_fit()

func _apply_lab_dress_fit() -> void:
	_write_weight("LabUnderCoat", float(uses_retro_face() and int(_profile.bottom_over)==3
		and (_equipment_lab_coat or int(_profile.top_over)==6)))

func set_equipment_lab_coat(enabled: bool) -> void:
	_equipment_lab_coat = enabled
	_apply_lab_dress_fit()

func garment_material(slot: String,index: int) -> ShaderMaterial:
	if not _wardrobe_path(slot,index).is_empty(): return null # Imported material
	var material := ShaderMaterial.new()
	material.shader=preload("res://character/assets/garment.gdshader")
	if slot=="head_under":material.shader=preload("res://character/assets/visor.gdshader")
	elif slot=="head_over":material.shader=preload("res://character/assets/cap.gdshader")
	elif slot=="top_over" and index>=2:
		var fabrics := [preload("res://character/assets/suit_cloth.png"),preload("res://character/assets/coat_cloth.png"),preload("res://character/assets/field_cloth.png"),preload("res://character/assets/officer_cloth.png"),preload("res://character/assets/lab_cloth.png")]
		material.set_shader_parameter("style",2)
		material.set_shader_parameter("cloth_atlas",fabrics[index-2])
	elif slot=="bottom_over":
		material.set_shader_parameter("style",2)
		material.set_shader_parameter("cloth_atlas",preload("res://character/assets/cargo_cloth.png") if index==2 else preload("res://character/assets/dress_cloth.png"))
	elif slot=="feet_over" and index>=2:
		material.set_shader_parameter("style",2)
		material.set_shader_parameter("cloth_atlas",preload("res://character/assets/combat_cloth.png") if index==2 else preload("res://character/assets/pumps_cloth.png"))
	material.set_shader_parameter("boot",slot=="feet_over")
	return material

func get_profile() -> Dictionary:
	var result := _profile.duplicate()
	if uses_retro_face():
		result["face_options_version"]=1
		result["cargo_layers_version"]=1
	result["motion_enabled"] = motion_enabled
	result["slider_settings"] = rules.config()
	return result

static func limits(key: String) -> Vector2:
	if CLOTHING.has(key):
		return Vector2(0,CLOTHING[key].size()-1)
	if Rules.DEFAULTS.has(key):
		return Rules.domain(key)/Rules.scale_for(key)
	match key:
		"pose": return Vector2(0,1)
		"hair_style": return Vector2(0,HAIR_MESH_NAMES.size())
		"hair_color": return Vector2(-1, HAIR.size()-1)
		"skin_color": return Vector2(0, SKIN.size()-1)
		"eye_shape": return Vector2(0,7)
		"brow_style": return Vector2(0,5)
		"mouth_shape", "makeup_style": return Vector2(0,2)
		"light_blush", "freckles": return Vector2(0,1)
		"face_shape": return Vector2(0,1)
		"eye_color": return Vector2(0, EYES.size()-1)
	return Vector2(-1,1)

func hair_index() -> int:
	if int(_profile.hair_color) == -1:
		# Auto on the transplant always uses blonde. No hairstyle replaces
		# an explicitly selected color. Preserve the original male fallback.
		if _material.get_shader_parameter("male_model") == true:
			return 1 if int(_profile.hair_style) == 2 else 0
		return {6:3,7:6,8:2,9:1,10:3}.get(int(_profile.hair_style),0)
	return int(_profile.hair_color)

func set_equipment_hair_covered(value: bool) -> void:
	if _equipment_hair_covered != value:
		_equipment_hair_covered = value
		_apply_appearance()

func _apply_appearance() -> void:
	var face_shape := int(_profile.face_shape)
	_write_weight("LowerChin",float(face_shape == 1))
	_material.set_shader_parameter("eye_shape",int(_profile.eye_shape))
	_material.set_shader_parameter("brow_style",int(_profile.brow_style))
	_material.set_shader_parameter("mouth_shape",int(_profile.mouth_shape))
	if uses_retro_face():
		for key: String in ["makeup_style","light_blush","freckles"]:
			_material.set_shader_parameter(key,int(_profile[key]))
	for node in _hair_nodes:
		node.visible = not _equipment_hair_covered and int(_profile.hair_style) == (HAIR_MESH_NAMES.find(node.name)+1)
		if uses_retro_face():
			(node.material_override as ShaderMaterial).set_shader_parameter("hair_tint",Color(HAIR[hair_index()]))
	_material.set_shader_parameter("hair_tint",Color(HAIR[hair_index()]))
	_material.set_shader_parameter("skin_tint",Color(SKIN[int(_profile.skin_color)]))
	_material.set_shader_parameter("eye_tint",Color(EYES[int(_profile.eye_color)]))

func neutral_height_scale() -> float:
	return 1.0

func neutral_height() -> float:
	return 168.0

func default_rules():
	return Rules.new()

func reset_profile() -> void:
	var defaults := profile_defaults().duplicate()
	defaults["motion_enabled"] = true
	defaults["slider_settings"] = default_rules().config()
	apply_profile(defaults)
	if is_node_ready():
		reset_motion()

## Signed shape parameters use -1..1. Height is in centimetres.
func set_parameter(key: String, value: float) -> void:
	apply_profile({key: value})

func edit_slider_setting(key: String, field: String, text: String) -> bool:
	var pending = default_rules()
	pending.load_settings(rules.config())
	if not pending.edit(key,field,text):
		return false
	apply_profile({"slider_settings":pending.config()})
	return true

## The edited hip or thigh leads. On bulk updates hips take priority.
func apply_profile(values: Dictionary) -> void:
	var next := _profile.duplicate()
	var config_changed := false
	if values.has("slider_settings") and rules.config()!=values.slider_settings:
		if not rules.load_settings(values.slider_settings):
			return
		config_changed=true
	for key: String in STANDARD:
		if not values.has(key) or typeof(values[key]) not in [TYPE_INT, TYPE_FLOAT]:
			continue
		var value := float(values[key])
		if not is_finite(value):
			continue
		var bounds := profile_limits(key)
		value = clampf(value,bounds.x,bounds.y)
		if typeof(STANDARD[key])==TYPE_INT:
			next[key] = roundi(value)
		else:
			next[key] = value
	resolve_outfit_pairs(next,values)
	if config_changed or values.keys().any(func(key: Variant) -> bool: return Rules.DEFAULTS.has(key)):
		next.merge(rules.resolve(next,values.keys()),true)
	var enabled := float(profile_defaults().motion_strength)>0.0
	next.motion_strength=profile_defaults().motion_strength
	if next==_profile and enabled==motion_enabled and not config_changed:
		return
	var old := _profile
	_profile = next
	if enabled!=motion_enabled:
		motion_enabled=enabled
	if is_node_ready():
		for slot: String in CLOTHING:
			if old[slot]!=next[slot]:
				_update_clothing()
				break
		for key: String in CHANNELS:
			if old[key]!=next[key]:
				_apply_channel(key)
		if old.pose != next.pose or old.height_cm != next.height_cm or old.hips != next.hips or old.thighs != next.thighs or old.arm_thickness != next.arm_thickness:
			_apply_pose()
		if old.hair_style!=next.hair_style or old.hair_color!=next.hair_color or old.skin_color!=next.skin_color or old.eye_color!=next.eye_color or old.face_shape!=next.face_shape or old.eye_shape!=next.eye_shape or old.brow_style!=next.brow_style or old.mouth_shape!=next.mouth_shape or old.makeup_style!=next.makeup_style or old.light_blush!=next.light_blush or old.freckles!=next.freckles:
			_apply_appearance()
		if old.height_cm!=next.height_cm or old.leg_ratio!=next.leg_ratio or old.rest_drop!=next.rest_drop or not motion_enabled or next.motion_strength==0:
			reset_motion()
	profile_changed.emit(get_profile())

func _apply_channel(key: String) -> void:
	var value := float(_profile[key])
	if key=="bust":
		_material.set_shader_parameter("bust_size",value)
	if key == "height_cm" or key == "leg_ratio":
		_material.set_shader_parameter("length_offsets",Vector2((float(_profile.height_cm)-neutral_height())*0.01,float(_profile.leg_ratio)))
	if key == "height_cm":
		var difference := value - neutral_height()
		value = difference / (22.0 if difference >= 0.0 else 18.0) / (neutral_height_scale())
	var channel: String = CHANNELS[key]
	_write_weight(channel + "Plus", maxf(0.0, value))
	_write_weight(channel + "Minus", maxf(0.0, -value))

func _apply_all() -> void:
	for key: String in CHANNELS:
		_apply_channel(key)
	_apply_pose()

## On the female model the thinner former -50 fit is today's neutral.
func _arm_shape_value(value: float) -> float:
	if value <= 0.0:
		return -0.5 + 0.5 * value
	if value <= 0.25:
		return -0.5 + 3.0 * value
	return value

static func arm_control_from_legacy(value: float) -> float:
	if value <= -0.5:
		return 2.0 * (value + 0.5)
	if value <= 0.25:
		return (value + 0.5) / 3.0
	return value

func _apply_pose() -> void:
	_update_standing_blink(0.0)
	var scale_factor := float(_profile.height_cm) / neutral_height()
	var wide := clampf(0.67 * float(_profile.hips) + 0.33 * float(_profile.thighs)
			+ 1.4 * (1.0 - scale_factor), 0.0, 1.0)
	var weight := float(_profile.pose) * scale_factor
	_write_weight("IdleArms", weight * (1.0 - wide))
	_write_weight("IdleWide", weight * wide)
	# Each pose has radial offsets around its own elbow and wrist centers.
	var thickness := _arm_shape_value(float(_profile.arm_thickness))
	_apply_thickness("ArmThickness", thickness * (scale_factor - weight))
	_apply_thickness("IdleThickness", thickness * weight * (1.0 - wide))
	_apply_thickness("WideThickness", thickness * weight * wide)
	if _profile.pose == 0:
		_breath_phase = 0.0
	_write_weight("IdleBreath", 0.5 - 0.5 * cos(_breath_phase))

func _apply_thickness(prefix: String, amount: float) -> void:
	_write_weight(prefix + "Plus", maxf(amount, 0.0))
	_write_weight(prefix + "Minus", maxf(-amount, 0.0))

func _shape_indices(mesh_node: MeshInstance3D) -> Dictionary:
	var indices := {}
	if mesh_node.mesh is ArrayMesh:
		var mesh := mesh_node.mesh as ArrayMesh
		for i in mesh.get_blend_shape_count():
			indices[String(mesh.get_blend_shape_name(i))] = i
	return indices

func _bind_tree(root: Node) -> int:
	var added := 0
	if root is MeshInstance3D:
		var indices := _shape_indices(root)
		var relevant := false
		for key: String in CHANNELS.values() + ["ArmThickness", "IdleThickness", "WideThickness"]:
			relevant = relevant or indices.has(key + "Plus") or indices.has(key + "Minus")
		for key in ["ChestDownL", "ChestDownR", "ChestUpL", "ChestUpR", "IdleArms", "IdleWide", "IdleBreath", "VisorFit"]:
			relevant = relevant or indices.has(key)
		if relevant:
			_bindings.append({"ref": weakref(root), "keys": indices})
			added = 1
	for child in root.get_children():
		added += _bind_tree(child)
	return added

## A garment supplies the named shapes for the areas it covers, in body-local space.
func attach_outfit(outfit: Node3D) -> bool:
	if not is_instance_valid(outfit) or outfit == self or outfit.is_ancestor_of(self):
		return false
	if outfit.get_parent() == $Outfits:
		return true
	if is_ancestor_of(outfit) or _bind_tree(outfit) == 0:
		return false
	if outfit.get_parent() == null:
		$Outfits.add_child(outfit)
	else:
		outfit.reparent($Outfits, false)
	_apply_all()
	_publish_motion(true)
	return true

## Leaves the detached node alive for the caller to reuse or free.
func detach_outfit(outfit: Node3D) -> void:
	if not is_instance_valid(outfit) or outfit.get_parent() != $Outfits:
		return
	for i in range(_bindings.size() - 1, -1, -1):
		var item: Node = _bindings[i]["ref"].get_ref()
		if item == null or item == outfit or outfit.is_ancestor_of(item):
			_bindings.remove_at(i)
	$Outfits.remove_child(outfit)

func _write_weight(key: String, value: float) -> void:
	for i in range(_bindings.size() - 1, -1, -1):
		var mesh_node := _bindings[i]["ref"].get_ref() as MeshInstance3D
		if not is_instance_valid(mesh_node) or not is_ancestor_of(mesh_node):
			_bindings.remove_at(i)
			continue
		var indices: Dictionary = _bindings[i]["keys"]
		if indices.has(key):
			mesh_node.set_blend_shape_value(int(indices[key]), value)

func _anchor_point(side: int) -> Vector3:
	var x := 0.072 if side == 0 else -0.072
	if is_instance_valid(motion_anchor) and motion_anchor.is_inside_tree():
		return motion_anchor.to_global(Vector3(x, 0.0, 0.035))
	var height_delta := (float(_profile.height_cm) - neutral_height()) * 0.01
	return to_global(Vector3(x, 1.24 + 0.84 * height_delta + 0.014*float(_profile.leg_ratio), 0.075))

func _chest_basis() -> Basis:
	if is_instance_valid(motion_anchor) and motion_anchor.is_inside_tree():
		return motion_anchor.global_transform.basis.orthonormalized()
	return global_transform.basis.orthonormalized()

func _rest_drop() -> float:
	return resting_offset_m() * maxf(0.0, _chest_basis().y.dot(Vector3.UP))

func resting_offset_m() -> float:
	return (0.013 + 0.009 * float(_profile.bust)) * float(_profile.rest_drop)

## Call after teleports or an abrupt change of animation anchor.
func reset_motion() -> void:
	var rest := _rest_drop()
	_drop = Vector2(rest, rest)
	_speed = Vector2.ZERO
	for side in 2:
		_last_position[side] = _anchor_point(side)
		_last_velocity[side] = Vector3.ZERO
	_publish_motion(true)

func _publish_motion(force: bool = false) -> void:
	if not force and _drop.distance_squared_to(_published) < 0.000000000025:
		return
	_published = _drop
	for side in 2:
		var suffix := "L" if side == 0 else "R"
		var weight := clampf(_drop[side] / TRAVEL_M, -1.0, 1.0)
		_write_weight("ChestDown" + suffix, maxf(weight, 0.0))
		_write_weight("ChestUp" + suffix, maxf(-weight, 0.0))

func _update_standing_blink(delta: float) -> void:
	if _standing_blink == null:
		return
	var amount := _standing_blink.step(delta, int(_profile.pose) == 1)
	if amount != _blink_sent:
		_material.set_shader_parameter("studio_blink", amount)
		_blink_sent = amount

func _physics_process(delta: float) -> void:
	_update_standing_blink(delta)
	if _profile.pose == 1 and delta > 0.0:
		_breath_phase = fposmod(_breath_phase + TAU * delta / 4.5, TAU)
		_write_weight("IdleBreath", 0.5 - 0.5 * cos(_breath_phase))
	if not motion_enabled or delta <= 0.0:
		return
	if delta > 0.12:
		reset_motion()
		return
	var points: Array[Vector3] = [_anchor_point(0), _anchor_point(1)]
	if points[0].distance_to(_last_position[0]) > 0.45 or points[1].distance_to(_last_position[1]) > 0.45:
		reset_motion()
		return
	var basis_now := _chest_basis()
	var rest := _rest_drop()
	var bust := float(_profile.bust)
	var omega := (17.5 - 2.5 * bust) / sqrt(SPRING_MASS)
	var swing := 0.0155 + 0.0025*bust
	var substeps := maxi(1, ceili(delta * 120.0))
	var step := delta / float(substeps)
	for side in 2:
		var velocity := (points[side] - _last_position[side]) / delta
		var accel := (velocity - _last_velocity[side]) / delta
		_last_position[side] = points[side]
		_last_velocity[side] = velocity
		var drive := accel.dot(basis_now.y) + 0.18 * accel.dot(basis_now.z)
		drive = clampf(drive, -22.0, 22.0) * (0.40 + 0.10*bust) * float(_profile.motion_strength)/SPRING_MASS
		for _i in substeps:
			var force := omega * omega * (rest - _drop[side]) - 1.48 * omega * _speed[side] + drive
			_speed[side] += force * step
			var candidate := _drop[side] + _speed[side] * step
			var bounded := clampf(candidate, rest-swing, rest+swing)
			_drop[side] = bounded
			if bounded != candidate:
				_speed[side] = 0.0
	_publish_motion()
