extends SceneTree

const STUDIO := preload("res://character/studio/creator.tscn")
const FILES := preload("res://character/studio/shape_files.gd")
var failures := 0

func check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)

func weight(skin: MeshInstance3D, key: String) -> float:
	return skin.get_blend_shape_value(skin.find_blend_shape_by_name(key))

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var studio := STUDIO.instantiate()
	root.add_child(studio)
	var body: PSXFemaleBody = studio.stage.body
	var skin: MeshInstance3D = body.get_node("Geometry/FemaleBody")
	var slider: HSlider = studio.sliders.bust
	check(ProjectSettings.get_setting("application/config/version") == "1.1.7", "Project version")
	check(slider.min_value == -100 and slider.max_value == 100 and slider.value == 0, "Fresh UI range and neutral")
	body.set_clothes("Jacket outfit")
	var top: Node3D = body.equipped_meshes.top_over
	var shell: MeshInstance3D = top.find_children("*","MeshInstance3D",true,false)[0]
	for value in [-100,100]:
		slider.value = value
		var key := "BustPlus" if value>0 else "BustMinus"
		check(is_equal_approx(weight(skin,key),1.0) and is_equal_approx(weight(shell,key),1.0),"Body and jacket follow the Bust endpoint")
	body.set_parameter("bust",1.1)
	check(is_equal_approx(body.get_profile().bust,1.0), "Programmatic high values clamp")
	body.set_parameter("bust",-1.1)
	check(is_equal_approx(body.get_profile().bust,-1.0), "Programmatic low values clamp")
	check(not body.edit_slider_setting("bust","max","101") and not body.edit_slider_setting("bust","min","-101"), "Slider settings cannot exceed the new hard limits")
	check(body.edit_slider_setting("bust","min","-40") and slider.min_value == -40, "Narrower custom ranges still work")
	body.reset_profile()
	check(slider.min_value == -100 and slider.max_value == 100, "Reset preserves the existing Bust range")
	check(studio.sliders.butt.min_value == -100 and studio.sliders.butt.max_value == 50,"Original Butt range")
	var files := FILES.new()
	files.body = body
	root.add_child(files)
	var path := "user://release-v15-%d.json" % OS.get_process_id()
	var old := body.get_profile()
	old.slider_settings.bounds.bust = [-100,25]
	old.slider_settings.erase("bust_range_version")
	old.bust = -0.8
	old.waist = -0.1
	var file := FileAccess.open(path,FileAccess.WRITE)
	file.store_string(JSON.stringify(old))
	file.close()
	check(files.open_shape(path) == OK, "Older shape remains readable")
	check(slider.min_value == -100 and slider.max_value == 100 and slider.value == -80, "Old default bounds migrate and the old value is preserved")
	check(is_equal_approx(body.get_profile().waist,-0.1),"Unrelated saved controls are retained")
	# The directly preceding default also expands, but bespoke limits do not.
	for range_case: Array in [[[-50,50],[-100,100],false],[[-35,62],[-35,62],false],[[-50,50],[-50,50],true]]:
		var fixture := body.get_profile()
		fixture.slider_settings.bounds.bust = range_case[0]
		if not range_case[2]:
			fixture.slider_settings.erase("bust_range_version")
		fixture.bust = 0.3
		file = FileAccess.open(path,FileAccess.WRITE)
		file.store_string(JSON.stringify(fixture))
		file.close()
		check(files.open_shape(path) == OK, "Saved bounds load")
		check(body.rules.bounds.bust == range_case[1] and slider.value == 30, "Only old default bounds expand")
	body.reset_profile()
	body.set_parameter("bust", -0.8)
	check(files.save_shape(path) == OK, "Save a 1.1.7 shape")
	body.reset_profile()
	check(files.open_shape(path) == OK and slider.value == -80, "1.1.7 shape round-trips")
	DirAccess.remove_absolute(path)
	files.free()
	studio.free()
	if failures == 0:
		print("1.1.7 version, Bust endpoints, garment weights and legacy shape compatibility passed.")
	quit(1 if failures else 0)
