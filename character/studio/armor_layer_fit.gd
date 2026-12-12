extends RefCounted
## Seat armor against the posed body first, then fit fabric under it.
## Clothing cannot inflate armor. Geometry outside the plate footprint keeps
## its cut. Changes are rebuilt from the source, not accumulated.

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
# The gap is measured from the visible face, not an oversized proxy.
# These limits are shared by present and future armors in each slot.
const FABRIC_BELOW_FACE := .004
# Shin straps can ride across several coarse trouser faces; a little more
# tuck room prevents the same trouser edge breaking through both plates.
const LEG_FABRIC_BELOW_FACE := .0065
const FABRIC_ABOVE_SKIN := .0015
const TUCK_REACH := {"chest_armor": .084, "shoulders": .057, "arms": .059, "legs": .082}
const ARMOR_ORIGINAL := &"wardrobe_original_armor"
const ARMOR_SEAT_KEY := &"wardrobe_armor_seat_key"
# Air allowance before an authored armor surface starts moving in. Raised
# faceted relief is partly retained; thigh kit can carry intentional pockets.
const SEAT_AIR := {"chest_armor": .018, "shoulders": .018, "arms": .013, "legs": .022}
const SEAT_LIMIT := {"chest_armor": .040, "shoulders": .029, "arms": .022, "legs": .027}
const FACE_PROBES := [
	Vector3(.3333333,.3333333,.3333333),
	Vector3(.72,.14,.14), Vector3(.14,.72,.14), Vector3(.14,.14,.72),
	Vector3(.48,.48,.04), Vector3(.04,.48,.48), Vector3(.48,.04,.48),
]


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
	var source := (node.get_meta(ORIGINAL,node.get_meta(ARMOR_ORIGINAL,node.mesh)) if original else node.mesh) as ArrayMesh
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
			var n: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL] if arrays[Mesh.ARRAY_NORMAL] != null else PackedVector3Array()
			if n.size() != v.size():
				n = _fallback_normals(v,tris)
			else:
				var basis := (body.global_transform.affine_inverse()*node.global_transform).basis.inverse().transposed()
				for i in n.size():
					n[i] = (basis*n[i]).normalized()
			c.append(v,tris,n)

static func _fallback_normals(points: PackedVector3Array, faces: PackedInt32Array) -> PackedVector3Array:
	# Runtime-created or future imported meshes may not carry normals.
	# Godot uses clockwise winding; accumulate area-weighted face normals.
	var result := PackedVector3Array()
	result.resize(points.size())
	for i in range(0,faces.size()-2,3):
		var a := faces[i]
		var b := faces[i+1]
		var c := faces[i+2]
		var n := (points[c]-points[a]).cross(points[b]-points[a])
		result[a] += n
		result[b] += n
		result[c] += n
	for i in result.size():
		result[i] = result[i].normalized()
	return result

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
	var max_depth: float = TUCK_REACH[zone]
	var surface := shell.boundary(point,dir,.036,max_depth,zone)
	var margin := LEG_FABRIC_BELOW_FACE if zone == "legs" else FABRIC_BELOW_FACE
	if not is_finite(surface) or surface>=margin:
		return Vector3.ZERO
	# At an actual occluded point, the rigid shell is the controlling boundary.
	# Avoid a full-shell contraction; only inward points with armor in front
	# of their target ray move.
	var need := clampf(margin-surface,0.,max_depth)
	return -dir*need

static func _on_sleeve(p: Vector3, rails: Dictionary) -> bool:
	if absf(p.x)<.149:
		return false
	var side := 1 if p.x>=0. else -1
	var arm := _closest(p,rails.get("arm%d"%side,PackedVector3Array()),Vector3(side*.20,p.y,p.z))
	return absf(p.x)>=absf(arm.x)-.056 and p.distance_squared_to(arm)<.011025

