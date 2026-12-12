shader_type spatial;
render_mode cull_disabled,specular_disabled;
void fragment(){
	float panel=floor(UV.y);
	vec3 fabric=panel<0.5?vec3(.032,.037,.059):(panel<1.5?vec3(.64,.57,.56):vec3(.58,.40,.15));
	ALBEDO=fabric*(.95+.05*cos(UV.x*21.0));
	ROUGHNESS=.94;
}
