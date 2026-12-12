extends SubViewportContainer

signal view_changed(name: String)
signal camera_updated

const BODY := preload("res://character/female_body.tscn")
var male_base := false
var editor_blink_enabled := true
const VIEWS := {"Front": 0.0, "¾": 36.0, "Side": 90.0, "Back": 180.0}

var body: PSXFemaleBody
var camera: Camera3D
var viewport_3d: SubViewport
var yaw := 0.0
var elevation := 3.5
var zoom := 1.0
var _region := 0
# Fraction of stature at the center and the zoom for each framing preset.
const FRAMES := [Vector2(.50, 1), Vector2(.888, 3.5), Vector2(.67, 1.85),
	Vector2(.29, 1.65), Vector2(.10, 3.2)]
var pan := Vector2.ZERO
static var effects := {"pixel_grid":false,"palette":false,"dither":false,"key_light":false,"rim_light":false}
var grade:=ShaderMaterial.new()
var studio_environment:Environment
var lights:Array[DirectionalLight3D]=[]

func set_effect(key:String, enabled:bool) -> void:
	effects[key]=enabled
	match key:
		"key_light":
			studio_environment.ambient_light_energy=.38 if enabled else .73
			lights[0].light_energy=1.05 if enabled else .61
			lights[0].light_color=Color("#ffdab0") if enabled else Color("#fff7f0")
		"rim_light":
			lights[1].light_energy=.92 if enabled else .28
			lights[1].light_color=Color("#9fbbff") if enabled else Color("#e2f0ef")
		_:
			grade.set_shader_parameter(key,enabled)

var _dragging := false
var _motion_time := -1.0

func _ready() -> void:
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_STOP
	mouse_default_cursor_shape = Control.CURSOR_DRAG
	viewport_3d = SubViewport.new()
	viewport_3d.name = "Viewport"
	viewport_3d.own_world_3d = true
	viewport_3d.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport_3d.msaa_3d = Viewport.MSAA_2X
	add_child(viewport_3d)
	var world := Node3D.new()
	world.name = "Studio"
	viewport_3d.add_child(world)
	var surround := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("#383b4c")
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#fff8f5")
	environment.ambient_light_energy = 0.73
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	studio_environment=environment
	surround.environment = environment
	world.add_child(surround)
	_add_light(world, Vector3(-2.5, 3.9, 4.5), 0.61, Color("#fff7f0"))
	_add_light(world, Vector3(3.0, 1.9, -2.4), 0.28, Color("#e2f0ef"))
	grade.shader=preload("res://character/assets/psx_view.gdshader")
	material=grade
	for key:String in effects:set_effect(key,effects[key])
	_add_shadow(world)
	body = preload("res://character/male_body.tscn").instantiate() if male_base else BODY.instantiate()
	body.editor_blink_enabled = editor_blink_enabled
	world.add_child(body)
	camera = Camera3D.new()
	camera.name = "InspectionCamera"
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.near = 0.03
	camera.far = 15.0
	world.add_child(camera)
	camera.current = true
	body.profile_changed.connect(func(_p: Dictionary) -> void: _update_camera())
	resized.connect(_update_camera)
	_update_camera()

func _add_light(parent: Node3D, at: Vector3, amount: float, tint: Color) -> void:
	var light := DirectionalLight3D.new()
	light.light_color = tint
	light.light_energy = amount
	lights.append(light)
	parent.add_child(light)
	light.position = at
	light.look_at(Vector3(0.0, 0.84, 0.0))

func _add_shadow(parent: Node3D) -> void:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var gradient := Gradient.new()
	gradient.offsets = PackedFloat32Array([0.0, 0.32, 0.73, 1.0])
	gradient.colors = PackedColorArray([Color(0.035,0.025,0.06,0.66),Color(0.035,0.025,0.06,0.42),
			Color(0.035,0.025,0.06,0.08),Color(0.035,0.025,0.06,0.0)])
	var texture := GradientTexture2D.new()
	texture.gradient = gradient
	texture.fill = GradientTexture2D.FILL_RADIAL
	texture.fill_from = Vector2(0.5, 0.5)
	texture.fill_to = Vector2(1.0, 0.5)
	texture.width = 128
	texture.height = 128
	material.albedo_texture = texture
	var plane := PlaneMesh.new()
	plane.size = Vector2(0.91, 0.56)
	plane.material = material
	var shadow := MeshInstance3D.new()
	shadow.mesh = plane
	shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(shadow)
	shadow.position.y = -0.002

func _update_camera() -> void:
	if not is_instance_valid(camera):
		return
	var stature := float(body.get_profile().height_cm) * 0.01
	var target := Vector3(0.0, stature * FRAMES[_region].x, 0.018)
	var a := deg_to_rad(yaw)
	var e := deg_to_rad(elevation)
	camera.position = target + Vector3(sin(a)*cos(e), sin(e), cos(a)*cos(e)) * 3.6
	camera.look_at(target)
	camera.position += camera.basis.x*pan.x + camera.basis.y*pan.y
	# Keep the world scale fixed across presets, so height changes remain visible.
	camera.size = 2.08 / zoom
	camera_updated.emit()

func set_view(name: String) -> void:
	if not VIEWS.has(name):
		return
	yaw = VIEWS[name]
	elevation = 3.5
	_update_camera()
	view_changed.emit(name)

func center() -> void:
	focus_region(0)

func focus_region(index: int) -> void:
	_region = index
	pan = Vector2.ZERO
	zoom = FRAMES[index].y
	_update_camera()

func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var button := event as InputEventMouseButton
		if button.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
			if button.double_click:
				focus_region(_region)
				accept_event()
				return
			_dragging = button.pressed
			mouse_default_cursor_shape = Control.CURSOR_MOVE if _dragging else Control.CURSOR_DRAG
			accept_event()
		elif button.pressed and button.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			var factor := 1.085 if button.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / 1.085
			var before := camera.size
			zoom = clampf(zoom * factor, 0.72, 4.5)
			# Anchor the point under the cursor throughout the zoom.
			var cursor := (button.position - size * .5) / maxf(1, size.y)
			pan += Vector2(cursor.x, -cursor.y) * (before - 2.08 / zoom)
			_update_camera()
			accept_event()
	elif event is InputEventMouseMotion and _dragging:
		var move := event as InputEventMouseMotion
		if move.button_mask & MOUSE_BUTTON_MASK_RIGHT:
			pan += Vector2(-move.relative.x,move.relative.y)*camera.size/maxf(size.y,1.0)
			_update_camera()
			accept_event()
			return
		if not (move.button_mask & MOUSE_BUTTON_MASK_LEFT):
			_dragging = false
			return
		yaw = fposmod(yaw - move.relative.x * 0.38, 360.0)
		elevation = clampf(elevation + move.relative.y * 0.25, -12.0, 30.0)
		_update_camera()
		view_changed.emit("")
		accept_event()

func preview_motion() -> void:
	body.position = Vector3.ZERO
	body.rotation = Vector3.ZERO
	body.reset_motion()
	_motion_time = 0.0

func _physics_process(delta: float) -> void:
	if _motion_time < 0.0:
		return
	_motion_time += delta
	var t := clampf(_motion_time / 0.54, 0.0, 1.0)
	var pulse := pow(sin(PI*t), 2.0)
	body.position = Vector3(0.0, 0.10*pulse, 0.007*pulse)
	body.rotation.z = 0.065 * sin(TAU*t) * pulse
	if t >= 1.0:
		body.position = Vector3.ZERO
		body.rotation = Vector3.ZERO
		_motion_time = -1.0
