extends Control

const Stage = preload("res://character/studio/stage.gd")
const Ruler = preload("res://character/studio/ruler.gd")
const ShapeFiles = preload("res://character/studio/shape_files.gd")
const Equipment = preload("res://character/studio/equipment.gd")
const EquipmentInventory = preload("res://character/studio/equipment_inventory.gd")
const ArmorFit = preload("res://character/studio/armor_layer_fit.gd")
const PAPER := Color("#1e202b")
const INK := Color("#f4f2fb")
const MUTED := Color("#b3b4c9")
const LINE := Color("#44485c")
const ACCENT := Color("#bdaafb")
const PALE := Color("#313447")

var stage: Stage
var files := ShapeFiles.new()
var sliders: Dictionary = {}
var bound_fields := {}
var bound_rows: Array[HBoxContainer] = []
var range_notice: Label
var readouts: Dictionary = {}
var sections := {}
var tabs := {}
@export var male_base := false
static var session_shapes := {}
var styles := []
var feature_choices := {}
var equipment := Equipment.new()
var inventory := EquipmentInventory.new()
var inventory_button: Button
var sidebar: Control
var sidebar_rule: Control
var equipment_meshes := {}
var _fit_timer: Timer
var swatches := {}
var names := {}
var color_controls: VBoxContainer
var drop_readout: Label
var center_button: Button
var poses: Array[Button] = []
var scroll: ScrollContainer
const LABELS := {
	"eye_color":["Gray","Blue","Green","Hazel","Brown","Deep violet","Lilac","Amber"],
	"hair_color":["Blonde","Rose","Chestnut","Black","Copper","Lilac","Slate blue","Silver"],
	"skin_color":["Peach","Porcelain","Sand","Honey","Amber","Sienna","Umber","Espresso"]
}
var view_buttons: Dictionary = {}
var face: SystemFont
var semibold: SystemFont
var knob: ImageTexture
var knob_hover: ImageTexture

func _ready() -> void:
	face = SystemFont.new()
	face.font_names = PackedStringArray(["Inter", "Segoe UI", "Arial"])
	semibold = face.duplicate()
	semibold.font_weight = 620
	var theme_res := Theme.new()
	theme_res.default_font = face
	theme_res.default_font_size = 15
	theme = theme_res
	knob = _thumb(false)
	knob_hover = _thumb(true)
	var bg := ColorRect.new()
	bg.color = PAPER
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var shell := VBoxContainer.new()
	shell.add_theme_constant_override("separation",0)
	add_child(shell)
	shell.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_make_header(shell)
	_rule(shell)
	var columns := HBoxContainer.new()
	columns.size_flags_vertical = Control.SIZE_EXPAND_FILL
	columns.add_theme_constant_override("separation",0)
	shell.add_child(columns)
	inventory.host = self
	inventory.loadout = equipment
	add_child(inventory)
	inventory.build(columns)
	_make_stage(columns)
	_rule(columns, true)
	sidebar_rule = columns.get_child(columns.get_child_count() - 1)
	_make_sidebar(columns)
	equipment.setup("male" if male_base else "female", stage.body.clothing_slots(), stage.body.clothing_sets())
	equipment.changed.connect(_apply_equipment)
	if session_shapes.has(male_base):
		var saved: Dictionary = session_shapes[male_base].duplicate(true)
		for channel: String in PSXFemaleBody.CLOTHING:
			saved.erase(channel)
		stage.body.apply_profile(saved)
		equipment.restore(saved.get("equipment_items"))
	_apply_equipment()
	files.body = stage.body
	files.equipment = equipment
	add_child(files)
	stage.view_changed.connect(_set_view_active)
	_fit_timer = Timer.new()
	_fit_timer.one_shot = true
	_fit_timer.wait_time = .12
	_fit_timer.timeout.connect(func() -> void: ArmorFit.apply(stage.body, equipment, equipment_meshes))
	add_child(_fit_timer)
	stage.body.profile_changed.connect(_reflect_profile)
	_reflect_profile(stage.body.get_profile())
	_set_view_active("Front")