static func _largest_tuck(p: Vector3, slots: Array, shells: Dictionary, rails: Dictionary) -> Vector3:
	var best := Vector3.ZERO
	for zone: String in slots:
		if not shells.has(zone):
			continue
		var shell: CollisionSurface = shells[zone]
		if not shell.bounds.grow(.082).has_point(p):
			continue
		if zone == "chest_armor" and _on_sleeve(p,rails):
			# The torso ray crosses the arm in a close idle pose. Its hit
			# on a chest rig is not plate coverage of the sleeve.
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

static func _outer_seam(p: Vector3, slots: Array, shells: Dictionary, rails: Dictionary) -> Vector3:
	# A coat stays outside the seated armor. Nudge the actual contacting
	# fabric, not the whole coat and never the armor. Leave large or open
	# gaps alone; this is a seam allowance rather than a coat rescale.
	var best := Vector3.ZERO
	for slot: String in slots:
		var shell: CollisionSurface = shells.get(slot)
		if shell == null or not shell.bounds.grow(.016).has_point(p):
			continue
		var dir := _ray(p,slot,rails)
		var h := shell.boundary(p,dir,.014,.005,slot)
		if is_finite(h) and h>-.0007:
			var extra := clampf(.0016+h,0.,.010)
			if extra>best.length():
				best = dir*extra
	return best

static func _within_skin(point: Vector3, delta: Vector3, skin: CollisionSurface,
		shells: Dictionary = {}, slots: Array = []) -> Vector3:
	# Protect the visible portion of the garment at the edge of each plate.
	if delta.length_squared() < .00000004:
		return Vector3.ZERO
	var outward := -delta.normalized()
	var depth := skin.boundary(point,outward,.008,.10,"")
	if not is_finite(depth):
		return delta
	var limit := maxf(0.,-depth-FABRIC_ABOVE_SKIN)
	if delta.length() <= limit or slots.is_empty():
		return -outward*minf(delta.length(),limit)
	# At the center of a solid plate there is no exposed garment edge.
	# Permit a shallow, hidden inset there so very tight shells do not pin
	# the cloth against the plate. Detached ribs, seams and open strap
	# edges fail the four-sided coverage check and keep the skin floor.
	var forward := Vector3.UP.cross(outward).normalized()
	if forward.length_squared() < .001:
		forward = Vector3.RIGHT
	var across := outward.cross(forward).normalized()
	for slot: String in slots:
		var shell: CollisionSurface = shells.get(slot)
		if shell == null:
			continue
		var face := shell.boundary(point,outward,.014,.098,slot)
		if not is_finite(face) or face<depth+.0012:
			continue
		var solid := true
		for d: Vector3 in [forward,-forward,across,-across]:
			var hit := shell.boundary(point+d*.007,outward,.017,.098,slot)
			if not is_finite(hit) or absf(hit-face)>.013:
				solid = false
				break
		if solid:
			limit = maxf(limit, -depth+(.008 if slot=="legs" else .005))
	return -outward*minf(delta.length(),limit)

