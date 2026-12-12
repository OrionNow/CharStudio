extends SceneTree
const STUDIO := preload("res://character/studio/male_creator.tscn")
var failures := 0
func _initialize() -> void:
	call_deferred("_run")
func check(ok: bool, msg: String) -> void:
	if not ok:
		failures+=1
		push_error(msg)
func _run() -> void:
	var studio:=STUDIO.instantiate()
	root.add_child(studio)
	var body: PSXFemaleBody=studio.stage.body
	var geo:=body.get_node("Geometry")
	var skin:=geo.get_node("MaleBody") as MeshInstance3D
	body.apply_profile({"head_under":1})
	check(body.equipped_meshes.has("head_under"),"Pilot visor still attaches via Headwear")
	if not body.equipped_meshes.has("head_under"): quit(1); return
	var gear: Node3D=body.equipped_meshes.head_under
	var nodes:=gear.find_children("*","MeshInstance3D",true,false)
	var visor: MeshInstance3D=gear if gear is MeshInstance3D else nodes[0]
	var mesh: ArrayMesh=visor.mesh
	var arr:=mesh.surface_get_arrays(0)
	var pos: PackedVector3Array=arr[Mesh.ARRAY_VERTEX]
	var colors: PackedColorArray=arr[Mesh.ARRAY_COLOR]
	var lens:=AABB()
	var seen:=false
	for i in pos.size():
		if colors[i].r<.1:
			if not seen:
				lens=AABB(pos[i],Vector3.ZERO)
				seen=true
			else:
				lens=lens.expand(pos[i])
	check(seen and lens.position.y<1.532 and lens.end.y<1.567 and lens.end.y>1.539,
		"Dark lens covers lower-set and new eye options at neutral height")
	for cm: float in [160.,175.,190.]:
		for i: int in range(8):
			body.apply_profile({"height_cm":cm,"hair_style":i,"eye_shape":i,"head_under":1})
			for morph: String in ["HeightPlus","HeightMinus"]:
				var v:=visor.find_blend_shape_by_name(morph)
				var h:=skin.find_blend_shape_by_name(morph)
				check(v>=0 and h>=0 and is_equal_approx(visor.get_blend_shape_value(v),skin.get_blend_shape_value(h)),
					"Visor and pupils move together with height")
			if i>0:
				var hair: MeshInstance3D=geo.get_node("Hair" if i==1 else "Hair"+str(i))
				check(hair.visible and is_equal_approx(hair.get_blend_shape_value(hair.find_blend_shape_by_name("VisorFit")),1.0),
					"Visor hair clearance activated")
	studio.free()
	if failures==0: print("Male pilot visor registration, all hair choices, and three slider heights passed.")
	quit(1 if failures else 0)