func _style(fill: Color, border: Color, radius: int, border_width: int = 1) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.border_color = border
	s.set_border_width_all(border_width)
	s.set_corner_radius_all(radius)
	return s

func _text(value: String, size_px: int, color: Color = INK, strong := false) -> Label:
	var label := Label.new()
	label.text = value
	label.add_theme_font_override("font", semibold if strong else face)
	label.add_theme_color_override("font_color",color)
	label.add_theme_font_size_override("font_size",size_px)
	return label

func _margin(parent: Control, left: int, top: int, right: int, bottom: int) -> MarginContainer:
	var margin := MarginContainer.new()
	for pair in [["margin_left",left],["margin_top",top],["margin_right",right],["margin_bottom",bottom]]:
		margin.add_theme_constant_override(pair[0],pair[1])
	parent.add_child(margin)
	return margin

func _rule(parent: Control, vertical := false) -> void:
	var line := ColorRect.new()
	line.color = LINE
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	line.custom_minimum_size = Vector2(1,0) if vertical else Vector2(0,1)
	parent.add_child(line)

func _button(value: String, big := false) -> Button:
	var b := Button.new()
	b.text = value
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	b.custom_minimum_size = Vector2(0,42 if big else 36)
	b.add_theme_font_override("font",semibold)
	b.add_theme_font_size_override("font_size",15 if big else 14)
	_button_state(b,false)
	return b

func _button_state(b: Button, active: bool) -> void:
	var normal := _style(ACCENT if active else PAPER, ACCENT if active else LINE, 7)
	normal.content_margin_left = 10
	normal.content_margin_right = 10
	var hover := normal.duplicate() as StyleBoxFlat
	hover.bg_color = Color("#cfbefd") if active else PALE
	b.add_theme_stylebox_override("normal",normal)
	b.add_theme_stylebox_override("pressed",hover)
	b.add_theme_stylebox_override("hover",hover)
	b.add_theme_stylebox_override("disabled",_style(PALE,LINE,7))
	var focus_frame := _style(Color.TRANSPARENT,Color("#e8bc86"),7,2)
	b.add_theme_stylebox_override("focus",focus_frame)
	for item in ["font_color","font_hover_color","font_pressed_color","font_hover_pressed_color","font_focus_color"]:
		b.add_theme_color_override(item, PAPER if active else INK)
	b.add_theme_color_override("font_disabled_color",MUTED)

func _thumb(hover: bool) -> ImageTexture:
	var image := Image.create(20,20,false,Image.FORMAT_RGBA8)
	var inner := Color.WHITE if hover else INK
	for y in 20:
		for x in 20:
			var d := Vector2(x-9.5,y-9.5).length()
			var pixel := inner.lerp(ACCENT,clampf(d-5.7,0,1))
			pixel.a = clampf(9.7-d,0,1)
			image.set_pixel(x,y,pixel)
	return ImageTexture.create_from_image(image)

func _make_header(parent: Control) -> void:
	var wrap := _margin(parent,26,15,28,14)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation",13)
	wrap.add_child(row)
	var mark := Panel.new()
	mark.custom_minimum_size = Vector2(38,38)
	mark.add_theme_stylebox_override("panel",_style(ACCENT,ACCENT,10,0))
	row.add_child(mark)
	mark.draw.connect(func() -> void:
		for i in 3:
			var y := 12.0+7.0*i
			var x := 14.0 if i != 1 else 24.0
			mark.draw_line(Vector2(9,y),Vector2(29,y),Color("#242033"),1.5,true)
			mark.draw_circle(Vector2(x,y),2.5,Color("#242033"),true,-1,true))
	row.add_child(_text("Character creator",27,INK,true))
	var base_picker:=OptionButton.new()
	base_picker.add_item("Female base")
	base_picker.add_item("Male base")
	base_picker.select(int(male_base))
	row.add_child(base_picker)
	base_picker.item_selected.connect(func(index: int) -> void:
		session_shapes[male_base]=stage.body.get_profile()
		session_shapes[male_base]["equipment_items"] = equipment.equipped.duplicate()
		get_tree().change_scene_to_file("res://character/studio/male_creator.tscn" if index==1 else "res://character/studio/creator.tscn"))
	var space := Control.new()
	space.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	row.add_child(space)
	for title in ["A-pose", "Standing idle"]:
		var pose_button := _button(title)
		pose_button.pressed.connect(_select_pose.bind(poses.size()))
		poses.append(pose_button)
		row.add_child(pose_button)
	var gap := Control.new()
	gap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(gap)
	inventory_button = _button("Inventory")
	inventory_button.toggle_mode = true
	inventory_button.toggled.connect(_show_inventory)
	row.add_child(inventory_button)
	var reset:=_button("Reset")
	reset.tooltip_text="Restore the default appearance, body and motion."
	reset.pressed.connect(func() -> void:
		stage.body.reset_profile()
		equipment.restore(null)
		_apply_equipment())
	row.add_child(reset)
	for save: bool in [false,true]:
		var button := _button("Save shape" if save else "Open shape")
		button.pressed.connect(files.choose.bind(save))
		row.add_child(button)