# A coarse sleeve or trouser triangle can hit the body between otherwise
# safe endpoints. Reserve clearance across these faces, not just vertices.
# Hidden plate interiors may still overlap the skin by the small tuck margin.
static func _fabric_face_guard(p: PackedVector3Array, rest: PackedVector3Array,
		tris: PackedInt32Array, delta: PackedVector3Array, direct: PackedVector3Array,
		skin: CollisionSurface, shells: Dictionary, slots: Array, rails: Dictionary = {}) -> void:
	var safety := {}
	var upper := slots != ["legs"]
	for f in range(0,tris.size(),3):
		var a := tris[f]
		var b := tris[f+1]
		var c := tris[f+2]
		if maxf(delta[a].length_squared(),maxf(delta[b].length_squared(),delta[c].length_squared())) < .000009:
			continue
		if upper and maxf(absf(p[a].x),maxf(absf(p[b].x),absf(p[c].x)))<.142:
			continue
		var scale := 1.
		for j in 4:
			var w: Vector3 = FACE_PROBES[j]
			var step := delta[a]*w.x+delta[b]*w.y+delta[c]*w.z
			var length := step.length()
			if length < .0025:
				continue
			var center := p[a]*w.x+p[b]*w.y+p[c]*w.z
			var safe_length := length
			if upper:
				if absf(center.x)<.142:
					continue
				# The added guard is for sleeves, not the torso. In an A-pose
				# follow the live upper arm outwards rather than spreading a
				# fabric adjustment across the chest and its narrow straps.
				var side := 1 if center.x>=0. else -1
				var arm := _closest(center,rails.get("arm%d"%side,PackedVector3Array()),Vector3(side*.20,center.y,center.z))
				if absf(center.x)<absf(arm.x)-.063 or center.distance_squared_to(arm)>.0144:
					continue
				var depth := skin.boundary(center,-step/length,.008,.10,"")
				if not is_finite(depth):
					continue
				safe_length = maxf(0.,-depth-FABRIC_ABOVE_SKIN)
				if safe_length+.001>=length:
					continue
				# Do not let an already-covered sample ease the tuck. The
				# sleeve correction is for exposed fabric outside plate faces.
				var at := center+step
				var covered := false
				for zone: String in slots:
					var shell: CollisionSurface = shells.get(zone)
					if shell != null and shell.bounds.grow(.03).has_point(at):
						var hit := shell.boundary(at,_ray(at,zone,rails),.032,.008,zone)
						if is_finite(hit):
							covered = true
							break
				if covered:
					continue
			else:
				safe_length = _within_skin(center,step,skin,shells,slots).length()
			scale = minf(scale,minf(1.,(safe_length+.001)/length))
		if scale < 1.:
			for i: int in [a,b,c]:
				# A sleeve triangle can span the edge of a shoulder plate.
				# Its plate-facing corner still controls part of the exposed
				# triangle, so limit its pull too when that face crosses skin.
				var edge := 1.-smoothstep(.001,.008,direct[i].length())
				if upper:
					edge = lerpf(.4,1.,edge)
				if edge > .001:
					var k := Vector3i((rest[i]*40000.).round())
					safety[k] = minf(safety.get(k,1.),lerpf(1.,scale,edge))
	for i in delta.size():
		delta[i] *= safety.get(Vector3i((rest[i]*40000.).round()),1.)


static func _restore(node: MeshInstance3D) -> void:
	var source := node.get_meta(ORIGINAL,null) as ArrayMesh if node.has_meta(ORIGINAL) else null
	if source == null or node.mesh == source:
		return
	var weights := _weights(node)
	node.mesh = source
	for i in weights.size():
		node.set_blend_shape_value(i,weights[i])

