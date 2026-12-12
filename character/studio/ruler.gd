extends Control

const Stage = preload("res://character/studio/stage.gd")
var stage: Stage
var face: Font

func _draw() -> void:
	if not is_instance_valid(stage) or not is_instance_valid(stage.camera):
		return
	var cam: Camera3D = stage.camera
	var faint := Color("#686e86")
	var ink := Color("#d4d5e5")
	var x := 30.0
	var lo := cam.unproject_position(Vector3.ZERO).y
	var hi := cam.unproject_position(Vector3(0,2,0)).y
	var stature := float(stage.body.get_profile().height_cm)
	var top := roundf(cam.unproject_position(Vector3(0,stature/100.0,0)).y)
	if hi>=size.y-16 or lo<17:
		return
	draw_line(Vector2(x, maxf(17, hi)), Vector2(x, minf(size.y-16, lo)), faint, 1)
	for cm in range(0, 201, 5):
		var y := roundf(cam.unproject_position(Vector3(0,cm/100.0,0)).y)
		if y < 17 or y > size.y-16:
			continue
		var major := cm % 25 == 0
		var tick := 10.0 if major else 4.0
		draw_line(Vector2(x,y), Vector2(x+tick,y), faint, 1)
		if cm % 50 == 0 and absf(y-top) > 19:
			draw_string(face, Vector2(x+16,y+4), str(cm), HORIZONTAL_ALIGNMENT_LEFT,-1,12,ink)
	if top > 15 and top < size.y-15:
		draw_line(Vector2(x-4,top), Vector2(x+21,top), ink, 2)
		draw_string(face,Vector2(x+26,top+4),"%d cm" % roundi(stature),HORIZONTAL_ALIGNMENT_LEFT,-1,13,ink)
