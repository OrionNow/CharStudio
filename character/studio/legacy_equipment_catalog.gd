extends RefCounted
## Explicit migration rules: the old renderer channel is not the equipment slot.
## Keep archive IDs stable where an older selection has a direct counterpart.

const F := "legacy/female/"
const M := "legacy/male/"
const LAB := [F+"head_under/2", F+"top_over/6", F+"bottom_over/3", F+"feet_under/2", F+"feet_over/3", F+"hands_under/1"]
const CASUAL := [F+"top_over/7", F+"bottom_over/4", F+"feet_under/3", F+"feet_over/4", F+"top_under/4", F+"bottom_under/3"]

const PRESETS := {
	"female": {
		"Athletic base": [],
		"Jacket outfit": [F+"top_under/2", F+"top_over/1", F+"feet_under/1", F+"feet_over/1"],
		"Mechanic": [F+"top_over/2", F+"mechanic/tank", F+"mechanic/gloves", F+"feet_over/10"],
		"Laboratory": LAB,
		"Field fatigues": [F+"top_over/4", F+"field/chest", F+"bottom_over/2", F+"field/waist", F+"field/knees", F+"hands_under/1", F+"feet_over/12"],
		"Parade officer": [F+"head_over/1", F+"top_over/5", F+"parade/belt", F+"parade/epaulettes", F+"bottom_under/2", F+"feet_under/1", F+"feet_over/11"],
		"Field medic": [F+"top_under/3", F+"top_over/3", F+"bottom_over/9", F+"feet_under/1", F+"feet_over/13", F+"hands_under/1"],
		"Casual hoodie": CASUAL,
		"Maid uniform": [F+"head_over/2", F+"top_over/8", F+"maid/apron", F+"feet_under/4", F+"feet_over/5"],
		"Sleeveless tactical": [F+"top_over/9", F+"bottom_over/5", F+"tactical/belt", F+"tactical/leg_kit", F+"feet_over/6", F+"hands_under/1"],
		"Armored patrol": [F+"head_over/3", F+"top_over/10", F+"patrol/chest", F+"patrol/shoulders", F+"patrol/bracers",
			F+"bottom_over/6", F+"patrol/belt", F+"patrol/leg_plates", F+"feet_over/7", F+"hands_under/1"],
		"Cropped jacket & cargos": [F+"top_under/6", F+"top_over/11", F+"bottom_over/7", F+"cargo/belt", F+"feet_over/8", F+"hands_under/1"],
		"Charcoal armor": [F+"top_under/5", F+"bottom_under/4", F+"top_over/12", F+"charcoal/shoulders",
			F+"charcoal/bracers", F+"charcoal/belt", F+"bottom_over/8", F+"feet_over/9", F+"hands_under/1"],
	},
	"male": {
		"Boxer briefs": [M+"bottom_under/1"],
		"Service uniform": [M+"top_over/1", M+"service/belt", M+"bottom_over/2", M+"feet_over/1", M+"top_under/3"],
		"Field fatigues": [M+"head_over/3", M+"top_over/2", M+"field/vest", M+"field/waist", M+"field/arm_guards",
			M+"bottom_over/3", M+"field/knee_pads", M+"feet_over/2", M+"hands_under/1"],
		"Parade officer": [M+"head_over/2", M+"top_over/3", M+"bottom_over/4", M+"feet_over/3"],
		"Maroon officer": [M+"top_over/4", M+"bottom_over/5", M+"feet_over/4"],
		"Navy greatcoat": [M+"top_over/5", M+"navy/crossbelt", M+"bottom_over/6", M+"feet_over/5", M+"top_under/4", M+"hands_under/1"],
	},
}
const FEMALE_TOP := {
	1: ["top"], 2: ["top","bottom"], 3: ["coat"], 4: ["top"],
	5: ["top","bottom"], 6: ["coat"], 7: ["top"], 8: ["top","bottom"],
	9: ["top"], 10: ["top"], 11: ["top"], 12: ["chest_armor"],
}
const MAP := {
	F+"top_over/1": {"reveals_items":[F+"top_under/2"]},
	F+"top_over/2": {"scene_path":"legacy_female/mechanic_jumpsuit", "reveals_items":[F+"mechanic/tank"]},
	F+"top_over/3": {"covers_slots":["top","chest_armor","shoulders"]},
	F+"top_over/4": {"scene_path":"legacy_female_field/field_jacket"},
	F+"bottom_over/2": {"scene_path":"legacy_female_field/field_trousers"},
	F+"top_over/5": {"scene_path":"legacy_female/parade_tunic"},
	F+"top_over/6": {"covers_slots":["top","bottom","waist","chest_armor","shoulders"], "keeps_visible":[F+"bottom_over/3"]},
	F+"top_over/7": {"layered_scenes":{F+"top_over/6":preload("res://character/assets/w115_casual_hoodie_under_lab.gltf")}},
	F+"bottom_over/4": {"layered_scenes":{F+"top_over/6":preload("res://character/assets/w115_casual_shorts_under_lab.gltf")}},
	F+"top_over/8": {"scene_path":"legacy_female/maid_dress"},
	F+"top_over/10": {"scene_path":"legacy_female_armor/patrol_liner", "name":"Patrol Liner Top"},
	F+"top_over/11": {"reveals_items":[F+"top_under/6"]},
	F+"top_over/12": {"scene_path":"legacy_female_armor/charcoal_chest", "name":"Charcoal Chest Plate"},
	F+"bottom_over/5": {"scene_path":"legacy_female_armor/tactical_pants"},
	F+"bottom_over/6": {"scene_path":"legacy_female_armor/patrol_pants"},
	F+"bottom_over/7": {"scene_path":"legacy_cargo_trousers"},
	F+"bottom_over/8": {"scene_path":"legacy_female_armor/charcoal_leg_kit", "name":"Charcoal Leg Armor & Pouches"},
	F+"head_over/3": {"hides":["hat","eyewear","ears"]},
	M+"top_over/1": {"scene_path":"legacy_male_gear/service_tunic", "reveals_items":[M+"top_under/3"]},
	M+"top_over/2": {"name":"Olive Field Jacket", "scene_path":"legacy_male_gear/field_jacket"},
	M+"bottom_over/3": {"name":"Olive Field Trousers", "scene_path":"legacy_male_gear/field_trousers"},
	M+"top_over/5": {"scene_path":"legacy_male_gear/navy_coat", "covers_slots":["top","bottom","waist","chest_armor","shoulders"],
		"keeps_visible":[M+"bottom_over/6", M+"navy/crossbelt"]},
	M+"head_over/3": {"hides":["hat","eyewear","ears"]},
}
# [Name, slot, GLTF relative to character/assets].
const REQUIRED_FIT := {F+"maid/apron": F+"top_over/8", M+"navy/crossbelt": M+"top_over/5"}
const PIECES := {
	F+"field/chest": ["Field Fatigues Chest Webbing","chest_armor","legacy_female_field/field_chest_webbing"],
	F+"field/waist": ["Field Fatigues Utility Belt","waist","legacy_female_field/field_utility_belt"],
	F+"field/knees": ["Field Fatigues Knee Pads","legs","legacy_female_field/field_knee_pads"],
	F+"cargo/belt": ["Cargo Outfit Belt","waist","legacy_cargo_belt"],
	M+"service/belt": ["Service Uniform Belt","waist","legacy_male_gear/service_belt"],
	M+"field/vest": ["Field Plate Vest","chest_armor","legacy_male_gear/field_vest"],
	M+"field/waist": ["Field Belt & Pouches","waist","legacy_male_gear/field_waist"],
	M+"field/arm_guards": ["Field Arm Guards","arms","legacy_male_gear/field_arm_guards"],
	M+"field/knee_pads": ["Field Knee Pads","legs","legacy_male_gear/field_knee_pads"],
	M+"navy/crossbelt": ["Greatcoat Crossbelt","waist","legacy_male_gear/navy_crossbelt"],
	F+"mechanic/tank": ["Black Mechanic Tank","underwear_top","legacy_female/mechanic_tank"],
	F+"mechanic/gloves": ["Mechanic Work Gloves","hands","legacy_female/mechanic_gloves"],
	F+"parade/belt": ["White Parade Belt","waist","legacy_female/parade_belt"],
	F+"parade/epaulettes": ["Gold Parade Epaulettes","shoulders","legacy_female/parade_epaulettes"],
	F+"maid/apron": ["White Maid Apron","waist","legacy_female/maid_apron"],
	F+"tactical/belt": ["Tactical Utility Belt","waist","legacy_female_armor/tactical_belt"],
	F+"tactical/leg_kit": ["Tactical Pouches & Knee Plates","legs","legacy_female_armor/tactical_leg_kit"],
	F+"patrol/chest": ["Patrol Chest Plate","chest_armor","legacy_female_armor/patrol_chest"],
	F+"patrol/shoulders": ["Patrol Shoulder Guards","shoulders","legacy_female_armor/patrol_shoulders"],
	F+"patrol/bracers": ["Patrol Bracers","arms","legacy_female_armor/patrol_bracers"],
	F+"patrol/belt": ["Patrol Equipment Belt","waist","legacy_female_armor/patrol_belt"],
	F+"patrol/leg_plates": ["Patrol Knee Plates & Pouches","legs","legacy_female_armor/patrol_leg_plates"],
	F+"charcoal/shoulders": ["Charcoal Shoulder Plates","shoulders","legacy_female_armor/charcoal_shoulders"],
	F+"charcoal/bracers": ["Charcoal Arm Plates","arms","legacy_female_armor/charcoal_bracers"],
	F+"charcoal/belt": ["Charcoal Armor Belt","waist","legacy_female_armor/charcoal_belt"],
}