static func _fit(node: MeshInstance3D, body: PSXFemaleBody, shells: Dictionary,
		rails: Dictionary, skin: CollisionSurface, slots: Array, outer: bool = false) -> void:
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
	var torso_plate_only := not outer and shells.has("chest_armor") and not (shells.has("shoulders") or shells.has("arms"))
	for surface in source.get_surface_count():
		var arrays := source.surface_get_arrays(surface)
		var p := _pose_points(node,body,true,surface)
		var original: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var new_targets := source.surface_get_blend_shape_arrays(surface)
		var primitive := source.surface_get_primitive_type(surface)
		if primitive != Mesh.PRIMITIVE_TRIANGLES:
			fitted.add_surface_from_arrays(primitive,arrays,new_targets)
			fitted.surface_set_material(fitted.get_surface_count()-1,source.surface_get_material(surface))
			continue
		var tris: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		if tris.is_empty():
			tris.resize(p.size())
			for i in p.size():
				tris[i] = i
		var delta := PackedVector3Array()
		for pos in p:
			delta.append(_outer_seam(pos,slots,shells,rails) if outer else _largest_tuck(pos,slots,shells,rails))
		# Coarse fabric triangles can cross a plate between their endpoints.
		# Probe the triangle interior but taper corrections at unarmored edges.
		var direct := delta.duplicate()
		var seeded := delta.duplicate()
		for f in range(0,tris.size(),3):
			var a := tris[f]
			var b := tris[f+1]
			var c := tris[f+2]
			var center := (p[a]+p[b]+p[c])/3.
			var need := _outer_seam(center,slots,shells,rails) if outer else _largest_tuck(center,slots,shells,rails)
			for j: int in [a,b,c]:
				var at := center.lerp(p[j],.48)
				var candidate := _outer_seam(at,slots,shells,rails) if outer else _largest_tuck(at,slots,shells,rails)
				if candidate.length_squared()>need.length_squared():
					need = candidate
			if need.length_squared()<.000006:
				continue
			var covered := int(delta[a].length_squared()>.000004)+int(delta[b].length_squared()>.000004)+int(delta[c].length_squared()>.000004)
			for j: int in [a,b,c]:
				# Do not propagate a chest-only face correction over the
				# shared torso/sleeve seam onto the unarmored arm.
				if torso_plate_only and _on_sleeve(p[j],rails):
					continue
				var strength := maxf(.25,1.-p[j].distance_to(center)*9.)
				if covered>=2 and delta[j].length_squared()>.000004:
					strength = maxf(.78,strength)
				# Prefer the vertex's own ray; a chest probe must not drag the
				# neighboring sleeve sideways while tucking the same triangle.
				var direction := delta[j].normalized() if delta[j].length_squared() > .00000025 else need.normalized()
				var step := direction*need.length()*strength
				if not outer:
					step = _within_skin(p[j],step,skin)
				if step.length_squared() > seeded[j].length_squared():
					seeded[j] = step
		delta = seeded
		for i in p.size():
			# One bounded follow-up resolves interpolation at large angular folds.
			var at := p[i]+delta[i]
			var more := _outer_seam(at,slots,shells,rails) if outer else _largest_tuck(at,slots,shells,rails)
			if delta[i].length_squared()>.000009 and more.dot(delta[i])>0.:
				delta[i] = (delta[i]+more).limit_length(.010 if outer else .084)
			if outer:
				delta[i] = delta[i].limit_length(.010)
			else:
				delta[i] = _within_skin(p[i],delta[i],skin,shells,slots)
		# Weld all vertices that share a seam. The same model point may have
		# different UVs/normals but must never have different tucked positions.
		var welded := {}
		for i in p.size():
			var key := Vector3i((original[i]*40000.).round())
			var other: Vector3 = welded.get(key,Vector3.ZERO)
			if delta[i].length_squared() >= other.length_squared():
				welded[key] = delta[i]
		for i in p.size():
			delta[i] = welded.get(Vector3i((original[i]*40000.).round()),Vector3.ZERO)
		if not outer and (slots == ["legs"] or shells.has("shoulders") or shells.has("arms")):
			_fabric_face_guard(p,original,tris,delta,direct,skin,shells,slots,rails)
		var offsets := PackedVector3Array()
		var verts := original.duplicate()
		for i in p.size():
			var move: Vector3 = body_to_mesh*delta[i]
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