func _make_stage(parent: Control) -> void:
	var frame := VBoxContainer.new()
	frame.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	frame.custom_minimum_size.x = 270
	frame.add_theme_constant_override("separation",0)
	parent.add_child(frame)
	var area := Control.new()
	area.size_flags_vertical = Control.SIZE_EXPAND_FILL
	frame.add_child(area)
	stage = Stage.new()
	stage.male_base=male_base
	stage.name = "CharacterStage"
	area.add_child(stage)
	stage.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var ruler := Ruler.new()
	ruler.stage = stage
	ruler.face = face
	ruler.mouse_filter = Control.MOUSE_FILTER_IGNORE
	area.add_child(ruler)
	ruler.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	stage.camera_updated.connect(ruler.queue_redraw)
	ruler.resized.connect(ruler.queue_redraw)
	_rule(frame)
	var margin := _margin(frame,20,10,20,10)
	var bar := HBoxContainer.new()
	bar.add_theme_constant_override("separation",5)
	margin.add_child(bar)
	for name_: String in Stage.VIEWS:
		var button := _button(name_)
		button.tooltip_text = "Three-quarter view" if name_ == "¾" else name_ + " view"
		button.pressed.connect(stage.set_view.bind(name_))
		bar.add_child(button)
		view_buttons[name_] = button
	center_button=_button("Center")
	center_button.pressed.connect(stage.center)
	bar.add_child(center_button)
	var space := Control.new()
	space.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	bar.add_child(space)
	var hint := _text("Drag to orbit · Scroll to zoom", 13, MUTED)
	hint.custom_minimum_size.x = 0
	hint.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	hint.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.add_child(hint)

func _make_sidebar(parent: Control) -> void:
	var box:=VBoxContainer.new()
	box.custom_minimum_size.x=392
	sidebar = box
	parent.add_child(box)
	var bar:=HBoxContainer.new()
	_margin(box,20,20,20,12).add_child(bar)
	range_notice=_text("",13,MUTED)
	range_notice.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	range_notice.visible=false
	_margin(box,20,0,20,0).add_child(range_notice)
	scroll=ScrollContainer.new()
	scroll.size_flags_vertical=Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus=true
	box.add_child(scroll)
	var pad:=_margin(scroll,21,8,23,26)
	pad.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	for key: String in ["Body","Hair & skin","FX"]:
		var tab:=_button("Looks" if key=="Hair & skin" else key,true)
		tab.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		tabs[key]=tab
		bar.add_child(tab)
		tab.pressed.connect(_select_tab.bind(key))
		var page:=VBoxContainer.new()
		page.add_theme_constant_override("separation",14)
		pad.add_child(page)
		sections[key]=page
	_make_proportions(sections.Body)
	_make_appearance(sections["Hair & skin"])
	sections.FX.add_child(_text("PSX rendering",24,INK,true))
	var labels:={"pixel_grid":"Low-resolution pixels","palette":"15-bit color","dither":"Ordered dithering","key_light":"Warm directional light","rim_light":"Cool rim light"}
	for key:String in labels:
		var button:=_button(labels[key])
		button.toggle_mode=true
		button.button_pressed=stage.effects[key]
		_button_state(button,button.button_pressed)
		button.toggled.connect(func(on:bool) -> void:
			stage.set_effect(key,on)
			_button_state(button,on))
		sections.FX.add_child(button)
	_select_tab("Body")

