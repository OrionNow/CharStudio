extends SceneTree
## Checks every published item and outfit through the live creator binder.
## Geometry/visual clipping is reviewed separately from these catalogue checks.

const Equipment := preload("res://character/studio/equipment.gd")
var failures := 0
var presets_checked := 0
var items_checked := 0

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	for base: String in ["female", "male"]:
		await _verify_base(base)
	print("%d presets and %d equippable items checked across the two bodies." % [presets_checked, items_checked])
	quit(1 if failures else 0)

func _verify_base(base: String) -> void:
	var male := base == "male"
	var studio := (load("res://character/studio/%s.tscn" % ("male_creator" if male else "creator")) as PackedScene).instantiate()
	root.add_child(studio)
	await process_frame
	var eq: Equipment = studio.equipment
	var body: PSXFemaleBody = studio.stage.body
	check(eq.outfits_for("legacy").size() == body.clothing_sets().size(), base + " exposes all original Legacy presets")
	check(eq.outfits_for("current").size() == 8, base + " exposes all eight Current presets")
	var stress := [
		{"pose":0, "height_cm":160 if male else 150, "bust":-1.0, "hips":-.75, "thighs":-.25, "waist":-.5, "shoulder_width":-.5},
		{"pose":1, "height_cm":190 if male else 175, "bust":1.0, "hips":.5, "thighs":.5, "waist":1.0, "shoulder_width":.5},
		{"pose":1, "height_cm":body.neutral_height(), "bust":0.0, "hips":0.0, "thighs":0.0, "waist":0.0, "shoulder_width":0.0},
	]
	for group in ["legacy", "current"]:
		var outfits := eq.outfits_for(group)
		for title: String in outfits:
			var label := "%s %s: %s" % [base, group, title]
			var ids: Array = outfits[title].items
			check(eq.equip_outfit(ids), label + " equips without slot conflicts")
			presets_checked += 1
			for profile: Dictionary in stress:
				body.apply_profile(profile)
				var drawn := {}
				for id: String in eq.equipped:
					_verify_visible(studio, eq, id, drawn, label)
				if not male:
					check(is_equal_approx(float(body.get_profile().bust), float(profile.bust)), label + " reaches Bust endpoint")
			var path := "user://wardrobe_catalogue_check.json"
			var stored := eq.equipped.duplicate()
			check(studio.files.save_shape(path) == OK, label + " saves")
			eq.equip_outfit([])
			check(studio.files.open_shape(path) == OK and eq.equipped == stored, label + " reloads the exact item IDs")
			DirAccess.remove_absolute(path)
	for id: String in eq.catalog:
		var item := eq.entry(id)
		var slots: Array = item.slots
		if slots.is_empty():
			check(id == "legacy/female/bottom_over/1", base + ": only duplicate mechanic alias is not equippable: " + id)
			continue
		for slot: String in slots:
			check(id in eq.items_for(slot, item.category), id + " appears in its tile category")
		eq.restore([])
		check(eq.equip(id), id + " equips by itself")
		var anchor: String = item.get("requires_visible", "")
		if anchor != "":
			check(eq.hidden_by().get(id) == anchor, id + " indicates missing fitted partner")
			check(eq.equip(anchor) and not eq.hidden_by().has(id), id + " appears when its fitted partner is equipped")
		_verify_visible(studio, eq, id, {}, "Individual item")
		eq.remove(slots.back())
		check(slots.all(func(slot: String) -> bool: return eq.owner_of(slot) != id), id + " unequips from all occupied slots")
		items_checked += 1
	studio.queue_free()
	await process_frame

func _verify_visible(studio: Node, eq: Equipment, id: String, drawn: Dictionary, label: String) -> void:
	var item := eq.entry(id)
	for slot: String in item.slots:
		check(eq.owner_of(slot) == id, label + " retains ownership of " + slot)
	if eq.hidden_by().has(id):
		check(not studio.equipment_meshes.has(id), label + " hides the fitted mesh for " + id)
		return
	if eq.scene_for(id, {}) != null:
		check(studio.equipment_meshes.has(id), label + " mounts " + id)
		return
	var body: PSXFemaleBody = studio.stage.body
	var profile := body.get_profile()
	for channel: String in item.get("render", {}):
		check(not drawn.has(channel), label + " avoids a second item on render channel " + channel)
		drawn[channel] = id
		check(int(profile.get(channel, -1)) == int(item.render[channel]), label + " applies " + id + " via " + channel)
		var index: int = item.render[channel]
		var meshes: Array = body.garments().get(channel, [])
		if not body._wardrobe_path(channel, index).is_empty() or (index < meshes.size() and meshes[index] != null):
			check(body.equipped_meshes.has(channel), label + " mounts legacy mesh for " + id)
