extends RefCounted
## One descriptor per design; body-specific names are set where the garment differs.

const DESIGNS := {
	"dress_uniform": {
		"name": "Dress Uniform",
		"parts": {"hat":"Burgundy Garrison Cap","underwear_top":"Gray Shirt & Tie",
			"top":"Dress Uniform Jacket","bottom":"Striped Dress Skirt","socks":"Opaque Charcoal Hosiery",
			"shoes":"Dress Ankle Boots"},
		"required": ["hat","top","bottom","socks"],
		"fallback": {"waist":"comms_operator/waist", "shoes":"cloaked_operator/shoes"},
	},
	"flight_crew": {
		"name": "Flight Crew",
		"parts": {"face":"Segmented Flight Collar", "chest_armor":"Flight Harness", "shoulders":"Flight Shoulder Plates",
			"top":"Gray Flight Jacket", "bottom":"Gray Flight Trousers", "legs":"Flight Pouches & Knee Plates"},
		"required": ["face","chest_armor","top","bottom"],
		"fallback": {"waist":"comms_operator/waist", "hands":"cloaked_operator/hands",
			"shoes":"cloaked_operator/shoes", "legs":"cloaked_operator/legs"},
	},
	"red_lens_armor": {
		"name": "Red-Lens Armor",
		"parts": {"helmet":"Triple Red-Lens Helmet", "chest_armor":"Segmented Chest Armor",
			"shoulders":"Red-Trim Shoulder Plates","arms":"Armored Forearm Guards",
			"top":"Charcoal Armor Undersuit Top","bottom":"Charcoal Armor Undersuit Trousers",
			"legs":"Shin Plates & Twin Pouches"},
		"required": ["helmet","chest_armor","shoulders","arms","top","bottom","legs"],
		"fallback": {"waist":"comms_operator/waist", "hands":"cloaked_operator/hands",
			"shoes":"cloaked_operator/shoes"},
	},
	"armored_pilot": {
		"name": "Armored Pilot",
		"parts": {"chest_armor":"Pilot Chest Plate", "shoulders":"Burgundy Pilot Shoulder Plates",
			"top":"Red-Piped Flight Top", "bottom":"Red-Piped Flight Trousers",
			"legs":"Pilot Thigh Pouches & Knee Plates"},
		"required": ["chest_armor","shoulders","top","bottom","legs"],
		"fallback": {"waist":"comms_operator/waist", "hands":"cloaked_operator/hands",
			"shoes":"cloaked_operator/shoes"},
	},
	"beret_officer": {
		"name": "Beret Officer",
		"parts": {"hat":"Slanted Officer Beret", "cloak":"Officer Shoulder Cape", "chest_armor":"Officer Breastplate",
			"top":"Split-Hem Field Tunic", "bottom":"Officer Stripe Trousers", "legs":"Officer Thigh Pouch"},
		"required": ["hat","cloak","top","bottom"],
		"fallback": {"waist":"comms_operator/waist", "hands":"cloaked_operator/hands",
			"shoes":"cloaked_operator/shoes", "legs":"comms_operator/legs", "chest_armor":"armored_pilot/chest_armor"},
	},
}

const MALE_DRESS_PART_NAMES := {"bottom":"Striped Dress Trousers", "socks":"Charcoal Dress Socks"}

static func designs(body: String) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for key: String in DESIGNS:
		var def: Dictionary = DESIGNS[key]
		var prefix := "current/%s/%s/" % [key, body]
		var items := {}
		var assigned := {}
		for slot: String in def.parts:
			var path := "res://character/assets/%s_%s/%s.gltf" % [key, body, slot]
			if not ResourceLoader.exists(path, "PackedScene"):
				continue
			var scene := load(path) as PackedScene
			if scene == null:
				continue
			var item_name: String = def.parts[slot]
			if body == "male" and key == "dress_uniform":
				item_name = MALE_DRESS_PART_NAMES.get(slot, item_name)
			var entry := {"name": item_name, "category": "current", "slots": [slot], "scene": scene}
			if slot == "helmet":
				entry.merge({"covers_hair": true, "hides": ["hat", "eyewear", "face", "ears"]})
			elif key == "dress_uniform" and slot == "top":
				entry["reveals_items"] = [prefix + "underwear_top"]
			if key == "red_lens_armor":
				if slot == "chest_armor":
					entry["fit_excludes"] = ["current/field_technician/%s/top" % body]
					if body == "female":
						entry.fit_excludes.append("legacy/female/top_over/7")
				elif slot == "legs":
					entry["fit_excludes"] = ["current/comms_operator/%s/bottom" % body,
						"current/cloaked_operator/%s/bottom" % body]
					if body == "male":
						entry.fit_excludes.append("legacy/male/bottom_over/3")
			items[prefix + slot] = entry
			assigned[slot] = true
		if not def.required.all(func(s: String) -> bool: return assigned.has(s)):
			continue
		var reused: Array[String] = []
		for slot: String in def.fallback:
			if not assigned.has(slot):
				var parts: PackedStringArray = def.fallback[slot].split("/")
				reused.append("current/%s/%s/%s" % [parts[0], body, parts[1]])
		result.append({"title": def.name, "items": items, "reused": reused})
	return result