static func _seat_surface(points: PackedVector3Array, rest: PackedVector3Array, faces: PackedInt32Array,
		skin: CollisionSurface, slot: String, rails: Dictionary, air: float) -> PackedVector3Array:
	var dirs := PackedVector3Array()
	var pull := PackedFloat32Array()
	var cap := PackedFloat32Array()
	var welded := {}
	var weld_ids := PackedInt32Array()
	for i in points.size():
		var key := Vector3i((rest[i]*40000.).round())
		if welded.has(key):
			weld_ids.append(welded[key])
			continue
		var idx := dirs.size()
		welded[key] = idx
		weld_ids.append(idx)
		var point := points[i]
		var direction := _ray(point,slot,rails)
		var clearance := -skin.boundary(point,direction,.009,.139,slot)
		dirs.append(direction)
		if not is_finite(clearance) or clearance <= 0.:
			# An intentional join or a ray without a reliable support.
			pull.append(0.)
			cap.append(0.)
			continue
		cap.append(maxf(0.,clearance-air))
		pull.append(minf(SEAT_LIMIT[slot],maxf(0.,clearance-air)*.67))
	# Relax depth, not positions. Shared vertices and UV islands stay welded;
	# bright rim/bevel triangles are not turned into a stretched seam.
	var edges := {}
	for f in range(0,faces.size(),3):
		for k in 3:
			var i := weld_ids[faces[f+k]]
			var j := weld_ids[faces[f+(k+1)%3]]
			if i == j:
				continue
			var key := Vector2i(mini(i,j),maxi(i,j))
			if not edges.has(key):
				edges[key] = true
	for iteration in 2:
		var sums := PackedFloat32Array()
		var counts := PackedFloat32Array()
		sums.resize(pull.size())
		counts.resize(pull.size())
		for edge: Vector2i in edges:
			# Do not bleed over into a fundamentally different body normal.
			var weight := maxf(0.,dirs[edge.x].dot(dirs[edge.y]))
			sums[edge.x] += pull[edge.y]*weight
			sums[edge.y] += pull[edge.x]*weight
			counts[edge.x] += weight
			counts[edge.y] += weight
		var next := pull.duplicate()
		for i in pull.size():
			if counts[i]>0.:
				next[i] = minf(minf(cap[i],SEAT_LIMIT[slot]),lerpf(pull[i],sums[i]/counts[i],.32))
		pull = next
	# Vertices alone are not sufficient: broad PSX triangles may bridge a
	# curved shoulder, back or bust. Reserve the skin clearance at face
	# samples as well so a safe-looking corner cannot pull the middle inside.
	var safety := PackedFloat32Array()
	safety.resize(pull.size())
	safety.fill(1.)
	for f in range(0,faces.size(),3):
		var va := faces[f]
		var vb := faces[f+1]
		var vc := faces[f+2]
		var i := weld_ids[va]
		var j := weld_ids[vb]
		var k := weld_ids[vc]
		if maxf(pull[i],maxf(pull[j],pull[k])) < .001:
			continue
		var a := points[va]
		var b := points[vb]
		var c := points[vc]
		var scale := 1.
		var count := FACE_PROBES.size() if maxf(a.distance_squared_to(b),maxf(a.distance_squared_to(c),b.distance_squared_to(c))) > .0016 else 4
		for n in count:
			var w: Vector3 = FACE_PROBES[n]
			var delta := -dirs[i]*pull[i]*w.x-dirs[j]*pull[j]*w.y-dirs[k]*pull[k]*w.z
			if delta.length_squared() < .00000064:
				continue
			var point := a*w.x+b*w.y+c*w.z
			var outward := _ray(point,slot,rails)
			var along := -delta.dot(outward)
			if along <= .0003:
				continue
			var depth := skin.boundary(point,outward,.021,.145,slot)
			if not is_finite(depth):
				continue
			# If the authored face already intersects skin, this fallback
			# leaves it alone rather than pushing a larger region inward.
			scale = minf(scale,clampf((-depth-.004)/along,0.,1.))
		safety[i] = minf(safety[i],scale)
		safety[j] = minf(safety[j],scale)
		safety[k] = minf(safety[k],scale)
	var result := PackedVector3Array()
	for idx: int in weld_ids:
		result.append(-dirs[idx]*pull[idx]*safety[idx])
	return result

