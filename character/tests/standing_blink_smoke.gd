extends SceneTree

var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, detail: String) -> void:
	if not ok:
		failures += 1
		push_error(detail)

func _check_creator(scene: String, is_male: bool) -> void:
	var editor := (load(scene) as PackedScene).instantiate()
	root.add_child(editor)
	var body: PSXFemaleBody = editor.stage.body
	var mat: ShaderMaterial = body._material
	check(mat.shader != PSXFemaleBody.MATERIAL, "Editor uses a derived face material")
	check(mat.shader.code.count("base=studio_paint_eye(") == 2
		and mat.shader.code.count("(studio_shift_eye(pixel") == 2, "Both eye atlases use eyelid painting")
	check((mat.get_shader_parameter("male_model") == true) == is_male, "Correct face material inputs")
	body.set_parameter("pose", 0)
	check(is_zero_approx(body._standing_blink.blink), "A-pose begins open")
	body._standing_blink._rng.seed = 23
	editor.poses[1].pressed.emit()
	check(body.get_profile().pose == 1, "Standing Idle button enables blink")
	var peaks: Array[int] = []
	var above := false
	for tick: int in range(2400):
		body._physics_process(1.0 / 120.0)
		var value := float(mat.get_shader_parameter("studio_blink"))
		if value > .95 and not above:
			peaks.append(tick)
		above = value > .95
	check(peaks.size() >= 3 and peaks[0] >= 150 and peaks[0] <= 600, "Both models blink after the Mech Game initial delay")
	if peaks.size() >= 3:
		check((peaks[1] - peaks[0]) != (peaks[2] - peaks[1]), "Blink intervals vary")
	body._standing_blink._wait = 0.001
	body._physics_process(.06)
	check(float(mat.get_shader_parameter("studio_blink")) > .75, "Standing eyelid closes on the real shader parameter")
	body.set_parameter("eye_shape", 7)
	body.set_parameter("brow_style", 2)
	body.set_parameter("eye_color", 1)
	check(int(mat.get_shader_parameter("eye_shape")) == 7 and int(mat.get_shader_parameter("brow_style")) == 2,
		"Eye and brow selectors still drive independent shader inputs")
	editor.poses[0].pressed.emit()
	check(is_zero_approx(float(mat.get_shader_parameter("studio_blink"))), "Switching to A-pose immediately reopens the eyes")
	for tick: int in range(300):
		body._physics_process(.04)
	check(is_zero_approx(float(mat.get_shader_parameter("studio_blink"))), "A-pose never blinks")
	check(not body.get_profile().has("studio_blink"), "Blink phase is not serialized")
	editor.free()

func _run() -> void:
	_check_creator("res://character/studio/creator.tscn", false)
	_check_creator("res://character/studio/male_creator.tscn", true)
	var plain := (load("res://character/female_body.tscn") as PackedScene).instantiate() as PSXFemaleBody
	root.add_child(plain)
	check(plain._material.shader == PSXFemaleBody.MATERIAL and plain._standing_blink == null,
		"Shared body scene keeps its original shader unless an editor opts in")
	plain.free()
	if failures == 0:
		print("Standing blink checks passed.")
	quit(1 if failures else 0)
