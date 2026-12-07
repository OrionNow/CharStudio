extends FileDialog

var body: PSXFemaleBody

func _ready() -> void:
	access = FileDialog.ACCESS_FILESYSTEM
	use_native_dialog = true
	add_filter("*.json", "Body shape")
	file_selected.connect(_selected)

func choose(saving: bool) -> void:
	file_mode = FileDialog.FILE_MODE_SAVE_FILE if saving else FileDialog.FILE_MODE_OPEN_FILE
	title = "Save body shape" if saving else "Open body shape"
	current_file = "body.json" if saving else ""
	popup_centered_ratio(0.72)

func _selected(path: String) -> void:
	var saving := file_mode == FileDialog.FILE_MODE_SAVE_FILE
	var result := save_shape(path) if saving else open_shape(path)
	if result != OK:
		var notice := AcceptDialog.new()
		notice.title = "Could not save shape" if saving else "Could not open shape"
		notice.dialog_text = ("Choose a body shape JSON file from this creator."
				if result == ERR_INVALID_DATA else error_string(result))
		get_parent().add_child(notice)
		notice.confirmed.connect(notice.queue_free)
		notice.canceled.connect(notice.queue_free)
		notice.popup_centered()

func save_shape(path: String) -> Error:
	var temp := path + ".%d.%d.tmp" % [OS.get_process_id(), Time.get_ticks_usec()]
	var file := FileAccess.open(temp, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify(body.get_profile(), "\t"))
	file.flush()
	var result := file.get_error()
	file.close()
	if result == OK:
		result = DirAccess.rename_absolute(temp, path)
	if result != OK:
		DirAccess.remove_absolute(temp)
	return result

func open_shape(path: String) -> Error:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return FileAccess.get_open_error()
	if file.get_length() > 65536:
		return ERR_INVALID_DATA
	var parsed := JSON.new()
	if parsed.parse(file.get_as_text()) != OK or typeof(parsed.data) != TYPE_DICTIONARY:
		return ERR_INVALID_DATA
	var profile: Dictionary = parsed.data
	if profile.get("body_model","female")!=body.get_profile().get("body_model","female"): return ERR_INVALID_DATA
	for slot: String in PSXFemaleBody.CLOTHING:
		if not profile.has(slot): profile[slot]=PSXFemaleBody.STANDARD[slot]
	var saved_rules := PSXFemaleBody.Rules.new()
	if profile.has("slider_settings") and not saved_rules.load_settings(profile.slider_settings):
		return ERR_INVALID_DATA
	profile["slider_settings"] = saved_rules.config()
	for key in ["eye_shape","face_shape","calves"]:
		if not profile.has(key):
			profile[key]=0 if key=="face_shape" else PSXFemaleBody.STANDARD[key]
	if not profile.has("shoulder_width"):
		profile["shoulder_width"] = 0.0
	if not profile.has("upper_torso"):
		profile["upper_torso"] = 0.0
	var old_limits := not profile.has("eye_color")
	if old_limits:
		profile["eye_color"] = 0
	if not profile.has("arm_thickness"):
		profile["arm_thickness"] = 0.0
	# Earlier releases had one fixed pose and allowed heights up to 190 cm.
	if not profile.has("pose"):
		profile["pose"] = 0
		if typeof(profile.get("height_cm")) in [TYPE_FLOAT, TYPE_INT] and profile.height_cm <= 190:
			profile.height_cm = minf(float(profile.height_cm), 175.0)
	# First-release shapes stored all rear depth on the hips.
	if profile.has("shoulders") and not profile.has("butt"):
		if not profile.has_all(["bust","waist","hips","thighs","height_cm"]):
			return ERR_INVALID_DATA
		profile["butt"] = profile.hips
		profile.merge(PSXFemaleBody.STANDARD)
		profile["rest_drop"] = 1.0
		profile["motion_strength"] = 1.0
		profile["motion_enabled"] = true
	if typeof(profile.get("motion_enabled")) != TYPE_BOOL:
		return ERR_INVALID_DATA
	for key: String in PSXFemaleBody.STANDARD:
		if not profile.has(key) or typeof(profile[key]) not in [TYPE_FLOAT, TYPE_INT]:
			return ERR_INVALID_DATA
		var n := float(profile[key])
		if not is_finite(n):
			return ERR_INVALID_DATA
		var bounds := body.profile_limits(key)
		if old_limits and key in ["butt","waist","arm_thickness","leg_ratio"] and absf(n)<=1:
			n = clampf(n,bounds.x,bounds.y)
			profile[key] = n
		if n<bounds.x or n>bounds.y or (typeof(PSXFemaleBody.STANDARD[key])==TYPE_INT and n!=floor(n)):
			return ERR_INVALID_DATA
	body.apply_profile(profile)
	body.reset_motion()
	return OK
