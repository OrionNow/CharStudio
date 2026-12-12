extends RefCounted

const TITLE := "Cloaked Operator"
const PARTS := {
	"helmet": "V-Visor Helmet",
	"cloak": "Burgundy-Trim Drape",
	"chest_armor": "Field Chest Rig",
	"top": "Rolled-Sleeve Field Shirt",
	"bottom": "Slate Field Trousers",
	"waist": "Utility Belt",
	"legs": "Thigh Pouches & Knee Plates",
	"hands": "Operator Gloves",
	"shoes": "Operator Boots",
}

static func entries(body: String) -> Dictionary:
	var result := {}
	for slot: String in PARTS:
		var path := "res://character/assets/cloaked_operator_%s/%s.gltf" % [body, slot]
		if not ResourceLoader.exists(path, "PackedScene"):
			return {}
		var scene := load(path) as PackedScene
		if scene == null:
			return {}
		var item := {"name": PARTS[slot], "category": "current", "slots": [slot], "scene": scene}
		if slot == "helmet":
			item.merge({"hides": ["hat", "eyewear", "face", "ears"], "covers_hair": true})
		result["current/cloaked_operator/%s/%s" % [body, slot]] = item
	return result
