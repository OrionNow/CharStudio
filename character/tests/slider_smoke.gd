extends SceneTree
## Run after importing the project with --headless -s res://character/tests/slider_smoke.gd.
const Body = preload("res://character/female_body.gd")
const ShapeFiles = preload("res://character/studio/shape_files.gd")
var failures := PackedStringArray()

func check(condition: bool, description: String) -> void:
	if not condition:
		failures.append(description)
		push_error(description)

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var creator = load("res://character/studio/creator.tscn").instantiate()
	root.add_child(creator)
	var body: Body = creator.stage.body
	check(creator.bound_fields.size()==Body.Rules.DEFAULTS.size(),"Each slider has bounds controls")
	check(body.get_profile().motion_strength==3.0 and body.get_profile().rest_drop==1.0,"Physics defaults")
	check(body.rules.gaps==[null,null,null],"Gaps start disabled")
	body.set_parameter("shoulder_width",0.5)
	body.set_parameter("bust",1.0)
	check(body.get_profile().upper_torso==0.0,"Bust starts independent")
	check(body.edit_slider_setting("upper_torso","gap","50"),"Enable torso links")
	check(body.edit_slider_setting("hips","gap","50"),"Enable hip link")
	body.set_parameter("bust",1.0)
	check(body.get_profile().upper_torso==0.5,"Upper torso follows bust")
	body.set_parameter("rest_drop",0.0)
	check(body.get_profile().bust==1.0 and body.get_profile().rest_drop==1.25,"Mass floor keeps bust fixed")
	body.set_parameter("hips",-0.75)
	check(body.get_profile().thighs==-0.25,"Thighs follow hips at the gap")
	body.set_parameter("thighs",0.5)
	check(body.get_profile().hips==0.0,"Hips follow thighs in the opposite direction")
	check(body.edit_slider_setting("thighs","gap",""),"Clear hip/thigh gap")
	body.set_parameter("hips",-0.75)
	check(body.get_profile().thighs==0.5,"Unlinked thighs keep their value")
	body.set_parameter("upper_torso",1.0)
	check(body.get_profile().waist==0.5,"Waist follows upper torso")
	check(body.edit_slider_setting("arm_thickness","max","12"),"Edit arm maximum")
	body.set_parameter("arm_thickness",1.0)
	check(is_equal_approx(body.get_profile().arm_thickness,0.12),"Custom arm limit applies")
	check(not body.edit_slider_setting("arm_thickness","min","13"),"Reject inverted range")
	check(body.edit_slider_setting("motion_strength","min","100"),"Edit motion minimum")
	body.set_parameter("motion_strength",10.0)
	check(body.get_profile().motion_strength==10.0,"Motion reaches 1000%")
	var dialog: ShapeFiles = creator.files
	var path := "user://creator_test_%d_%d.json" % [OS.get_process_id(),Time.get_ticks_usec()]
	body.apply_profile({"top_under":2,"top_over":1,"feet_under":1,"feet_over":1})
	check(body.equipped_meshes.size()==2,"Jacket and boots attach together")
	body.set_parameter("feet_over",0)
	check(body.equipped_meshes.size()==1 and body.get_profile().feet_under==1,"Boot removal keeps stockings")
	body.set_parameter("feet_over",1)
	body.set_clothes("Field fatigues")
	check(body.equipped_meshes.size()==3 and body.get_profile().bottom_over==2,"Separate field jacket, cargo trousers and boots")
	body.set_clothes("Parade officer")
	check(body.equipped_meshes.has("head_over") and not body.equipped_meshes.has("bottom_over"),"Officer cap and tunic replace fatigues")
	body.set_parameter("head_over",0)
	creator._apply_equipment()
	var profile := body.get_profile()
	check(dialog.save_shape(path)==OK,"Save shape")
	body.reset_profile()
	check(dialog.open_shape(path)==OK,"Open shape")
	check(body.get_profile()==profile,"Saved limits, links and values round-trip")
	check(body.equipped_meshes.is_empty(),"Only mapped base underwear returns on load")
	var legacy := Body.STANDARD.duplicate()
	for slot: String in Body.CLOTHING:
		legacy.erase(slot)
	legacy.erase("upper_torso")
	legacy.erase("shoulder_width")
	legacy["motion_enabled"]=true
	legacy["leg_ratio"]=0.5
	var file := FileAccess.open(path,FileAccess.WRITE)
	if file!=null:
		file.store_string(JSON.stringify(legacy))
		file.close()
		check(dialog.open_shape(path)==OK,"Load earlier shape format")
		check(body.get_profile().upper_torso==0 and body.get_profile().leg_ratio==0.25,"Earlier limits migrate")
	else:
		check(false,"Write earlier shape fixture")
	DirAccess.remove_absolute(path)
	creator.free()
	if failures.is_empty():
		print("Character creator slider and file checks passed.")
	quit(0 if failures.is_empty() else 1)