static func _seat(node: MeshInstance3D, body: PSXFemaleBody, skin: CollisionSurface,
		slot: String, rails: Dictionary, air: float, pose_key: Array) -> void:
	var source := node.get_meta(ARMOR_ORIGINAL,node.mesh) as ArrayMesh
	if source == null or node.get_meta(ARMOR_SEAT_KEY,[]) == pose_key:
		return
	node.set_meta(ARMOR_SEAT_KEY,pose_key)
	var weights := _weights(node)
	var fitted := ArrayMesh.new()
	for i in source.get_blend_shape_count():
		fitted.add_blend_shape(source.get_blend_shape_name(i))
	fitted.set_blend_shape_mode(source.get_blend_shape_mode())
	var to_mesh := (body.global_transform.affine_inverse()*node.global_transform).basis.inverse()
	var changed := false
	# Solve all material surfaces together. Imported hard normals and atlas
	# seams can duplicate a position across surfaces, not just within one.
	var all_points := PackedVector3Array()
	var all_rest := PackedVector3Array()
	var faces := PackedInt32Array()
	var starts := PackedInt32Array()
	for surface in source.get_surface_count():
		starts.append(-1)
		if source.surface_get_primitive_type(surface) != Mesh.PRIMITIVE_TRIANGLES:
			continue
		var arrays := source.surface_get_arrays(surface)
		var start := all_points.size()
		starts[surface] = start
		var rest: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		all_rest.append_array(rest)
		all_points.append_array(_pose_points(node,body,true,surface))
		var ids: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		if ids.is_empty():
			for i in rest.size():
				faces.append(start+i)
		else:
			for i in ids:
				faces.append(start+i)
	var solved := _seat_surface(all_points,all_rest,faces,skin,slot,rails,air)
	for surface in source.get_surface_count():
		var arrays := source.surface_get_arrays(surface)
		var morphs := source.surface_get_blend_shape_arrays(surface)
		var rest: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		if starts[surface] >= 0:
			var off := solved.slice(starts[surface],starts[surface]+rest.size())
			var seated := rest.duplicate()
			for i in off.size():
				off[i] = to_mesh*off[i]
				seated[i] += off[i]
				changed = changed or off[i].length_squared() > .00000025
			arrays[Mesh.ARRAY_VERTEX] = seated
			if source.get_blend_shape_mode() == Mesh.BLEND_SHAPE_MODE_NORMALIZED:
				for target: Array in morphs:
					var verts: PackedVector3Array = target[Mesh.ARRAY_VERTEX]
					if verts.size() == off.size():
						for i in verts.size():
							verts[i] += off[i]
						target[Mesh.ARRAY_VERTEX] = verts
		fitted.add_surface_from_arrays(source.surface_get_primitive_type(surface),arrays,morphs)
		fitted.surface_set_material(surface,source.surface_get_material(surface))
	if changed:
		node.set_meta(ARMOR_ORIGINAL,source)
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
	var pose_key := []
	for key: String in FIT_KEYS:
		pose_key.append(profile.get(key,0))
	signature.append_array(pose_key)
	if body.get_meta("wardrobe_fit_signature",[]) == signature:
		return
	body.set_meta("wardrobe_fit_signature",signature)
	var processed := {}
	if not ARMOR.any(func(slot: String) -> bool: return grouped.has(slot)):
		for slot: String in TARGETS + ["coat"]:
			var bare: Node3D = grouped.get(slot)
			if bare != null and not processed.has(bare):
				processed[bare] = true
				for part: MeshInstance3D in _meshes(bare):
					_restore(part)
		return
	# Use the same underlying body surface for all slot solves. Results do
	# not depend on the order or size of whatever top/bottom was equipped.
	var skin := CollisionSurface.new()
	for part: MeshInstance3D in _meshes(body.get_node("Geometry") as Node3D):
		if String(part.name).to_lower().ends_with("body"):
			_append_node(skin,part,body)
			break
	skin.index()
	var rails := _rails(body)
	var shells := {}
	for slot: String in ARMOR:
		if not grouped.has(slot):
			continue
		var item: Dictionary = eq.entry(eq.owner_of(slot))
		# Allow intentional separate utility geometry to reserve more air
		# without changing the solver for a single outfit combination.
		var air := clampf(float(item.get("armor_clearance_m",SEAT_AIR[slot])),.006,.045)
		var seat_key := pose_key + [slot,air]
		for part: MeshInstance3D in _meshes(grouped[slot]):
			_seat(part,body,skin,slot,rails,air,seat_key)
		var shell := CollisionSurface.new()
		_append_node(shell,grouped[slot],body)
		shell.index()
		if shell.valid:
			shells[slot] = shell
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
	var coat: Node3D = grouped.get("coat")
	if coat != null and not processed.has(coat):
		for part: MeshInstance3D in _meshes(coat):
			_fit(part,body,shells,rails,skin,ARMOR,true)