func _select_tab(key: String) -> void:
	for id in tabs:
		_button_state(tabs[id],key==id)
		sections[id].visible=key==id
	scroll.scroll_vertical=0

func _section_heading(panel: Control, title: String) -> void:
	_rule(panel)
	panel.add_child(_text(title,18,INK,true))

func _make_proportions(panel: VBoxContainer) -> void:
	panel.add_theme_constant_override("separation",12)
	panel.add_child(_text("Body shape",24,INK,true))
	var range_toggle := _button("Show slider limits")
	range_toggle.toggle_mode = true
	range_toggle.tooltip_text = "Show the editable minimum, maximum and linked gap for each slider."
	range_toggle.toggled.connect(func(open: bool) -> void:
		range_toggle.text = "Hide slider limits" if open else "Show slider limits"
		_button_state(range_toggle,open)
		for row in bound_rows:
			row.visible=open)
	panel.add_child(range_toggle)
	if male_base:
		_section_heading(panel,"Build")
		var builds:=HBoxContainer.new()
		builds.add_theme_constant_override("separation",6)
		panel.add_child(builds)
		for build_name in ["Lean","Standard","Powerful"]:
			var button:=_button(build_name)
			button.size_flags_horizontal=Control.SIZE_EXPAND_FILL
			builds.add_child(button)
			button.pressed.connect(_set_male_build.bind(build_name))
	_section_heading(panel,"Stature")
	_make_slider(panel,"height_cm","Height")
	_make_slider(panel,"leg_ratio","Leg-to-torso ratio")
	sliders.leg_ratio.tooltip_text="Redistribute length between legs and torso at a fixed height."
	var ends:=HBoxContainer.new()
	var left:=_text("Shorter legs",13,MUTED)
	left.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	ends.add_child(left)
	ends.add_child(_text("Longer legs",13,MUTED))
	panel.add_child(ends)
	_section_heading(panel,"Upper body")
	_make_slider(panel,"shoulder_width","Shoulder width")
	_make_slider(panel,"upper_torso","Upper torso width")
	_make_slider(panel,"arm_thickness","Arm thickness")
	sliders.arm_thickness.tooltip_text="Adjust upper arm and forearm thickness, tapering toward the wrists."
	if not male_base:
		_make_slider(panel,"bust","Bust")
		_make_slider(panel,"rest_drop","Resting drop")
	drop_readout=_text("",13,MUTED)
	panel.add_child(drop_readout)
	drop_readout.visible=not male_base
	_section_heading(panel,"Lower body")
	for id: String in ["waist","hips","butt","thighs","calves"]:
		_make_slider(panel,id,"Calf thickness" if id=="calves" else id.capitalize())

func _set_male_build(build_name: String) -> void:
	var factor := -0.70 if build_name=="Lean" else 1.0 if build_name=="Powerful" else 0.0
	stage.body.apply_profile({"upper_torso":factor*.94,"shoulder_width":-0.5 if build_name=="Powerful" else factor*.48,
		"arm_thickness":factor*.25,"waist":factor*.16,"thighs":factor*.36,"calves":factor*.48})

