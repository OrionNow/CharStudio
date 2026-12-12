extends SceneTree

const FEMALE := preload("res://character/studio/creator.tscn")
const MALE := preload("res://character/studio/male_creator.tscn")
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func require(ok: bool, note: String) -> void:
	if not ok:
		failures+=1
		push_error(note)

func _run() -> void:
	var creator := FEMALE.instantiate()
	root.add_child(creator)
	var body: PSXFemaleBody = creator.stage.body
	var clothes := {
		"Mechanic":{"top_over":"mechanic_coveralls","feet_over":"mechanic_boots"},
		"Laboratory":{"top_over":"lab_coat","bottom_over":"lab_dress","head_under":"lab_glasses"},
		"Parade officer":{"top_over":"parade_tunic","feet_over":"parade_boots","head_over":"parade_cap"},
		"Field fatigues":{"top_over":"fatigues_top","bottom_over":"fatigues_pants","feet_over":"fatigues_boots"},
		"Field medic":{"top_over":"medic_top","bottom_over":"medic_shorts","feet_over":"medic_boots"}
	}
	var shape := [
		{"height_cm":150,"pose":0,"bust":-0.5,"hips":-0.4,"thighs":-0.4,"arm_thickness":-0.5},
		{"height_cm":175,"pose":1,"bust":0.5,"hips":0.6,"thighs":0.62,"arm_thickness":0.5}
	]
	body.set_parameter("hair_style",10)
	for title: String in clothes:
		body.set_clothes(title)
		require(body.get_profile().hair_style==10,"Outfit keeps the current hairstyle")
		if title in ["Parade officer","Field medic"]:
			require(body.get_profile().feet_under==1,title+" keeps the in-game thigh-highs")
		if title=="Parade officer":
			require(body.get_profile().bottom_over==0,"Parade does not replace the stockings with trousers")
			var hair: MeshInstance3D=body.get_node("Geometry/Hair10")
			require(is_equal_approx(hair.get_blend_shape_value(hair.find_blend_shape_by_name("CapFit")),1.0),"Parade cap morph fits unchanged hair")
		if title=="Mechanic":
			require(body.get_profile().bottom_over==1 and not body.equipped_meshes.has("bottom_over"),"Full coveralls occupy the paired lower selection without a second shell")
		for update: Dictionary in shape:
			body.apply_profile(update)
			require(body.get_profile().height_cm==update.height_cm and body.get_profile().bust==update.bust,"Existing sliders stay available")
			for slot: String in clothes[title]:
				require(body.equipped_meshes.has(slot),title+" equips "+slot)
				if not body.equipped_meshes.has(slot):continue
				var gear: Node3D=body.equipped_meshes[slot]
				var piece_name: String=clothes[title][slot]
				var restored := {"lab_coat":"lab", "medic_top":"coat"}
				var stem: String=restored.get(piece_name,"w115_classic_"+piece_name)
				require(gear.scene_file_path.ends_with("/"+stem+".gltf"),title+" selects correct outer geometry or retained revised asset")
				var pieces:=gear.find_children("*","MeshInstance3D",true,false)
				if gear is MeshInstance3D:pieces.append(gear)
				for part: MeshInstance3D in pieces:
					require(part.get_active_material(0)!=null,title+" material is ready")
					# Stature-driven hair/accessories and wearables retain imports.
					var label: String="HeightMinus" if update.height_cm<168 else "HeightPlus"
					var idx := part.find_blend_shape_by_name(label)
					require(idx>=0 and part.get_blend_shape_value(idx)>0,title+" tracks changed stature")
	body.set_clothes("Laboratory")
	body.set_parameter("top_over",0)
	require(body.equipped_meshes.has("bottom_over") and body.equipped_meshes.has("head_under"),"Lab dress and glasses remain selectable without lab coat")
	creator.free()
	var male := MALE.instantiate()
	root.add_child(male)
	var b: PSXFemaleBody=male.stage.body
	b.set_clothes("Parade officer")
	require(b.get_profile().head_over==2 and b.equipped_meshes.has("top_over"),"Male parade still uses its original route")
	male.free()
	if failures==0:print("Five classic presets, thigh-highs, separate lab layers, glasses, headgear and both poses passed.")
	quit(1 if failures else 0)
