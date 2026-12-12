extends SceneTree
## Enforce one visual design, independently fitted to both body bases.
const FOLDER := "res://character/assets/cloaked_operator_"
const PIECES := ["helmet", "cloak", "chest_armor", "top", "bottom", "waist", "legs", "hands", "shoes"]
const COMPONENT_BYTES := {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
const ELEMENTS := {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func _doc(base: String, part: String) -> Dictionary:
	var folder := FOLDER + base
	var doc := JSON.parse_string(FileAccess.get_file_as_string(folder.path_join(part + ".gltf"))) as Dictionary
	doc["_folder"] = folder
	return doc

func _bytes(doc: Dictionary, index: int) -> PackedByteArray:
	var accessor: Dictionary = doc.accessors[index]
	var view: Dictionary = doc.bufferViews[int(accessor.bufferView)]
	var bytes := FileAccess.get_file_as_bytes(str(doc._folder).path_join(doc.buffers[int(view.buffer)].uri).simplify_path())
	var width: int = COMPONENT_BYTES[int(accessor.componentType)] * ELEMENTS[accessor.type]
	var start := int(view.get("byteOffset", 0)) + int(accessor.get("byteOffset", 0))
	var count := int(accessor.count)
	var stride := int(view.get("byteStride", width))
	if stride == width:
		return bytes.slice(start, start + count * width)
	var result := PackedByteArray()
	for i in count:
		result.append_array(bytes.slice(start + i * stride, start + i * stride + width))
	return result

func _materials(doc: Dictionary, primitive: Dictionary) -> Array:
	var mat: Dictionary = doc.materials[int(primitive.material)]
	var pbr: Dictionary = mat.get("pbrMetallicRoughness", {})
	var index := int(pbr.get("baseColorTexture", {}).get("index", -1))
	var atlas := PackedByteArray()
	if index >= 0:
		var image: Dictionary = doc.images[int(doc.textures[index].source)]
		atlas = FileAccess.get_file_as_bytes(str(doc._folder).path_join(image.uri).simplify_path())
	return [atlas, pbr.get("baseColorFactor", [1, 1, 1, 1]), pbr.get("metallicFactor", 1),
		pbr.get("roughnessFactor", 1), mat.get("doubleSided", false)]

func _run() -> void:
	for part: String in PIECES:
		var female := _doc("female", part)
		var male := _doc("male", part)
		var f_meshes: Array = female.meshes
		var m_meshes: Array = male.meshes
		check(f_meshes.size() == m_meshes.size(), part + ": same authored mesh count")
		for i in mini(f_meshes.size(), m_meshes.size()):
			var fs: Array = f_meshes[i].primitives
			var ms: Array = m_meshes[i].primitives
			check(fs.size() == ms.size(), part + ": same material partitions")
			for j in mini(fs.size(), ms.size()):
				var f: Dictionary = fs[j]
				var m: Dictionary = ms[j]
				var indices := _bytes(female, f.indices)
				var uv := _bytes(female, f.attributes.TEXCOORD_0)
				var paint := _materials(female, f)
				check(not indices.is_empty() and indices == _bytes(male, m.indices), part + ": exact same topology")
				check(not uv.is_empty() and uv == _bytes(male, m.attributes.TEXCOORD_0), part + ": exact same UV placement")
				check(not paint[0].is_empty() and paint == _materials(male, m), part + ": exact same atlas and material values")
				var pf := _bytes(female, f.attributes.POSITION)
				var pm := _bytes(male, m.attributes.POSITION)
				check(pf.size() == pm.size() and pf != pm, part + ": same points but fitted to each body")
	if failures == 0:
		print("Cloaked Operator design parity passed for all nine pieces.")
	quit(1 if failures else 0)
