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
	check(ProjectSettings.get_setting("application/config/version") == "1.1.6", "Project version")
	check(slider.min_value == -50 and slider.max_value == 50 and slider.value == 0, "Fresh UI range and neutral")
	body.set_clothes("Jacket outfit")
	var top: Node3D = body.equipped_meshes.top_over
	var shell: MeshInstance3D = top.find_children("*","MeshInstance3D",true,false)[0]
	for value in [-50,50]:
		slider.value = value
		var key := "BustPlus" if value>0 else "BustMinus"
		check(is_equal_approx(weight(skin,key),0.5) and is_equal_approx(weight(shell,key),0.5),"Body and jacket follow the Bust endpoint")
	body.set_parameter("bust",0.9)
	check(is_equal_approx(body.get_profile().bust,0.5), "Programmatic high values clamp")
	body.set_parameter("bust",-0.9)
	check(is_equal_approx(body.get_profile().bust,-0.5), "Programmatic low values clamp")
	check(not body.edit_slider_setting("bust","max","51") and not body.edit_slider_setting("bust","min","-51"), "Slider settings cannot exceed the new hard limits")
	check(body.edit_slider_setting("bust","min","-40") and slider.min_value == -40, "Narrower custom ranges still work")
	body.reset_profile()
	check(slider.min_value == -50 and slider.max_value == 50, "Reset preserves the existing Bust range")
	check(studio.sliders.butt.min_value == -100 and studio.sliders.butt.max_value == 50,"Original Butt range")
	var files := FILES.new()
	files.body = body
	root.add_child(files)
	var path := "user://release-v15-%d.json" % OS.get_process_id()
	var old := body.get_profile()
	old.slider_settings.bounds.bust = [-100,25]
	old.bust = -0.8
	old.waist = -0.1
	var file := FileAccess.open(path,FileAccess.WRITE)
	file.store_string(JSON.stringify(old))
	file.close()
	check(files.open_shape(path) == OK, "Older shape remains readable")
	check(slider.min_value == -50 and slider.max_value == 50 and slider.value == -50, "Old default bounds migrate and the old value clamps")
	check(is_equal_approx(body.get_profile().waist,-0.1),"Unrelated saved controls are retained")
	check(files.save_shape(path) == OK, "Save a 1.1.6 shape")
	body.reset_profile()
	check(files.open_shape(path) == OK and slider.value == -50, "1.1.6 shape round-trips")
	DirAccess.remove_absolute(path)
	files.free()
	studio.free()
	if failures == 0:
		print("1.1.6 version, Bust endpoints, garment weights and legacy shape compatibility passed.")
	quit(1 if failures else 0)