func _make_appearance(panel: VBoxContainer) -> void:
	panel.add_child(_text("Hair style",24,INK,true))
	var row:=GridContainer.new()
	row.columns=2
	row.add_theme_constant_override("h_separation",7)
	row.add_theme_constant_override("v_separation",7)
	panel.add_child(row)
	var names := ["Bald","Tousled crop","Side sweep","Officer sweep","Field fringe","Parade side part","Maroon layers","Long swept waves"] if male_base else ["Bald","Hair 1","Hair 2","Field sweep","Blunt bob","Layered Shag","High Ponytail","Maid Bob","Patrol Bob","Drill Twin Tails","Straight Fringe"]
	for i in names.size():
		var b:=_button(names[i],true)
		b.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		b.pressed.connect(stage.body.set_parameter.bind("hair_style",float(i)))
		row.add_child(b)
		styles.append(b)
	color_controls=VBoxContainer.new()
	color_controls.add_theme_constant_override("separation",12)
	panel.add_child(color_controls)
	_make_palette(color_controls,"hair_color","Hair and brow color",PSXFemaleBody.HAIR)
	_rule(panel)
	_make_palette(panel,"skin_color","Skin color",PSXFemaleBody.SKIN)
	_section_heading(panel,"Face details")
	var female_options := {"face_shape":["Original","Lower chin"],
		"eye_shape":["Rounded","Tapered","Half-lidded","Moe","Rectangular","Angular","Winged","Bright Oval"],
		"brow_style":["Soft Arch","Straight","Angular Arch","Innocent","Determined","Short"],
		"mouth_shape":["Neutral","Soft Smile","Slightly Open"],
		"makeup_style":["None","Soft Liner","Rose Shadow"],
		"light_blush":["Off","On"],"freckles":["Off","On"]}
	var male_options := {"face_shape":["Mockup","Square jaw"],"eye_shape":["Almond","Open","Sharp","Service","Field","Parade","Maroon","Navy"],"brow_style":["Original","Straight","Angular Arch","Service","Field","Parade","Maroon","Navy"],"facial_hair":["Clean-shaven","Service trim","Navy beard"]}
	var option_sets := male_options if male_base else female_options
	var labels := {"face_shape":"Face shape","eye_shape":"Eye shape","brow_style":"Brow shape","mouth_shape":"Mouth shape",
		"makeup_style":"Makeup","light_blush":"Light blush","freckles":"Freckles","facial_hair":"Facial hair"}
	for key: String in option_sets:
		if key=="makeup_style":
			_section_heading(panel,"Face accents")
		panel.add_child(_text(labels[key],16,INK,true))
		var options: Array = option_sets[key]
		var buttons: Container
		if options.size()>3:
			var grid := GridContainer.new()
			grid.columns=3
			grid.add_theme_constant_override("h_separation",6)
			grid.add_theme_constant_override("v_separation",6)
			buttons=grid
		else:
			buttons=HBoxContainer.new()
			buttons.add_theme_constant_override("separation",6)
		panel.add_child(buttons)
		if key=="brow_style":
			panel.add_child(_text("Brow color matches hair.",13,MUTED))
		if key=="facial_hair":
			panel.add_child(_text("Facial hair color follows hair.",13,MUTED))
		feature_choices[key]=[]
		for index in options.size():
			var button := _button(options[index],true)
			button.size_flags_horizontal=Control.SIZE_EXPAND_FILL
			button.pressed.connect(stage.body.set_parameter.bind(key,float(index)))
			buttons.add_child(button)
			feature_choices[key].append(button)
	_make_palette(panel,"eye_color","Eye color",PSXFemaleBody.EYES)

func _show_inventory(on: bool) -> void:
	inventory.set_active(on)
	sidebar.visible = not on
	sidebar_rule.visible = not on
	_button_state(inventory_button, on)

func _apply_equipment() -> void:
	stage.body.apply_profile(equipment.legacy_profile())
	sync_equipment_meshes(stage.body, equipment, equipment_meshes)
	inventory.refresh()

static func sync_equipment_meshes(body: PSXFemaleBody, loadout: Equipment, meshes: Dictionary) -> void:
	body.set_equipment_hair_covered(loadout.hair_covered())
	var visible := loadout.visible_scene_items()
	body.set_equipment_lab_coat(bool(loadout.entry(loadout.owner_of("coat")).get("lab_coat",false)))
	for id: String in meshes.keys():
		var node: Node3D = meshes[id]
		if visible.has(id) and node.get_meta("equipment_scene", null) == visible[id]:
			continue
		body.detach_outfit(node)
		node.queue_free()
		meshes.erase(id)
	for id: String in visible:
		if meshes.has(id):
			continue
		var packed: PackedScene = visible[id]
		var node := packed.instantiate()
		var shader_slot: Array = loadout.entry(id).get("shader_slot", [])
		if shader_slot.size() == 2 and node is Node3D:
			var mat := body.garment_material(shader_slot[0],shader_slot[1])
			for part: MeshInstance3D in ArmorFit._meshes(node):
				part.material_override = mat
		if node is Node3D and body.attach_outfit(node):
			node.set_meta("equipment_scene", packed)
			meshes[id] = node
		else:
			node.free()
			push_warning("Equipment scene does not contain attachable geometry: " + id)
	ArmorFit.apply(body,loadout,meshes)

