extends RefCounted

const TITLE := "Comms Operator"
const PARTS := {
	"ears": "Antenna Headset",
	"chest_armor": "Comms Plate Harness",
	"top": "Comms Field Shirt",
	"bottom": "Comms Cargo Trousers",
	"waist": "Comms Utility Belt",
	"legs": "Right Thigh Pouch & Knee Plates",
}

static func entries(body: String) -> Dictionary:
	var result := {}
	for slot: String in PARTS:
		var path := "res://character/assets/comms_operator_%s/%s.gltf" % [body, slot]
		if not ResourceLoader.exists(path, "PackedScene"):
			return {}
		var scene := load(path) as PackedScene
		if scene == null:
			return {}
		result["current/comms_operator/%s/%s" % [body, slot]] = {
			"name": PARTS[slot], "category": "current", "slots": [slot], "scene": scene,
		}
	return result

static func shared_items(body: String) -> Array[String]:
	# Same design as the established dark fingerless gloves and cuffed boots.
	# Reuse their item IDs rather than creating duplicate tiles.
	return ["current/cloaked_operator/%s/hands" % body, "current/cloaked_operator/%s/shoes" % body]