static func slot_keys(model: String, channel: String, i: int) -> Array:
	match channel:
		"head_under": return ["eyewear"]
		"head_over":
			return ["helmet"] if i == 3 else ["hat"]
		"top_under": return ["underwear_top"]
		"bottom_under": return ["underwear_bottom"]
		"top_over":
			if model == "female": return FEMALE_TOP.get(i, [])
			return ["coat"] if i == 5 else ["top"]
		"bottom_over":
			if model == "female":
				if i == 1: return [] # historical duplicate of Mechanic, not a second pair of pants
				if i == 3: return ["top","bottom"]
				if i == 8: return ["legs"]
			return ["bottom"]
		"feet_under": return ["socks"]
		"feet_over": return ["shoes"]
		"hands_under", "hands_over": return ["hands"]
	return []

static func _load_scene(stem: String) -> PackedScene:
	var path := "res://character/assets/" + stem + ".gltf"
	return load(path) as PackedScene if ResourceLoader.exists(path, "PackedScene") else null

static func variant(model: String, channel: String, index: int, label: String) -> Dictionary:
	var id := "legacy/%s/%s/%d" % [model, channel, index]
	var entry := {"name":label, "category":"legacy", "slots":slot_keys(model, channel, index), "render":{channel:index}}
	entry.merge(MAP.get(id, {}), true)
	if entry.has("scene_path"):
		var scene := _load_scene(entry.scene_path)
		if scene == null:
			# Don't show a partially imported item or accidentally fall back to
			# its unsplit geometry. The preset only loads once all parts exist.
			entry["slots"] = []
		else:
			entry["scene"] = scene
			entry.erase("render")
	return entry

static func separated(model: String) -> Dictionary:
	var result := {}
	for id: String in PIECES:
		if not id.begins_with("legacy/" + model + "/"):
			continue
		var data: Array = PIECES[id]
		var scene := _load_scene(data[2])
		if scene != null:
			result[id] = {"name":data[0], "category":"legacy", "slots":[data[1]], "scene":scene}
			if REQUIRED_FIT.has(id):
				result[id]["requires_visible"] = REQUIRED_FIT[id]
	return result