func _style_picker(picker: OptionButton) -> void:
	picker.custom_minimum_size.y=40
	picker.fit_to_longest_item=false
	picker.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
	picker.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
	_button_state(picker,false)
	picker.get_popup().add_theme_constant_override("v_separation",9)

func _make_palette(panel: VBoxContainer,key: String,title: String,colors: Array) -> void:
	var heading:=HBoxContainer.new()
	panel.add_child(heading)
	var label:=_text(title,19,INK,true)
	label.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	heading.add_child(label)
	names[key]=_text("",14,MUTED)
	heading.add_child(names[key])
	var grid:=GridContainer.new()
	grid.columns=4
	grid.add_theme_constant_override("h_separation",9)
	grid.add_theme_constant_override("v_separation",9)
	panel.add_child(grid)
	swatches[key]=[]
	for i in colors.size():
		var b:=_button("")
		b.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		b.custom_minimum_size=Vector2(0,40)
		b.tooltip_text=LABELS[key][i]
		var tint:=Color(colors[i])
		b.set_meta("color",tint)
		for state in ["font_color","font_hover_color","font_focus_color","font_pressed_color"]:
			b.add_theme_color_override(state,INK if tint.get_luminance()<0.51 else PAPER)
		b.add_theme_font_size_override("font_size",22)
		b.pressed.connect(stage.body.set_parameter.bind(key,float(i)))
		grid.add_child(b)
		swatches[key].append(b)

func _make_slider(panel: Control, key: String, title: String) -> void:
	var group := VBoxContainer.new()
	group.add_theme_constant_override("separation",3)
	panel.add_child(group)
	var header := HBoxContainer.new()
	group.add_child(header)
	var label := _text(title,16,INK,true)
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(label)
	var value := _text("",15,ACCENT,true)
	header.add_child(value)
	readouts[key] = value
	var slider := HSlider.new()
	slider.name = key.capitalize().replace(" ","") + "Slider"
	var is_height := key == "height_cm"
	var bounds:=PSXFemaleBody.limits(key)
	slider.min_value=bounds.x if is_height else 100*bounds.x
	slider.max_value=bounds.y if is_height else 100*bounds.y
	slider.step=1
	slider.scrollable = false
	slider.custom_minimum_size.y=30
	slider.tooltip_text = "Stature in centimetres" if is_height else title
	slider.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	var track := _style(LINE,LINE,2,0)
	track.content_margin_top = 3
	track.content_margin_bottom = 3
	slider.add_theme_stylebox_override("slider",track)
	var fill := track.duplicate() as StyleBoxFlat
	fill.bg_color = Color("#9383ce")
	slider.add_theme_stylebox_override("grabber_area",fill)
	slider.add_theme_stylebox_override("grabber_area_highlight",fill)
	slider.add_theme_icon_override("grabber",knob)
	slider.add_theme_icon_override("grabber_highlight",knob_hover)
	group.add_child(slider)
	_make_bound_fields(group,key)
	sliders[key] = slider
	slider.value_changed.connect(func(v: float) -> void:
		stage.body.set_parameter(key,v if is_height else v/100.0))

