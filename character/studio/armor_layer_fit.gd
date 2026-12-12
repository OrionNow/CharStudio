extends RefCounted
## Fit fabric to the authored armor shell, never expand the armor.
## Copies preserve UVs, indices, materials and blend shapes. Only polygons
## in the local armor footprint can be tucked; the rest keeps its original cut.

const ARMOR := ["chest_armor", "shoulders", "arms", "legs"]
const TARGETS := ["underwear_top","underwear_bottom","top","bottom"]
const OVER := {
	"underwear_top": ["chest_armor","shoulders","arms"],
	"top": ["chest_armor","shoulders","arms"],
	"underwear_bottom": ["legs"],
	"bottom": ["legs"],
}
const FIT_KEYS := ["pose", "height_cm", "bust", "rest_drop", "waist", "hips", "thighs", "butt",
	"calves", "leg_ratio", "shoulder_width", "arm_thickness", "upper_torso"]
const ORIGINAL := &"wardrobe_original_mesh"
const CELL := .075

class CollisionSurface:
	var vertices := PackedVector3Array()
	var faces := PackedInt32Array()
	var normals := PackedVector3Array()
	var buckets := {}
	var bounds := AABB()
	var valid := false

	func append(p: PackedVector3Array, indices: PackedInt32Array, n: PackedVector3Array) -> void:
		if indices.is_empty() or p.is_empty():
			return
		var offset := vertices.size()
		vertices.append_array(p)
		normals.append_array(n)
		for i in indices:
			faces.append(i + offset)

	func index() -> void:
		if vertices.is_empty() or faces.is_empty():
			return
		bounds = AABB(vertices[0], Vector3.ZERO)
		for p in vertices:
			bounds = bounds.expand(p)
		bounds = bounds.grow(.007)
		for f in range(0, faces.size(), 3):
			var va := vertices[faces[f]]
			var vb := vertices[faces[f+1]]
			var vc := vertices[faces[f+2]]
			if (vb-va).cross(vc-va).length_squared() < 1e-15:
				continue
			var lo := Vector3i(((va.min(vb).min(vc)-Vector3.ONE*.003)/CELL).floor())
			var hi := Vector3i(((va.max(vb).max(vc)+Vector3.ONE*.003)/CELL).floor())
			for x in range(lo.x, hi.x+1):
				for y in range(lo.y, hi.y+1):
					for z in range(lo.z, hi.z+1):
						var cell := Vector3i(x,y,z)
						if not buckets.has(cell):
							buckets[cell] = []
						buckets[cell].append(f)
		valid = true

	# Signed location of the first outward-facing surface on the radial
	# ray. Negative means the fabric point is outside the authored shell.
	func boundary(p: Vector3, d: Vector3, out: float, inward: float, zone: String) -> float:
		var start := p+d*out
		var end := p-d*inward
		if not valid or not bounds.intersects_segment(start,end):
			return -INF
		var largest := -INF
		var last := Vector3i(99999,99999,99999)
		var visited := {}
		for i in 8:
			var cell := Vector3i((start.lerp(end, float(i)/7.)/CELL).floor())
			if cell == last:
				continue
			last = cell
			for f: int in buckets.get(cell, []):
				if visited.has(f):
					continue
				visited[f] = true
				var hit = Geometry3D.segment_intersects_triangle(start,end,
					vertices[faces[f]],vertices[faces[f+1]],vertices[faces[f+2]])
				if not hit is Vector3:
					continue
				var n := (normals[faces[f]]+normals[faces[f+1]]+normals[faces[f+2]]).normalized()
				if n.dot(d)<.18:
					continue
				if zone == "legs" and absf(p.x)>.019 and p.x*hit.x<0.:
					continue
				if zone == "chest_armor" and absf(hit.x)>maxf(.171,absf(p.x)+.018):
					continue
				largest = maxf(largest, (hit-p).dot(d))
		return largest

static func _meshes(node: Node3D) -> Array[MeshInstance3D]:
	var items: Array[MeshInstance3D] = []
	if node is MeshInstance3D:
		items.append(node as MeshInstance3D)
	for part: Node in node.find_children("*", "MeshInstance3D", true, false):
		items.append(part as MeshInstance3D)
	return items

static func _weights(node: MeshInstance3D) -> PackedFloat32Array:
	var w := PackedFloat32Array()
	for i in node.get_blend_shape_count():
		w.append(node.get_blend_shape_value(i))
	return w

