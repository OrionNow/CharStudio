shader_type spatial;
render_mode cull_disabled, specular_disabled;
uniform int style=0;
uniform sampler2D cloth_atlas : source_color, filter_linear, repeat_disable;
uniform bool trouser_braid=false;
uniform bool boot = false;
void fragment(){
	vec2 p=UV*128.0;
	vec3 color;
	if (style>=2) {
		bool back=p.x>155.0;
		float x=p.x-(back?300.0:0.0);
		vec2 texel=vec2(x+128.5+(back?256.0:0.0),p.y-133.5);
		color=texture(cloth_atlas,texel/512.0).rgb;
		if(trouser_braid){
			float stripe=(1.0-smoothstep(1.6,2.4,abs(UV2.x)))*smoothstep(3.0,6.0,UV2.y);
			color=mix(color,vec3(.44,.30,.12),stripe);
		}
	} else if (boot) {
		color=mix(vec3(0.07,0.052,0.047),vec3(0.122,0.087,0.066),smoothstep(3.0,10.0,p.y));
		color*=mix(0.5,1.0,smoothstep(0.7,1.8,abs(p.y-5.0)));
		color*=mix(1.0,0.30,smoothstep(62.0,67.0,p.y));
		float strap=1.0-smoothstep(2.3,3.1,abs(p.y-34.0-0.18*p.x));
		color=mix(color,vec3(0.17,0.115,0.081),strap);
		float buckle=1.0-smoothstep(0.7,1.3,abs(max(abs(p.x-8.0)-3.0,abs(p.y-35.4)-2.7)));
		color=mix(color,vec3(0.40,0.33,0.23),buckle);
		color*=1.0-0.26*exp(-0.22*abs(p.y-37.0+0.25*p.x));
	} else {
		color=vec3(0.17,0.27,0.25);
		color*=mix(0.54,1.0,smoothstep(4.5,6.0,p.y));
		color*=mix(0.42,1.0,smoothstep(2.3,3.3,p.x));
		color+=vec3(0.15,0.128,0.08)*(1.0-smoothstep(0.35,0.8,abs(p.x-1.2)));
		float welt=(1.0-smoothstep(0.65,1.35,abs(p.y-26.0-0.65*p.x)))*smoothstep(4.5,6.0,p.x)*(1.0-smoothstep(17.0,19.0,p.x));
		color=mix(color,vec3(0.07,0.12,0.115),welt);
		color*=1.0-0.16*exp(-0.2*abs(p.y-15.0-0.35*p.x));
	}
	ALBEDO=color;
	ROUGHNESS=0.93;
}