func _make_bound_fields(group: VBoxContainer,key: String) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation",6)
	group.add_child(row)
	row.visible=false
	bound_rows.append(row)
	bound_fields[key]={}
	for field: String in ["min","max","gap"]:
		var pair := HBoxContainer.new()
		pair.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		row.add_child(pair)
		pair.add_child(_text(field.capitalize(),12,MUTED))
		var box := LineEdit.new()
		box.custom_minimum_size=Vector2(42,29)
		box.expand_to_text_length=false
		box.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		box.max_length=6
		box.add_theme_font_size_override("font_size",13)
		box.placeholder_text="None" if field=="gap" else ""
		box.tooltip_text="Maximum gap in points. Clear to unlink." if field=="gap" else "Enter a whole number, or clear to restore the default."
		if field=="gap" and stage.body.rules.incident(key).is_empty():
			box.editable=false
			box.tooltip_text="This slider has no paired gap."
		pair.add_child(box)
		bound_fields[key][field]=box
		box.text_submitted.connect(func(_text_value: String) -> void:
			# Enter on an empty mixed gap explicitly clears both incident links.
			if field=="gap" and box.placeholder_text=="Mixed" and box.text.is_empty():
				box.set_meta("previous","Mixed")
			box.release_focus())
		box.focus_exited.connect(_commit_bound.bind(key,field,box))

func _commit_bound(key: String,field: String,box: LineEdit) -> void:
	if not box.editable or box.text==box.get_meta("previous",""):
		return
	var ok := stage.body.edit_slider_setting(key,field,box.text)
	range_notice.text="" if ok else "That range conflicts with a linked slider or exceeds the model limits."
	range_notice.visible=not ok
	_reflect_profile(stage.body.get_profile())

func _reflect_bounds(key: String,profile: Dictionary) -> void:
	var rules=stage.body.rules
	var bound: Array=rules.bounds[key]
	var slider: HSlider=sliders[key]
	var lower := float(bound[0])
	if key=="rest_drop":
		lower=maxf(lower,ceilf(125.0*maxf(0.0,float(profile.bust))-0.00001))
	slider.set_block_signals(true)
	slider.min_value=lower
	slider.max_value=float(bound[1])
	slider.set_block_signals(false)
	var edge_values: Array=[]
	for i: int in rules.incident(key):
		if rules.gaps[i] not in edge_values:
			edge_values.append(rules.gaps[i])
	var gap_text := ""
	if edge_values.size()==1 and edge_values[0]!=null:
		gap_text=str(roundi(edge_values[0]))
	for field: String in bound_fields[key]:
		var box: LineEdit=bound_fields[key][field]
		if box.has_focus():
			continue
		var content := gap_text if field=="gap" else str(roundi(bound[0 if field=="min" else 1]))
		box.text=content
		box.set_meta("previous",content)
		if field=="gap":
			box.placeholder_text="Mixed" if edge_values.size()>1 else "None"

func _select_pose(index: int) -> void:
	stage.body.set_parameter("pose", index)

func _reflect_profile(profile: Dictionary) -> void:
	if _fit_timer != null:
		_fit_timer.start()
	for i in poses.size():
		_button_state(poses[i], i == int(profile.pose))
	for key: String in sliders:
		_reflect_bounds(key,profile)
		var value := float(profile[key])
		var height := key == "height_cm"
		var units := roundi(value if height else value*100)
		var label := ("+" if units>0 else "")+str(units)
		if height:
			label="%d cm" % units
		elif key in ["motion_strength","rest_drop"]:
			label=str(units)+"%"
		(sliders[key] as HSlider).set_value_no_signal(units)
		(readouts[key] as Label).text=label
	for key: String in feature_choices:
		for index in feature_choices[key].size():
			_button_state(feature_choices[key][index],int(profile[key])==index)
	for i in styles.size():
		_button_state(styles[i],int(profile.hair_style)==i)
	for key: String in swatches:
		var current:=stage.body.hair_index() if key=="hair_color" else int(profile[key])
		names[key].text=LABELS[key][current]
		for i in swatches[key].size():
			var b: Button=swatches[key][i]
			var selected: bool = i==current
			if b.get_meta("selected",-1)==int(selected):
				continue
			b.set_meta("selected",int(selected))
			b.text="✓" if selected else ""
			var col: Color=b.get_meta("color")
			for state in ["normal","hover","pressed"]:
				b.add_theme_stylebox_override(state,_style(col,INK if selected else LINE,9,3 if selected else 1))
	drop_readout.text="Idle offset at this bust size   %.1f cm" % (100*stage.body.resting_offset_m())
	if male_base: return

func _set_view_active(name_: String) -> void:
	for key: String in view_buttons:
		_button_state(view_buttons[key],key==name_)

