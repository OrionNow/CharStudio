extends RefCounted
## Slot occupancy is independent of how an item is rendered.
signal changed

const CloakedOperator = preload("res://character/studio/cloaked_operator_catalog.gd")
const CommsOperator = preload("res://character/studio/comms_operator_catalog.gd")
const FieldTechnician = preload("res://character/studio/field_technician_catalog.gd")
const FactionOutfits = preload("res://character/studio/faction_outfit_catalog.gd")
const Legacy = preload("res://character/studio/legacy_equipment_catalog.gd")

const SLOTS := ["helmet", "hat", "eyewear", "face", "ears", "back", "cloak", "shoulders",
	"chest_armor", "coat", "top", "waist", "bottom", "arms", "hands", "legs",
	"shoes", "socks", "underwear_top", "underwear_bottom"]
const LABELS := {
	"helmet": "Helmet", "hat": "Hat", "eyewear": "Eyewear", "face": "Face", "ears": "Ears",
	"back": "Back", "cloak": "Cloak", "shoulders": "Shoulders", "chest_armor": "Chest Armor",
	"coat": "Coat", "top": "Top", "bottom": "Bottom", "hands": "Hands", "arms": "Arms",
	"legs": "Legs", "shoes": "Shoes", "waist": "Waist", "socks": "Socks", "underwear_top": "Underwear Top", "underwear_bottom": "Underwear Bottom",
}
# Higher layers resolve first. Order alone does not hide another garment:
# partial coverage (e.g. shoes over socks) still depends on the item fit.
const SLOT_DEPTH := {
	"underwear_top": 0, "underwear_bottom": 0, "socks": 0,
	"top": 20, "bottom": 20, "face": 20, "eyewear": 20, "ears": 20,
	"shoes": 40, "hands": 40, "arms": 40, "legs": 40, "waist": 40,
	"hat": 40, "back": 40, "shoulders": 60, "chest_armor": 60,
	"helmet": 80, "coat": 80, "cloak": 100,
}
const DEFAULT_OPAQUE_COVER := {
	"top": ["underwear_top"], "bottom": ["underwear_bottom"],
}
const LAB_ITEMS := Legacy.LAB
const CASUAL_ITEMS := Legacy.CASUAL
# Define new pieces by a stable ID, name, body ("female" or "male"), slots,
# and either a fitted PackedScene (scene) or a legacy render-channel dictionary.
# Optional hides contains slot keys; hide_items contains specific catalog IDs.
# Priority breaks ties among items on the same layer. Use reveals_slots to
# opt out of default opaque coverage for a deliberately exposed base garment.
const DEFAULT_ITEMS := ["legacy/female/top_under/1", "legacy/female/bottom_under/1", "legacy/male/bottom_under/1"]
const CURRENT_ITEMS := {}

var catalog := {}
var archived_presets := {}
var current_presets := {}
var equipped: Array[String] = []
var defaults: Array[String] = []

func setup(model: String, legacy_slots: Dictionary, legacy_presets: Dictionary = {}) -> void:
	catalog.clear()
	archived_presets.clear()
	current_presets.clear()
	for title: String in legacy_presets:
		archived_presets[title] = {"category": "legacy", "mapped": false, "render": legacy_presets[title].duplicate(true)}
	defaults.clear()
	for channel: String in legacy_slots:
		var names: Array = legacy_slots[channel]
		for index in range(1, names.size()):
			if str(names[index]).is_empty():
				continue
			var id := "legacy/%s/%s/%d" % [model, channel, index]
			var entry := Legacy.variant(model, channel, index, names[index])
			if id in DEFAULT_ITEMS:
					defaults.append(id)
			catalog[id] = entry
	catalog.merge(Legacy.separated(model))
	for name_: String in Legacy.PRESETS.get(model, {}):
		var items: Array = Legacy.PRESETS[model][name_]
		if archived_presets.has(name_) and _group_slots(items) != null:
			archived_presets[name_].merge({"mapped": true, "items": items}, true)
	for id: String in CURRENT_ITEMS:
		if CURRENT_ITEMS[id].get("body", "") == model:
			catalog[id] = CURRENT_ITEMS[id].merged({"category": "current"}, true)
	_register_current(CloakedOperator.TITLE, CloakedOperator.entries(model))
	_register_current(CommsOperator.TITLE, CommsOperator.entries(model), CommsOperator.shared_items(model))
	_register_current(FieldTechnician.TITLE, FieldTechnician.entries(model), FieldTechnician.shared_items(model))
	for outfit: Dictionary in FactionOutfits.designs(model):
		_register_current(outfit.title, outfit.items, outfit.reused)
	restore(null)

