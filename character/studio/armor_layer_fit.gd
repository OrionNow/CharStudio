extends RefCounted
## Body-local geometry fitting. Work inside-out and keep imported mesh resources
## immutable. Copies preserve UVs, indices, materials and blend-shape channels.
## The fitter reacts to equips and authored pose/body controls, not every frame.

const TARGETS := ["chest_armor", "shoulders", "arms", "legs", "coat"]
const UNDER := {
	"chest_armor": ["underwear_top", "top"],
	"shoulders": ["underwear_top", "top"],
	"arms": ["underwear_top", "top"],
	"legs": ["underwear_bottom", "bottom"],
	"coat": ["underwear_top", "underwear_bottom", "top", "bottom", "waist", "chest_armor", "shoulders", "arms", "legs"],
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

	func clearance(p: Vector3, d: Vector3, margin: float, zone: String) -> float:
		var max_lift := (.105 if p.y>.94 and absf(p.x)<.18 else .064) if zone == "coat" else .055
		var start := p+d*max_lift
		var end := p-d*.026
		if not valid or not bounds.intersects_segment(start,end):
			return 0.
		var largest := 0.
		var last := Vector3i(99999,99999,99999)
		var visited := {}
		for i in 7:
			var cell := Vector3i((start.lerp(end, float(i)/6.)/CELL).floor())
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
				# Ignore backs of layers and remote limbs across slim panels.
				var n := (normals[faces[f]]+normals[faces[f+1]]+normals[faces[f+2]]).normalized()
				if n.dot(d)<.16:
					continue
				if zone == "legs" and absf(p.x)>.019 and p.x*hit.x<0.:
					continue
				if zone == "chest_armor" and absf(hit.x)>maxf(.167,absf(p.x)+.029):
					continue
				largest = maxf(largest, (hit-p).dot(d) + margin)
		return minf(largest,max_lift)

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

static func _track(p: Vector3, d: Vector3, slot: String, rails: Dictionary) -> Vector3:
	const ANGLES := 12.
	const STEP := .048
	var side := 1 if p.x > 0. else -1
	var region := 0
	var along := p.y
	var angle := atan2(d.z,d.x)
	if slot == "legs":
		region = side
	elif slot in ["arms","shoulders","coat"] and absf(p.x) > .15:
		var line: PackedVector3Array = rails.get("arm%d"%side,PackedVector3Array())
		if line.size() >= 2:
			var near := _closest(p,line,line[0])
			if slot != "coat" or p.distance_to(near)<.145:
				region = side*2
				var axis := (line[-1]-line[0]).normalized()
				along = (p-line[0]).dot(axis)
				var lateral := axis.cross(Vector3.FORWARD).normalized()
				angle = atan2(d.z,d.dot(lateral))
	return Vector3(fposmod(angle/TAU*ANGLES,ANGLES),along/STEP,float(region))

static func _cage(p: PackedVector3Array, rays: PackedVector3Array, push: PackedFloat32Array, slot: String, rails: Dictionary) -> PackedFloat32Array:
	# A sparse cylindrical cage makes a plate move as a shell rather than
	# pushing each triangle corner independently through neighbouring folds.
	var seeds := {}
	var tracks := PackedVector3Array()
	for i in p.size():
		var track := _track(p[i],rays[i],slot,rails)
		tracks.append(track)
		if push[i]>.003:
			var key := Vector3i(posmod(roundi(track.x),12),roundi(track.y),int(track.z))
			seeds[key] = maxf(float(seeds.get(key,0.)),push[i])
	var field := {}
	for key: Vector3i in seeds:
		for da in range(-3,4):
			for dh in range(-3,4):
				var value := float(seeds[key])-Vector2(da*.011,dh*.011).length()
				if value <= 0.:
					continue
				var cell := Vector3i(posmod(key.x+da,12),key.y+dh,key.z)
				field[cell] = maxf(float(field.get(cell,0.)),value)
	var result := PackedFloat32Array()
	for i in tracks.size():
		var t := tracks[i]
		var a := floori(t.x)
		var y := floori(t.y)
		var code := int(t.z)
		var q0 := lerpf(float(field.get(Vector3i(a,y,code),0.)),
			float(field.get(Vector3i(posmod(a+1,12),y,code),0.)),t.x-a)
		var q1 := lerpf(float(field.get(Vector3i(a,y+1,code),0.)),
			float(field.get(Vector3i(posmod(a+1,12),y+1,code),0.)),t.x-a)
		var cape := lerpf(q0,q1,t.y-y)
		# Coats need full measured clearance over rigid plates. Use the smooth
		# cage for lapped edges, but do not average that depth back into armor.
		var retention := 1. if slot == "coat" and p[i].y>.95 and absf(p[i].x)<.155 else .86
		result.append(maxf(push[i]*retention,cape))
	return result

static func _fit(node: MeshInstance3D, body: PSXFemaleBody, target: String, over: CollisionSurface, rails: Dictionary) -> void:
	var source := node.get_meta(ORIGINAL, node.mesh) as ArrayMesh
	if source == null:
		return
	var weights := _weights(node)
	if not over.valid:
		if node.mesh != source:
			node.mesh = source
			for i in weights.size():
				node.set_blend_shape_value(i,weights[i])
		return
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
		var push := PackedFloat32Array()
		var rays := PackedVector3Array()
		var margin := .010 if target == "coat" else .008
		for point in p:
			var ray := _ray(point,target,rails)
			rays.append(ray)
			var requirement := over.clearance(point,ray,margin,target)
			push.append(requirement if requirement>.003 else 0.)
		# Low-poly plate centers cross the garment even when corners clear.
		# Probe the center and edge midpoints, raising the connected corners.
		for f in range(0,tris.size(),3):
			var a := tris[f]
			var b := tris[f+1]
			var c := tris[f+2]
			var center := (p[a]+p[b]+p[c])/3.
			var need := over.clearance(center,_ray(center,target,rails),margin,target)
			for j in [a,b,c]:
				var on_face: Vector3 = p[j].lerp(center,.50)
				need = maxf(need,over.clearance(on_face,_ray(on_face,target,rails),margin,target))
			if need>.003:
				for j: int in [a,b,c]:
					push[j] = maxf(push[j],need)
		# A second, bounded fit on the moved triangles catches residual contact
		# on large facets. Keep the original local axis so repeated fits do not
		# slowly walk a front opening toward the opposite side or change art.
		var relaxed := push.duplicate()
		for f in range(0,tris.size(),3):
			var a := tris[f]
			var b := tris[f+1]
			var c := tris[f+2]
			var center := (p[a]+rays[a]*push[a]+p[b]+rays[b]*push[b]+p[c]+rays[c]*push[c])/3.
			var need := over.clearance(center,_ray(center,target,rails),margin*.8,target)
			if need>.004:
				for j: int in [a,b,c]:
					var limit := (.116 if p[j].y>.94 and absf(p[j].x)<.18 else .065) if target=="coat" else .067
					relaxed[j] = maxf(relaxed[j],minf(push[j]+need,limit))
		push = relaxed
		# Preserve attached seams (UV/normal duplicates) and keep plate facets
		# coherent. The capped slope prevents isolated spike vertices.
		var welded := {}
		for i in p.size():
			var key := Vector3i((original[i]*40000.).round())
			welded[key] = maxf(float(welded.get(key,0.)),push[i])
		for _step in 2:
			var next := push.duplicate()
			for f in range(0,tris.size(),3):
				for corner in 3:
					var a := tris[f+corner]
					var b := tris[f+(corner+1)%3]
					var falloff := p[a].distance_to(p[b])*.26
					next[a] = maxf(next[a],push[b]-falloff)
					next[b] = maxf(next[b],push[a]-falloff)
			push = next
			for i in p.size():
				var key := Vector3i((original[i]*40000.).round())
				welded[key] = maxf(float(welded.get(key,0.)),push[i])
			for i in p.size():
				push[i] = float(welded[Vector3i((original[i]*40000.).round())])
		push = _cage(p,rays,push,target,rails)
		# Same point on a UV seam must still receive the same displacement.
		for i in p.size():
			var key := Vector3i((original[i]*40000.).round())
			welded[key] = maxf(float(welded.get(key,0.))*.84,push[i])
		for i in p.size():
			push[i] = maxf(push[i],float(welded[Vector3i((original[i]*40000.).round())]))
		var offset := PackedVector3Array()
		var verts := original.duplicate()
		for i in p.size():
			var delta := body_to_mesh*(rays[i]*push[i])
			offset.append(delta)
			verts[i] += delta
			changed = changed or push[i]>.0004
		arrays[Mesh.ARRAY_VERTEX] = verts
		if source.get_blend_shape_mode() == Mesh.BLEND_SHAPE_MODE_NORMALIZED:
			for i in new_targets.size():
				var channel: Array = new_targets[i]
				var points: PackedVector3Array = channel[Mesh.ARRAY_VERTEX]
				for j in points.size():
					points[j] += offset[j]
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
	if not TARGETS.any(func(slot: String) -> bool: return grouped.has(slot)):
		return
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
	var rails := _rails(body)
	for slot: String in TARGETS:
		if not grouped.has(slot):
			continue
		var node: Node3D = grouped[slot]
		var shell := CollisionSurface.new()
		var sources := {}
		for inner: String in UNDER[slot]:
			# A coat-mounted crossbelt is outside the coat, not a garment
			# underneath it. Fit that accessory after the coat is finished.
			if slot == "coat" and inner == "waist" and eq.entry(eq.owner_of("waist")).get("requires_visible","") == eq.owner_of("coat"):
				continue
			var n: Node3D = grouped.get(inner)
			if n != null and n != node and not sources.has(n):
				_append_node(shell,n,body)
				sources[n]=true
		shell.index()
		for part: MeshInstance3D in _meshes(node):
			_fit(part,body,slot,shell,rails)

	if grouped.has("coat") and grouped.has("waist") and eq.entry(eq.owner_of("waist")).get("requires_visible","") == eq.owner_of("coat"):
		var coat_surface := CollisionSurface.new()
		_append_node(coat_surface,grouped["coat"],body)
		coat_surface.index()
		for part: MeshInstance3D in _meshes(grouped["waist"]):
			_fit(part,body,"waist",coat_surface,rails)