static func _mesh_points(source: ArrayMesh, surface: int, w: PackedFloat32Array) -> PackedVector3Array:
	var result: PackedVector3Array = source.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
	var basis := result.duplicate()
	var morphs := source.surface_get_blend_shape_arrays(surface)
	for i in mini(w.size(), morphs.size()):
		if absf(w[i]) < .0001:
			continue
		var t: PackedVector3Array = morphs[i][Mesh.ARRAY_VERTEX]
		if t.size() != result.size():
			continue
		if source.get_blend_shape_mode() == Mesh.BLEND_SHAPE_MODE_NORMALIZED:
			for k in result.size():
				result[k] += (t[k]-basis[k])*w[i]
		else:
			for k in result.size():
				result[k] += t[k]*w[i]
	return result

static func _pose_points(node: MeshInstance3D, body: Node3D, original: bool, surface: int) -> PackedVector3Array:
	var source := (node.get_meta(ORIGINAL, node.mesh) if original else node.mesh) as ArrayMesh
	var p := _mesh_points(source, surface, _weights(node))
	var to_body := body.global_transform.affine_inverse()*node.global_transform
	for k in p.size():
		p[k] = to_body*p[k]
	return p

static func _append_node(c: CollisionSurface, parent: Node3D, body: Node3D) -> void:
	for node: MeshInstance3D in _meshes(parent):
		var source := node.mesh as ArrayMesh
		if not node.visible or source == null:
			continue
		for s in source.get_surface_count():
			if source.surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES:
				continue
			var arrays := source.surface_get_arrays(s)
			var tris: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
			var v := _pose_points(node, body, false, s)
			if tris.is_empty():
				tris.resize(v.size())
				for i in v.size():
					tris[i] = i
			var n: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
			if n.size()!=v.size():
				n.resize(v.size())
			var basis := (body.global_transform.affine_inverse()*node.global_transform).basis.inverse().transposed()
			for i in n.size():
				n[i] = (basis*n[i]).normalized()
			c.append(v,tris,n)

static func _find_items(body: PSXFemaleBody, eq, live: Dictionary) -> Dictionary:
	var grouped := {}
	var hide: Dictionary = eq.hidden_by()
	for id: String in eq.equipped:
		if hide.has(id):
			continue
		var item: Dictionary = eq.entry(id)
		var node: Node3D = live.get(id)
		if node == null:
			for channel: String in item.get("render", {}):
				var candidate: Node3D = body.equipped_meshes.get(channel)
				if candidate != null and int(candidate.get_meta("item", -1)) == int(item.render[channel]):
					node = candidate
					break
		if node == null:
			continue
		for slot: String in item.slots:
			grouped[slot] = node
	return grouped

static func _rails(body: PSXFemaleBody) -> Dictionary:
	var geometry := body.get_node("Geometry") as Node3D
	for m: MeshInstance3D in _meshes(geometry):
		if not String(m.name).to_lower().ends_with("body"):
			continue
		var p := _pose_points(m, body, false, 0)
		var arr: Array = m.mesh.surface_get_arrays(0)
		var rgba: PackedColorArray = arr[Mesh.ARRAY_COLOR] if arr[Mesh.ARRAY_COLOR] != null else PackedColorArray()
		var result := {}
		for side: int in [-1,1]:
			var arm := PackedVector3Array()
			var leg := PackedVector3Array()
			for raw in [75., 111., 154., 192., 218.]:
				var accum := Vector3.ZERO
				var count := 0
				for i in mini(p.size(),rgba.size()):
					if p[i].x*side > .145 and absf(rgba[i].r*288.-raw)<11.:
						accum += p[i]
						count += 1
				if count > 0:
					arm.append(accum/float(count))
			for height in [.17,.30,.45,.60,.74,.84]:
				var accum := Vector3.ZERO
				var count := 0
				for i in p.size():
					if p[i].x*side > .012 and p[i].x*side < .235 and absf(p[i].y-height)<.075:
						accum += p[i]
						count += 1
				if count > 0:
					leg.append(accum/float(count))
			result["arm%d"%side] = arm
			result["leg%d"%side] = leg
		return result
	return {}

static func _closest(p: Vector3, line: PackedVector3Array, guess: Vector3) -> Vector3:
	var nearest := guess
	var dist := INF
	for i in range(1, line.size()):
		var x := Geometry3D.get_closest_point_to_segment(p,line[i-1],line[i])
		if p.distance_squared_to(x)<dist:
			dist = p.distance_squared_to(x)
			nearest = x
	return nearest