func _register_current(title: String, pieces: Dictionary, reused: Array = []) -> void:
	if pieces.is_empty():
		return
	catalog.merge(pieces)
	var ids := pieces.keys()
	ids.append_array(reused)
	if _group_slots(ids) != null:
		current_presets[title] = {"mapped": true, "category": "current", "items": ids}

func outfits_for(category: String) -> Dictionary:
	var result := {}
	var presets := current_presets if category == "current" else archived_presets
	for title: String in presets:
		var item: Dictionary = presets[title]
		if item.get("mapped", false) and item.category == category:
			result[title] = item
	return result

func hair_covered() -> bool:
	var hidden := hidden_by()
	for id: String in equipped:
		if not hidden.has(id) and entry(id).get("covers_hair", false):
			return true
	return false

func entry(id: String) -> Dictionary:
	return catalog.get(id, {})

func _slots(id: String) -> Array:
	return entry(id).get("slots", [])

func _mapped(id: String) -> bool:
	var occupied := _slots(id)
	return not occupied.is_empty() and occupied.all(func(slot: Variant) -> bool: return slot in SLOTS)

func items_for(slot: String, category: String) -> Array[String]:
	var result: Array[String] = []
	for id: String in catalog:
		if _mapped(id) and slot in _slots(id) and entry(id).get("category") == category:
			result.append(id)
	result.sort_custom(func(a: String, b: String) -> bool: return str(entry(a).name).nocasecmp_to(str(entry(b).name)) < 0)
	return result

func owner_of(slot: String) -> String:
	for id: String in equipped:
		if slot in _slots(id):
			return id
	return ""

func conflicts(id: String) -> Array[String]:
	var result: Array[String] = []
	for slot: String in _slots(id):
		var owner := owner_of(slot)
		if owner != "" and owner != id and owner not in result:
			result.append(owner)
	return result

func equip(id: String, allow_replace := false) -> bool:
	return equip_group([id], allow_replace)

func group_conflicts(items: Array) -> Array[String]:
	var result: Array[String] = []
	for id: String in items:
		for other: String in conflicts(id):
			if other not in result:
				result.append(other)
	return result

func _group_slots(items: Array) -> Variant:
	var claimed := {}
	for id: Variant in items:
		if not id is String or not _mapped(id):
			return null
		for slot: String in _slots(id):
			if claimed.has(slot):
				return null
			claimed[slot] = true
	return claimed

## A full outfit starts from default underwear. Non-conflicting default layers
## remain; unrelated pieces from the previous outfit never carry over.
func outfit_loadout(items: Array) -> Array[String]:
	var claimed: Variant = _group_slots(items)
	var result: Array[String] = []
	if claimed == null:
		return result
	for id: String in defaults:
		if not _slots(id).any(func(slot: String) -> bool: return claimed.has(slot)):
			result.append(id)
	result.append_array(items)
	return result

func equip_outfit(items: Array) -> bool:
	if _group_slots(items) == null:
		return false
	var desired := outfit_loadout(items)
	if desired != equipped:
		equipped = desired
		changed.emit()
	return true

func equip_group(items: Array, allow_replace := false) -> bool:
	if _group_slots(items) == null:
		return false
	var replaced := group_conflicts(items)
	if not replaced.is_empty() and not allow_replace:
		return false
	var old := equipped.duplicate()
	for other: String in replaced:
		equipped.erase(other)
	for id: String in items:
		if id not in equipped:
			equipped.append(id)
	if old != equipped:
		changed.emit()
	return true

func remove(slot: String) -> void:
	var id := owner_of(slot)
	if id.is_empty():
		return
	equipped.erase(id)
	changed.emit()

## Missing equipment data (older shape) starts from base underwear.
## An explicit empty array is preserved as deliberately unequipped.
func restore(saves: Variant) -> void:
	var incoming: Array = saves if saves is Array else defaults
	equipped.clear()
	for id: Variant in incoming:
		if id is String and _mapped(id) and id not in equipped and conflicts(id).is_empty():
			equipped.append(id)
	changed.emit()

