shader_type spatial;
render_mode cull_disabled,specular_disabled;
void fragment(){
	ALBEDO=COLOR.rgb;
	ROUGHNESS=.62;
}
