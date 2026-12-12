extends RefCounted

const TITLE := "Field Technician"
const PARTS := {
	"eyewear": "Rectangular Field Glasses",
	"underwear_top": "Gray Crew-Neck Tee",
	"top": "Burgundy-Yoke Field Jacket",
	"bottom": "Field Technician Trousers",
	"legs": "Twin Thigh Pouches & Knee Plates",
}

static func entries(body: String) -> Dictionary:
	var result := {}
	var prefix := "current/field_technician/%s/" % body
	for slot: String in PARTS:
		var path := "res://character/assets/field_technician_%s/%s.gltf" % [body, slot]
		if not ResourceLoader.exists(path, "PackedScene"):
			return {}
		var scene := load(path) as PackedScene
		if scene == null:
			return {}
		var data := {"name": PARTS[slot], "category": "current", "slots": [slot], "scene": scene}
		if slot == "top":
			# The narrow open collar is fitted to this crew-neck, not all bras/tops.
			data["reveals_items"] = [prefix + "underwear_top"]
		result[prefix + slot] = data
	return result

static func shared_items(body: String) -> Array[String]:
	return ["current/comms_operator/%s/waist" % body, "current/cloaked_operator/%s/hands" % body,
		"current/cloaked_operator/%s/shoes" % body]