static func _ray(p: Vector3, slot: String, rails: Dictionary) -> Vector3:
	var side := 1 if p.x >= 0. else -1
	var pivot := Vector3(0.,p.y,.018)
	if slot == "legs":
		pivot = _closest(p,rails.get("leg%d"%side,PackedVector3Array()),Vector3(side*.087,p.y,.022))
		pivot.y = p.y
	elif slot in ["arms","shoulders"] or (slot == "coat" and absf(p.x)>.168 and p.y>.72):
		var arm := _closest(p,rails.get("arm%d"%side,PackedVector3Array()),pivot)
		if slot != "coat" or p.distance_to(arm)<.114:
			pivot = arm
			if slot == "shoulders" and p.distance_to(pivot)<.016:
				pivot.y -= .032
	var d := p-pivot
	if pivot.x == 0. and (slot == "chest_armor" or slot == "coat"):
		if p.y>.95 and absf(p.z-.018)>.033:
			d.x *= .66*smoothstep(.092,.182,absf(p.x))
		else:
			d.x *= .66
	return d.normalized() if d.length_squared()>.000012 else Vector3(side,0.,0.)

static func _tuck(point: Vector3, shell: CollisionSurface, zone: String, rails: Dictionary) -> Vector3:
	var dir := _ray(point,zone,rails)
	var max_depth := .094 if zone == "legs" else .095
	var surface := shell.boundary(point,dir,.036,max_depth,zone)
	if not is_finite(surface) or surface>=-.0015:
		return Vector3.ZERO
	# At an actual occluded point, the rigid shell is the controlling boundary.
	# Avoid a full-shell contraction; only inward points with armor in front
	# of their target ray move.
	var need := clampf(.010-surface,0.,max_depth)
	return -dir*need

static func _largest_tuck(p: Vector3, slots: Array, shells: Dictionary, rails: Dictionary) -> Vector3:
	var best := Vector3.ZERO
	for zone: String in slots:
		if not shells.has(zone):
			continue
		var shell: CollisionSurface = shells[zone]
		if not shell.bounds.grow(.082).has_point(p):
			continue
		if zone == "arms":
			# A close-hanging forearm can touch the jacket hem in the idle
			# pose. Do not mistake that torso fabric for part of its sleeve.
			var side := 1 if p.x>=0. else -1
			var line: PackedVector3Array = rails.get("arm%d"%side,PackedVector3Array())
			var shaft := _closest(p,line,Vector3(side*.20,p.y,p.z))
			if absf(p.x)<maxf(.161,absf(shaft.x)-.065):
				continue
		var delta := _tuck(p,shell,zone,rails)
		if delta.length_squared()>best.length_squared():
			best = delta
	return best

static func _restore(node: MeshInstance3D) -> void:
	var source := node.get_meta(ORIGINAL,null) as ArrayMesh if node.has_meta(ORIGINAL) else null
	if source == null or node.mesh == source:
		return
	var weights := _weights(node)
	node.mesh = source
	for i in weights.size():
		node.set_blend_shape_value(i,weights[i])

