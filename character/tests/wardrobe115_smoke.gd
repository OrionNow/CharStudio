extends SceneTree

const FEMALE := preload("res://character/studio/creator.tscn")
const MALE := preload("res://character/studio/male_creator.tscn")
var errors: int = 0

func _initialize() -> void:
	call_deferred("_run")

func check(condition: bool, message: String) -> void:
	if not condition:
		errors += 1
		push_error(message)

func _run() -> void:
	var editor := FEMALE.instantiate()
	root.add_child(editor)
	var body: PSXFemaleBody = editor.stage.body
	var presets := {
		"Casual hoodie": {"top_over":7,"top_under":4,"bottom_over":4,"bottom_under":3,"feet_over":4,"feet_under":3},
		"Maid uniform": {"head_over":2,"top_over":8,"feet_over":5,"feet_under":4},
		"Sleeveless tactical":{"top_over":9,"bottom_over":5,"feet_over":6},
		"Armored patrol":{"head_over":3,"top_over":10,"bottom_over":6,"feet_over":7},
		"Cropped jacket & cargos":{"top_under":6,"top_over":11,"bottom_over":7,"feet_over":8}
	}
	for preset: String in presets:
		body.set_clothes(preset)
		check(body.get_profile().pose==1,"Outfit retains pose")
		for slot: String in presets[preset]:
			var expected: int=presets[preset][slot]
			check(body.get_profile()[slot]==expected,preset+" slot "+slot)
			check(body.equipped_meshes.has(slot),preset+" bound "+slot)
			if not body.equipped_meshes.has(slot): continue
			var piece: Node3D=body.equipped_meshes[slot]
			check(int(piece.get_meta("item"))==expected,preset+" item "+slot)
			var parts:=piece.find_children("*","MeshInstance3D",true,false)
			if piece is MeshInstance3D: parts.append(piece)
			for part: MeshInstance3D in parts:
				check(part.get_active_material(0)!=null,slot+" atlas material")
		for height: float in [153.0,175.0]:
			body.apply_profile({"height_cm":height,"bust":0.5,"hips":0.6,"thighs":0.6})
			check(is_equal_approx(float(body.get_profile().height_cm),height),"Height remains usable with "+preset)
		# Selecting an outfit never swaps the independent hairstyle.
		check(int(body.get_profile().hair_style)==1,"Outfit did not change hair")
	body.set_clothes("Casual hoodie")
	check(not (body.equipped_meshes.top_under as Node3D).visible,"Bra stays selected under opaque hoodie")
	body.apply_profile({"top_over":0,"bottom_over":0})
	for slot: String in ["top_under","bottom_under","feet_under"]:
		check(body.equipped_meshes.has(slot),"Casual standalone slot "+slot)
	check((body.equipped_meshes.top_under as Node3D).visible,"Bra becomes visible without outer layer")
	body.set_parameter("top_under",1)
	body.set_parameter("bottom_under",1)
	check(not body.equipped_meshes.has("top_under") and not body.equipped_meshes.has("bottom_under"),"Legacy under layers remove custom meshes")
	for i: int in range(5,10):
		body.set_parameter("hair_style",float(i))
		check(int(body.get_profile().hair_style)==i,"Hair value %d"%i)
		var mesh: MeshInstance3D=body.get_node("Geometry/Hair"+str(i))
		check(mesh.visible,"Hair mesh %d"%i)
		for morph in ["CapFit","VisorFit","ArmorFit","HeightPlus","HeightMinus"]:
			check(mesh.find_blend_shape_by_name(morph)>=0,"Hair %d has %s"%[i,morph])
		body.set_clothes("Armored patrol")
		var id:=mesh.find_blend_shape_by_name("ArmorFit")
		check(id>=0 and is_equal_approx(mesh.get_blend_shape_value(id),1.0),"Costume helmet fit")
		body.set_clothes("Athletic base")
		check(id>=0 and is_zero_approx(mesh.get_blend_shape_value(id)),"Helmet fit resets")
		check(int(body.get_profile().hair_style)==i,"Hair remains independent")
	editor.free()
	var male := MALE.instantiate()
	root.add_child(male)
	var m: PSXFemaleBody=male.stage.body
	m.set_clothes("Service uniform")
	check(m.equipped_meshes.has("top_over") and not m.clothing_sets().has("Casual hoodie"),"Male service uniform unchanged")
	male.free()
	if errors==0:
		print("Five preset sets and all 20 pieces, separate casual underlayers, female hair growth, height, helmet and male wardrobe passed.")
	quit(1 if errors else 0)
