extends SceneTree
## First exhaustive mix-and-match pass: every pair of catalogue items per body.
## GPU appearance and geometric penetration are deliberately not inferred from this test.
## Run: godot --headless --path . --script res://character/tests/wardrobe_mix_smoke.gd
## Optional JSON for the mesh audit: append -- --export /tmp/wardrobe-pairs.json.

const Equipment := preload("res://character/studio/equipment.gd")
var errors := 0
var export_path := ""
var audit_triples := false
var report := {}

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	audit_triples = "--triples" in args
	var exp := args.find("--export")
	if exp >= 0 and exp + 1 < args.size():
		export_path = args[exp+1]
	call_deferred("_run")

func check(ok: bool, why: String) -> void:
	if not ok:
		errors += 1
		if errors < 35:
			push_error(why)

func _run() -> void:
	for base: String in ["female", "male"]:
		await _run_base(base)
	if not export_path.is_empty():
		var f := FileAccess.open(export_path, FileAccess.WRITE)
		if f:
			f.store_string(JSON.stringify(report))
			f.close()
		else:
			errors += 1
	quit(1 if errors else 0)

func _run_base(base: String) -> void:
	var studio := (load("res://character/studio/%s.tscn" % ("male_creator" if base == "male" else "creator")) as PackedScene).instantiate()
	root.add_child(studio)
	await process_frame
	var source: Equipment = studio.equipment
	var body: PSXFemaleBody = studio.stage.body
	var eq := Equipment.new()
	eq.catalog = source.catalog
	eq.defaults = source.defaults
	var ids := eq.catalog.keys().filter(func(id: String) -> bool: return not eq.entry(id).slots.is_empty())
	ids.sort()
	var mapped := {}
	for id: String in ids:
		var entry := eq.entry(id)
		var path := ""
		var variants := {}
		if entry.get("scene") is PackedScene:
			path = entry.scene.resource_path
		for partner: String in entry.get("layered_scenes", {}):
			variants[partner] = entry.layered_scenes[partner].resource_path
		if path.is_empty():
			for ch: String in entry.get("render", {}):
				var i: int = entry.render[ch]
				path = body._wardrobe_path(ch, i)
				var meshes: Array = body.garments().get(ch, [])
				if path.is_empty() and i < meshes.size() and meshes[i] != null:
					path = meshes[i].resource_path
		mapped[id] = {"slots":entry.slots, "title":entry.name,"path":path,"fits":variants}
	var legal := 0
	var rejected := 0
	var hidden_pairs := 0
	var active_pairs := []
	# Canonical pairs, both orders for rule checks. A legal hidden item is
	# retained in its slot, not counted as two visible meshes.
	for i in range(ids.size()):
		var a: String = ids[i]
		for j in range(i+1, ids.size()):
			var b: String = ids[j]
			var slots_a: Array = eq.entry(a).slots
			var overlap := slots_a.any(func(s: String) -> bool: return s in eq.entry(b).slots)
			var label := "%s / %s" % [a,b]
			eq.restore([])
			if overlap:
				rejected += 1
				check(not eq.equip_group([a,b]), label + " accepted two owners for a slot")
				continue
			legal += 1
			if not eq.equip_group([a,b]):
				check(false, label + " wrongly rejected valid pair")
				continue
			var hide := eq.hidden_by()
			var profile := eq.legacy_profile()
			eq.restore([])
			check(eq.equip_group([b,a]), label + " depends on equip order")
			check(eq.hidden_by() == hide and eq.legacy_profile() == profile, label + " visibility depends on equip order")
			for id: String in [a,b]:
				for slot: String in eq.entry(id).slots:
					check(eq.owner_of(slot) == id, label + " lost a slot owner")
			if not hide.is_empty():
				hidden_pairs += 1
				continue
			var render_channels := {}
			for id: String in [a,b]:
				if eq.scene_for(id, hide) != null:
					continue
				for channel: String in eq.entry(id).get("render", {}):
					check(not render_channels.has(channel), label + " silently shares legacy channel " + channel)
					render_channels[channel] = id
			active_pairs.append([a,b])
	# Test authored blockers and the automatic return of the same equipment.
	for id: String in ids:
		var item := eq.entry(id)
		for blocker: String in item.get("fit_excludes", []):
			eq.restore([])
			check(eq.equip_group([id,blocker]), id + " retains both selections")
			check(eq.hidden_by().get(id) == blocker and not eq.hidden_by().has(blocker),
				id + " stows without removing the underlying garment")
			check(eq.slot_status(item.slots[0], eq.hidden_by()).begins_with("No fit over: "),
				id + " explains why it is stowed")
			eq.remove(eq.entry(blocker).slots[0])
			check(eq.owner_of(item.slots[0]) == id and not eq.hidden_by().has(id),
				id + " automatically returns after removing the blocking garment")
			source.restore([])
			check(source.equip_group([id,blocker]) and not studio.equipment_meshes.has(id),
				id + " does not render incompatible armor in the creator")
			check(studio.inventory.rows[item.slots[0]].text.ends_with("No fit"),
				id + " surfaces no-fit status in the inventory")
			source.remove(eq.entry(blocker).slots[0])
			check(studio.equipment_meshes.has(id), id + " remounts in the live creator")
	var red_prefix := "current/red_lens_armor/" + base + "/"
	eq.restore([])
	check(eq.equip_group([red_prefix+"chest_armor", red_prefix+"legs", red_prefix+"top", red_prefix+"bottom"])
		and eq.hidden_by().is_empty(), base + " original Red-Lens pair is not stowed")
	var triples := _triples(eq, ids) if audit_triples else 0
	if audit_triples:
		print("%s: %d legal 3-item selections verified for occupancy and order-independent visibility." % [base, triples])
	report[base] = {"legal_triples_checked":triples, "entries":mapped, "visible_pairs":active_pairs, "legal":legal,
		"same_slot_rejected":rejected,"hidden_by_rules":hidden_pairs}
	print("%s: %d legal pairs (%d deliberately hidden), %d slot conflicts rejected" %
		[base, legal, hidden_pairs, rejected])
	studio.queue_free()
	await process_frame


func _triples(eq: Equipment, ids: Array) -> int:
	var masks := PackedInt64Array()
	for id: String in ids:
		var mask := 0
		for slot: String in eq.entry(id).slots:
			mask |= 1 << Equipment.SLOTS.find(slot)
		masks.append(mask)
	var count := 0
	for i in range(ids.size()):
		for j in range(i+1, ids.size()):
			if masks[i] & masks[j]:
				continue
			var oc := masks[i] | masks[j]
			for k in range(j+1, ids.size()):
				if oc & masks[k]:
					continue
				var selected: Array[String] = [ids[i], ids[j], ids[k]]
				eq.equipped = selected
				var forward := eq.hidden_by()
				var profile := eq.legacy_profile()
				var reverse: Array[String] = [ids[k], ids[j], ids[i]]
				eq.equipped = reverse
				check(eq.hidden_by() == forward and eq.legacy_profile() == profile, str(selected) + " order-dependent")
				count += 1
	return count
