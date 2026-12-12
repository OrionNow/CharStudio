extends SceneTree

const STUDIO := preload("res://character/studio/creator.tscn")
var failures: int = 0

func _initialize() -> void:
	call_deferred("_run")

func check(value: bool, message: String) -> void:
	if not value:
		failures+=1
		push_error(message)

func _run() -> void:
	var studio := STUDIO.instantiate()
	root.add_child(studio)
	var player: PSXFemaleBody = studio.stage.body
	var hair: MeshInstance3D = player.get_node("Geometry/Hair10")
	check(not hair.visible,"Hair10 is opt-in")
	check(studio.styles.size()==11 and studio.styles[10].text=="Straight Fringe","Hair10 has a named button")
	studio.styles[10].pressed.emit()
	check(hair.visible and int(player.get_profile().hair_style)==10,"Button selects Hair10")
	player.set_parameter("hair_color",-1)
	check(player.hair_index()==3,"New style's Auto dye uses charcoal")
	player.set_parameter("hair_color",5)
	check(player.hair_index()==5,"Explicit dye can override Auto")
	player.set_clothes("Charcoal armor")
	var slots := {"top_under":5,"top_over":12,"bottom_under":4,"bottom_over":8,"feet_over":9}
	for slot: String in slots:
		check(int(player.get_profile()[slot])==slots[slot],"Charcoal selected "+slot)
		check(player.equipped_meshes.has(slot),"Charcoal bound "+slot)
		if not player.equipped_meshes.has(slot): continue
		var garment: Node3D=player.equipped_meshes[slot]
		var meshes:=garment.find_children("*","MeshInstance3D",true,false)
		if garment is MeshInstance3D: meshes.append(garment)
		check(not meshes.is_empty(),"Imported meshes exist in "+slot)
		for node: MeshInstance3D in meshes:
			check(node.get_active_material(0)!=null,"Embeds material: "+slot)
			check(node.find_blend_shape_by_name("HeightPlus")>=0,"Height carrier: "+slot)
	check(hair.visible and player.hair_index()==5,"Outfit preserves the existing hair and dye")
	for values: Dictionary in [{"pose":0,"height_cm":150,"bust":-0.5,"hips":-0.4,"thighs":-0.4,"arm_thickness":-0.5},
		{"pose":1,"height_cm":175,"bust":0.5,"hips":0.6,"thighs":0.6,"arm_thickness":0.6}]:
		player.apply_profile(values)
		check(player.get_profile().pose==values.pose,"Pose responds")
		check(is_equal_approx(float(player.get_profile().height_cm),float(values.height_cm)),"Height responds")
		check(is_equal_approx(float(player.get_profile().bust),float(values.bust)),"Bust endpoints retained")
		for slot: String in slots: check(player.equipped_meshes.has(slot),"Garment stays attached when sliders change: "+slot)
	player.apply_profile({"top_over":0,"bottom_over":0})
	check(player.equipped_meshes.has("top_under") and player.equipped_meshes.has("bottom_under"),"Both base layers can be worn without plates")
	check(not player.equipped_meshes.has("top_over") and not player.equipped_meshes.has("bottom_over"),"Both plate assemblies can be removed")
	for key: String in ["HeightPlus","HeightMinus","CapFit","VisorFit","ArmorFit"]:
		check(hair.find_blend_shape_by_name(key)>=0,"Hair10 fit: "+key)
	player.set_clothes("Casual hoodie")
	check(int(player.get_profile().top_over)==7 and int(player.get_profile().bottom_under)==3,"Existing wardrobe stays intact")
	check(hair.visible and player.hair_index()==5,"Older outfits likewise keep current hair and dye")
	studio.free()
	if failures==0: print("Charcoal armor, removable layers, Hair10 dye, both poses, slider extremes and prior outfit passed.")
	quit(1 if failures else 0)