static func _fit(node: MeshInstance3D, body: PSXFemaleBody, shells: Dictionary,
		rails: Dictionary, skin: CollisionSurface, slots: Array) -> void:
	var source := node.get_meta(ORIGINAL,node.mesh) as ArrayMesh
	if source == null:
		return
	if not slots.any(func(slot: String) -> bool: return shells.has(slot)):
		_restore(node)
		return
	var weights := _weights(node)
	var fitted := ArrayMesh.new()
	for i in source.get_blend_shape_count():
		fitted.add_blend_shape(source.get_blend_shape_name(i))
	fitted.set_blend_shape_mode(source.get_blend_shape_mode())
	var body_to_mesh := (body.global_transform.affine_inverse()*node.global_transform).basis.inverse()
	var changed := false
	for surface in source.get_surface_count():
		var arrays := source.surface_get_arrays(surface)
		var p := _pose_points(node,body,true,surface)
		var original: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var new_targets := source.surface_get_blend_shape_arrays(surface)
		var tris: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		var delta := PackedVector3Array()
		for pos in p:
			delta.append(_largest_tuck(pos,slots,shells,rails))
		# Coarse fabric triangles can cross a plate between their endpoints.
		# Probe the triangle interior but taper corrections at unarmored edges.
		var seeded := delta.duplicate()
		for f in range(0,tris.size(),3):
			var a := tris[f]
			var b := tris[f+1]
			var c := tris[f+2]
			var center := (p[a]+p[b]+p[c])/3.
			var need := _largest_tuck(center,slots,shells,rails)
			for j: int in [a,b,c]:
				var candidate := _largest_tuck(center.lerp(p[j],.48),slots,shells,rails)
				if candidate.length_squared()>need.length_squared():
					need = candidate
			if need.length_squared()<.000006:
				continue
			var covered := int(delta[a].length_squared()>.000004)+int(delta[b].length_squared()>.000004)+int(delta[c].length_squared()>.000004)
			for j: int in [a,b,c]:
				var strength := maxf(.25,1.-p[j].distance_to(center)*9.)
				if covered>=2 and delta[j].length_squared()>.000004:
					strength = maxf(.78,strength)
				var step := need*strength
				# Keep smooth contact with the original outward skin normal at
				# endpoints even if the face center has more clearance.
				var unit := -step.normalized()
				var skin_at_j := skin.boundary(p[j],unit,.008,.09,"")
				if is_finite(skin_at_j) and delta[j].length_squared() < .000002:
					step = -unit*minf(step.length(),maxf(0.,-skin_at_j-.0015))
				if step.length_squared() > seeded[j].length_squared():
					seeded[j] = step
		delta = seeded
		for i in p.size():
			# One bounded follow-up resolves interpolation at large angular folds.
			var more := _largest_tuck(p[i]+delta[i],slots,shells,rails)
			if delta[i].length_squared()>.000009 and more.dot(delta[i])>0.:
				delta[i] = (delta[i]+more).limit_length(.094)
		# Weld all vertices that share a seam. The same model point may have
		# different UVs/normals but must never have different tucked positions.
		var welded := {}
		for i in p.size():
			var key := Vector3i((original[i]*40000.).round())
			var other: Vector3 = welded.get(key,Vector3.ZERO)
			if delta[i].length_squared() >= other.length_squared():
				welded[key] = delta[i]
		var offsets := PackedVector3Array()
		var verts := original.duplicate()
		for i in p.size():
			var move: Vector3 = body_to_mesh*welded.get(Vector3i((original[i]*40000.).round()),Vector3.ZERO)
			offsets.append(move)
			verts[i] += move
			changed = changed or move.length_squared() > .00000025
		arrays[Mesh.ARRAY_VERTEX] = verts
		if source.get_blend_shape_mode() == Mesh.BLEND_SHAPE_MODE_NORMALIZED:
			for i in new_targets.size():
				var channel: Array = new_targets[i]
				var points: PackedVector3Array = channel[Mesh.ARRAY_VERTEX]
				for j in points.size():
					points[j] += offsets[j]
				channel[Mesh.ARRAY_VERTEX] = points
				new_targets[i] = channel
		fitted.add_surface_from_arrays(source.surface_get_primitive_type(surface),arrays,new_targets)
		fitted.surface_set_material(surface,source.surface_get_material(surface))
	if changed:
		node.set_meta(ORIGINAL,source)
		node.mesh = fitted
	elif node.mesh != source:
		node.mesh = source
	for i in weights.size():
		node.set_blend_shape_value(i,weights[i])

static func apply(body: PSXFemaleBody, eq, live: Dictionary) -> void:
	var grouped := _find_items(body,eq,live)
	var signature := []
	for id: String in eq.equipped:
		signature.append(id)
	for item: Node3D in grouped.values():
		signature.append(item.get_instance_id())
	var profile := body.get_profile()
	for key: String in FIT_KEYS:
		signature.append(profile.get(key,0))
	if body.get_meta("wardrobe_fit_signature",[]) == signature:
		return
	body.set_meta("wardrobe_fit_signature",signature)
	var shells := {}
	for slot: String in ARMOR:
		if grouped.has(slot):
			var shell := CollisionSurface.new()
			_append_node(shell,grouped[slot],body)
			shell.index()
			if shell.valid:
				shells[slot] = shell
	var processed := {}
	if shells.is_empty():
		for slot: String in TARGETS:
			var bare: Node3D = grouped.get(slot)
			if bare != null and not processed.has(bare):
				processed[bare] = true
				for part: MeshInstance3D in _meshes(bare):
					_restore(part)
		return
	var skin := CollisionSurface.new()
	for part: MeshInstance3D in _meshes(body.get_node("Geometry") as Node3D):
		if String(part.name).to_lower().ends_with("body"):
			_append_node(skin,part,body)
			break
	skin.index()
	var rails := _rails(body)
	for slot: String in TARGETS:
		var cloth: Node3D = grouped.get(slot)
		if cloth == null or processed.has(cloth):
			continue
		processed[cloth] = true
		var zones: Array = OVER[slot].duplicate()
		for other: String in TARGETS:
			if other != slot and grouped.get(other) == cloth:
				for zone: String in OVER[other]:
					if zone not in zones:
						zones.append(zone)
		var applicable := {}
		for zone: String in zones:
			if shells.has(zone):
				applicable[zone] = shells[zone]
		for part: MeshInstance3D in _meshes(cloth):
			_fit(part,body,applicable,rails,skin,zones)
