extends RefCounted
## The Mech Game eyelid paint and timing, applied to an editor-only shader variant.
## Keep the source appearance shader pristine for callers that supply their own pose shader.

const LIDS := """
uniform float studio_blink = 0.0;
vec2 studio_shift_eye(vec2 pixel, float mid) {
	if (studio_blink<=.001 || pixel.y<33.0 || pixel.y>57.0) { return pixel; }
	float squeeze=max(.12,1.0-.84*studio_blink);
	// Sample only this style's eyelid tile, never the brows or the next tile.
	float row=floor(mid+(pixel.y-mid)/squeeze);
	return vec2(pixel.x,clamp(row,33.0,57.0));
}
vec3 studio_paint_eye(vec3 base, vec3 eye, float alpha, vec2 px, float mid) {
	float close=smoothstep(.55,.96,studio_blink);
	base=mix(base,eye,alpha*(1.0-close));
	float center=px.x<40.0 ? 22.5 : 56.5;
	float half_span=male_model ? 9.0 : 10.2;
	float t=(px.x-center)/half_span;
	float at_y=mid-.66*(1.0-min(1.0,t*t));
	float lid=(1.0-smoothstep(.58,1.23,abs(px.y+.5-at_y)))*(1.0-smoothstep(.87,1.10,abs(t)));
	vec3 pigment=mix(base,vec3(.042,.024,.028),male_model ? .86 : .93);
	return mix(base,pigment,lid*close);
}
"""

static var _variants := {}
var blink := 0.0
var _standing := false
var _rng := RandomNumberGenerator.new()
var _wait := 0.0
var _blink_age := 0.0
var _blink_duration := .14
var _second_blink := false

func _init() -> void:
	_rng.randomize()

func step(delta: float, standing: bool) -> float:
	if not standing:
		_standing = false
		blink = 0.0
		return blink
	if not _standing:
		_standing = true
		_wait = _rng.randf_range(1.3, 4.8)
		_blink_age = 0.0
		_second_blink = false
	if delta > 0.0:
		_advance(delta)
	return blink

static func material_shader(source: Shader) -> Shader:
	if _variants.has(source):
		return _variants[source]
	var code := source.code
	var painter := code.find("vec4 painted_eye(")
	if painter == -1 or not code.contains("vec3 shade_male_donor("):
		push_warning("Standing blink could not find the body face shader.")
		return source
	var patches := {
		"(pixel + tile + 0.5) / 256.0": "(studio_shift_eye(pixel,46.0) + tile + 0.5) / 256.0",
		"(pixel+cell+vec2(.5))/256.0": "(studio_shift_eye(pixel,45.0)+cell+vec2(.5))/256.0",
		"makeup_style == 1 && pixel.y": "makeup_style == 1 && studio_blink < .32 && pixel.y",
		"base = mix(base, recolored, eye.a);": "base=studio_paint_eye(base,recolored,eye.a,pixel,46.0);",
		"base = mix(base,eye.rgb*mix(vec3(1.0),(eye_tint.rgb*vec3(.7758,.8500,.8294))/max(eye_base.rgb,vec3(.01)),iris),eye.a);":
			"base=studio_paint_eye(base,eye.rgb*mix(vec3(1.0),(eye_tint.rgb*vec3(.7758,.8500,.8294))/max(eye_base.rgb,vec3(.01)),iris),eye.a,pixel,45.0);",
	}
	code = code.insert(painter, LIDS)
	for original: String in patches:
		if code.count(original) != 1:
			push_warning("Standing blink could not identify a unique eye shader channel.")
			return source
		code = code.replace(original, patches[original])
	var variant := Shader.new()
	variant.code = code
	_variants[source] = variant
	return variant

func _advance(delta: float) -> void:
	if _wait > 0.0:
		_wait -= delta
		blink = 0.0
		if _wait > 0.0:
			return
		_blink_duration = _rng.randf_range(.118, .184)
		_blink_age = 0.0
	_blink_age += delta
	var progress := _blink_age / _blink_duration
	if progress >= 1.0:
		blink = 0.0
		if not _second_blink and _rng.randf() < .13:
			_wait = _rng.randf_range(.15, .25)
			_second_blink = true
		else:
			_wait = _rng.randf_range(2.1, 6.4)
			_second_blink = false
		return
	blink = smoothstep(.0, .39, progress) * (1.0 - smoothstep(.49, 1.0, progress))