func _layer_depth(id: String) -> int:
	var depth := 0
	for slot: String in _slots(id):
		depth = maxi(depth, int(SLOT_DEPTH.get(slot, 20)))
	return depth

func hidden_by() -> Dictionary:
	var sorted := equipped.duplicate()
	sorted.sort_custom(func(a: String, b: String) -> bool:
		var la := _layer_depth(a)
		var lb := _layer_depth(b)
		if la != lb:
			return la > lb
		var pa := int(entry(a).get("priority", 0))
		var pb := int(entry(b).get("priority", 0))
		return pa > pb if pa != pb else a < b)
	var hidden := {}
	var resolved := {}
	for id: String in sorted:
		if hidden.has(id):
			continue
		resolved[id] = true
		var outer := entry(id)
		var anchor: String = outer.get("requires_visible", "")
		if anchor != "" and (anchor not in equipped or hidden.has(anchor)):
			hidden[id] = anchor
			continue
		var targets: Array = outer.get("hide_items", []).duplicate()
		for slot: String in outer.get("hides", []):
			targets.append(owner_of(slot))
		for occupied: String in _slots(id):
			for slot: String in DEFAULT_OPAQUE_COVER.get(occupied, []):
				var owner := owner_of(slot)
				if slot not in outer.get("reveals_slots", []) and owner not in outer.get("reveals_items", []):
					targets.append(owner)
		# Covered slots need an approved fit to draw under this outer item.
		# A mapped fit may be a dedicated scene or a verified native deformation.
		for slot: String in outer.get("covers_slots", []):
			var target := owner_of(slot)
			if target != "" and target not in outer.get("keeps_visible", []) and not entry(target).get("layered_scenes", {}).has(id):
				targets.append(target)
		for target: String in targets:
			if target in equipped and not resolved.has(target) and not hidden.has(target):
				hidden[target] = id
	# A slot can be compatible while the meshes are not. Keep the visible
	# inner garment; stow only the incompatible outer item. A purpose-made
	# layered scene for this exact pair takes precedence.
	for id: String in sorted:
		if hidden.has(id):
			continue
		var item := entry(id)
		for blocker: String in item.get("fit_excludes", []):
			if blocker not in equipped or hidden.has(blocker) or _layer_depth(id) <= _layer_depth(blocker):
				continue
			if item.get("layered_scenes", {}).has(blocker) or entry(blocker).get("layered_scenes", {}).has(id):
				continue
			hidden[id] = blocker
			break
	# Dependencies also apply when a fitted anchor was stowed in this pass.
	for id: String in sorted:
		if hidden.has(id):
			continue
		var anchor: String = entry(id).get("requires_visible", "")
		if anchor != "" and hidden.has(anchor):
			hidden[id] = anchor
	return hidden

func slot_status(slot: String, hidden: Dictionary) -> String:
	var id := owner_of(slot)
	if id.is_empty():
		return "Empty"
	var title: String = entry(id).name
	if hidden.has(id):
		var reason: String = hidden[id]
		if entry(id).get("requires_visible", "") == reason:
			return "Needs: " + str(entry(reason).name)
		if reason in entry(id).get("fit_excludes", []):
			return "No fit over: " + str(entry(reason).name)
		return "Hidden by: " + str(entry(reason).name)
	if _slots(id)[0] != slot:
		return "Occupied by: " + title
	return title

func legacy_profile() -> Dictionary:
	var result := {}
	for channel: String in PSXFemaleBody.CLOTHING:
		result[channel] = 0
	var hidden := hidden_by()
	for id: String in equipped:
		if not hidden.has(id) and scene_for(id, hidden) == null:
			result.merge(entry(id).get("render", {}), true)
	return result

## Prefer an explicitly fitted scene when its partner is visible. It renders
## independently instead of sharing either item's old single-mesh channel.
func scene_for(id: String, hidden: Dictionary) -> PackedScene:
	var data := entry(id)
	var variants: Dictionary = data.get("layered_scenes", {})
	for partner: String in variants:
		if partner in equipped and not hidden.has(partner):
			return variants[partner] as PackedScene
	return data.get("scene") as PackedScene

func visible_scene_items() -> Dictionary:
	var result := {}
	var hidden := hidden_by()
	for id: String in equipped:
		if not hidden.has(id):
			var packed := scene_for(id, hidden)
			if packed != null:
				result[id] = packed
	return result
