extends SceneTree

var failures := 0
const TITLE := "Cloaked Operator"
const SLOTS := ["helmet", "cloak", "chest_armor", "top", "bottom", "waist", "legs", "hands", "shoes"]

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func _mesh(node: Node) -> MeshInstance3D:
	return node if node is MeshInstance3D else node.find_children("*", "MeshInstance3D", true, false).front()

func _run() -> void:
	for base in ["female", "male"]:
		await _check_model(base)
	if failures == 0:
		print("Cloaked Operator checks passed on both bases.")
	quit(1 if failures else 0)

func _check_model(base: String) -> void:
	var male: bool = base == "male"
	var scene := "res://character/studio/male_creator.tscn" if male else "res://character/studio/creator.tscn"
	var editor := (load(scene) as PackedScene).instantiate()
	root.add_child(editor)
	await process_frame
	var body: PSXFemaleBody = editor.stage.body
	body.set_parameter("hair_style", 2)
	check(body._hair_nodes.any(func(n: Node3D) -> bool: return n.visible), base + ": shows selected hair before equipping")
	var eq = editor.equipment
	var inv = editor.inventory
	editor.inventory_button.button_pressed = true
	var presets: Dictionary = eq.outfits_for("current")
	if not presets.has(TITLE) or not inv.tile_state.has("outfit/" + TITLE):
		check(false, base + ": current outfit appears in the real inventory")
		editor.queue_free()
		await process_frame
		return
	check(eq.outfits_for("legacy").has(TITLE) == false, base + ": operator is not Legacy")
	inv.tile_state["outfit/" + TITLE].button.pressed.emit()
	await process_frame
	check(editor.equipment_meshes.size() == SLOTS.size(), base + ": all nine fitted pieces attach")
	for slot: String in SLOTS:
		var id := "current/cloaked_operator/%s/%s" % [base,slot]
		check(eq.owner_of(slot) == id and eq.items_for(slot, "current").has(id), base + ": " + slot + " mapped independently")
		if not editor.equipment_meshes.has(id):
			continue
		var mesh := _mesh(editor.equipment_meshes[id])
		var high := mesh.find_blend_shape_by_name("HeightPlus")
		var low := mesh.find_blend_shape_by_name("HeightMinus")
		check(high >= 0 and low >= 0, base + ": " + slot + " supplies height fitting")
		if high >= 0 and low >= 0:
			body.apply_profile({"height_cm":190 if male else 175, "pose":0, "hips":.35, "shoulder_width":.30, "arm_thickness":.20})
			check(mesh.get_blend_shape_value(high) > 0, base + ": taller A-pose reaches " + slot)
			body.apply_profile({"height_cm":160 if male else 150, "pose":1, "hips":-.35, "shoulder_width":-.25, "arm_thickness":-.20})
			check(mesh.get_blend_shape_value(low) > 0, base + ": shorter Standing Idle reaches " + slot)
	check(eq.hair_covered() and not body._hair_nodes.any(func(n: Node3D) -> bool: return n.visible),
		base + ": closed helmet hides the selected hairstyle")
	body.set_parameter("hair_style", 1)
	check(not body._hair_nodes.any(func(n: Node3D) -> bool: return n.visible), base + ": helmet keeps new style covered")
	if not male:
		var glasses := "legacy/female/head_under/2"
		check(eq.equip(glasses) and eq.hidden_by().has(glasses) and body.get_profile().head_under == 0,
			"Female: fitted helmet hides lab glasses without replacing them")
	eq.remove("helmet")
	check(body.get_profile().hair_style == 1 and body._hair_nodes.any(func(n: Node3D) -> bool: return n.visible),
		base + ": removing the helmet restores the selected hair")
	if not male:
		check(body.get_profile().head_under == 2, "Female: glasses return when the helmet comes off")
	eq.remove("cloak")
	check("current/cloaked_operator/%s/top" % base in editor.equipment_meshes
		and "current/cloaked_operator/%s/chest_armor" % base in editor.equipment_meshes,
		base + ": removing the cloak keeps the rig and shirt")
	var path := "user://operator_%s_check.json" % base
	var ids: Array = eq.equipped.duplicate()
	check(editor.files.save_shape(path) == OK, base + ": current IDs save")
	eq.equip_outfit([])
	check(editor.equipment_meshes.is_empty(), base + ": Nothing clears the new pieces")
	check(editor.files.open_shape(path) == OK and eq.equipped == ids, base + ": outfit restores from save")
	DirAccess.remove_absolute(path)
	editor.queue_free()
	await process_frame
