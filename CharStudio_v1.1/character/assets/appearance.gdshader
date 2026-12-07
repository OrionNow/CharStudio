shader_type spatial;
render_mode specular_disabled;

uniform sampler2D atlas : source_color, filter_linear, repeat_disable;
uniform sampler2D regions : filter_linear, repeat_disable;
uniform vec4 skin_tint : source_color;
uniform vec4 hair_tint : source_color;
uniform vec4 eye_tint : source_color;
uniform vec4 eye_base : source_color = vec4(0.341176,0.388235,0.403922,1.0);
uniform vec4 skin_base : source_color = vec4(0.92157,0.81176,0.72549,1.0);
uniform vec4 hair_base : source_color = vec4(0.69020,0.63137,0.47451,1.0);
uniform sampler2D bare_atlas : source_color, filter_linear, repeat_disable;
uniform sampler2D tee_atlas : source_color, filter_linear, repeat_disable;
uniform sampler2D stocking_atlas : source_color, filter_linear, repeat_disable;
uniform bool male_model=false;
uniform int top_under=1;
uniform int bottom_under=1;
uniform int hands_under=0;
uniform int feet_under=0;
uniform vec2 length_offsets;
uniform int eye_shape = 0;
uniform float bust_size = 0.0;
varying vec3 fit_position;

void vertex() {
	fit_position = VERTEX;
	fit_position.y -= dot(UV2, length_offsets);
}

void fragment() {
	// Keep facial pixels crisp while interpolating the curved clothing edges.
	vec2 uv = UV.y < 0.375 && (UV.x < 0.8125 || UV.y < 0.207) ? (floor(UV * 512.0) + 0.5) / 512.0 : UV;
	vec2 pixel = uv*512.0;
	float eye_x = abs(pixel.x-80.0)-31.5;
	if ((male_model || eye_shape>0) && pixel.x<160.0 && abs(eye_x)<24.0 && pixel.y>=93.0 && pixel.y<125.0) {
		// The brow stays at its original UV. Never fetch brow ink for an eyelid.
		float side=clamp(eye_x/17.0,-1.0,1.0);
		float dy=pixel.y-105.0;
		float offset=eye_shape==1 ? -0.14*dy-2.8*side+3.0*side*side : 0.34*dy+0.16*eye_x;
		if (male_model) {
			offset = eye_shape==1 ? 0.10*dy+1.4*side*side : (eye_shape==2 ? 0.72*dy+0.25*eye_x : 0.34*dy+0.10*eye_x);
		}
		float fade=1.0-smoothstep(17.0,24.0,abs(eye_x));
		vec2 sample_uv=vec2(uv.x,(floor(pixel.y+offset*fade)+0.5)/512.0);
		if (texture(regions,uv).g<0.5) {
			uv=texture(regions,sample_uv).g>0.5 ? vec2(80.5,92.5)/512.0 : sample_uv;
		}
	}
	vec3 color = texture(atlas, uv).rgb;
	vec3 mask = texture(regions, uv).rgb;
	color *= mix(vec3(1.0), skin_tint.rgb / skin_base.rgb, mask.r);
	color *= mix(vec3(1.0), hair_tint.rgb / hair_base.rgb, mask.g);
	color *= mix(vec3(1.0), eye_tint.rgb / eye_base.rgb, mask.b);
	// Fit the armhole on the deformed outer cup. Both sides of the atlas
	// share this curve, including across the underarm UV seam.
	vec2 texel = uv * 512.0;
	if (texel.y>=192.0 && ((texel.y<368.0 && top_under!=1) || (texel.y>=368.0 && texel.y<431.0 && bottom_under==0))) {
		color=texture(bare_atlas,uv).rgb*skin_tint.rgb/skin_base.rgb;
		mask.r=1.0;
	}
	float panel_x = abs(mod(texel.x, 256.0) - 128.0) / 1.69;
	if (!male_model && texel.x < 256.0 && texel.y > 215.0 && texel.y < 296.0 && panel_x<13.0) {
		float center = exp(-0.17*panel_x*panel_x);
		float fullness=0.5+0.5*bust_size;
		float distance_up=max(276.0-texel.y,0.0)/mix(2.5,18.0,fullness);
		color*=vec3(1.0)-vec3(0.095,0.16,0.14)*center*exp(-distance_up*distance_up)*mix(0.04,1.0,fullness)*mask.r;
	}
	float coverage=1.0-mask.r;
	if (!male_model && top_under==1 && texel.y > 194.0 && texel.y < 311.0 && panel_x > 24.0) {
		vec3 p = fit_position / 0.002858115;
		float depth = p.z - 5.0;
		float shoulder = max(36.0-abs(p.x),0.0);
		float edge_row = 217.0 - 0.014*depth*depth - 0.14*shoulder*shoulder;
		float rim = (648.0-p.y-edge_row)/sqrt(1.0+0.000784*depth*depth+0.0784*shoulder*shoulder);
		float width = max(fwidth(rim)*0.6, 0.32);
		float cloth = smoothstep(-width, width, rim);
		float binding = smoothstep(0.7,1.7,rim);
		vec3 fabric = texture(atlas, vec2(uv.x, 300.0/512.0)).rgb;
		vec3 exposed = skin_tint.rgb;
		float shadow_offset = (rim+2.0)/5.0;
		float underarm_shadow = exp(-0.5*shadow_offset*shadow_offset);
		exposed *= vec3(1.0) - vec3(0.042,0.070,0.066)*underarm_shadow;
		vec3 fitted = mix(exposed, fabric * mix(0.62,1.0,binding), cloth);
		float blend = smoothstep(24.0,29.7,panel_x) * smoothstep(209.0,230.0,texel.y);
		blend *= 1.0-smoothstep(283.0,311.0,texel.y);
		blend *= 1.0-smoothstep(4.0,12.0,rim)*(1.0-mask.r);
		color = mix(color, fitted, blend);
		coverage=mix(coverage,cloth,blend);
	}
	// Sharpen the final coverage, including the transition into the fitted cup.
	if (!male_model && top_under==1 && texel.y>=192.0 && texel.y<261.0 && panel_x>12.0 && panel_x<46.0) {
		float aa=clamp(fwidth(coverage)*0.5,0.018,0.45);
		vec3 trim=texture(atlas,vec2(128.0+24.0*1.69,201.0)/512.0).rgb*0.63;
		vec3 border=mix(skin_tint.rgb,trim,smoothstep(0.5-aa,0.5+aa,coverage));
		float influence=(1.0-smoothstep(0.28,0.50,abs(coverage-0.5)))
			*(1.0-smoothstep(245.0,261.0,texel.y));
		color=mix(color,border,influence);
	}
	if (feet_under==1) {
		vec4 stocking=texture(stocking_atlas,uv);
		color=mix(color,stocking.rgb,stocking.a);
	}
	if (top_under==2 || top_under==3) {
		vec4 shirt=texture(tee_atlas,uv);
		if(top_under==3){
			shirt.rgb*=vec3(.080,.082,.105);
			if(COLOR.b>.9 && COLOR.r*288.0>30.0 && COLOR.r<.99 && COLOR.g*700.0>161.0 && COLOR.g*700.0<207.0)shirt.a=1.0-smoothstep(154.0,155.0,COLOR.r*288.0);
		}
		color=mix(color,shirt.rgb,shirt.a);
	}
	float row=COLOR.g*700.0;
	if (top_under==3 && row>=149.5 && row<184.0 && COLOR.r*288.0<34.0){
		float top_edge=smoothstep(149.5,151.0,row);
		color=mix(color,vec3(.027,.024,.032)*(.85+.15*cos(COLOR.r*180.0)),top_edge);
	}
	if(feet_under==2 && row>352.0 && row<680.0){
		color=mix(color,vec3(.061,.046,.060),.70);
	}
	if(bottom_under==2 && row>295.0 && row<395.0){
		float shorts=smoothstep(301.0,302.0,row)*(1.0-smoothstep(379.0,380.0,row));
		color=mix(color,vec3(.032,.030,.042)*(1.0-.30*exp(-.3*abs(row-375.0))),shorts);
	}
	if(hands_under==1 && row>145.0 && row<218.0){
		float hand=COLOR.r*288.0;
		float glove=smoothstep(191.0,192.0,hand)*(1.0-smoothstep(230.0,231.0,hand));
		color=mix(color,vec3(.039,.035,.045),glove);
	}
	ALBEDO = clamp(color, vec3(0.0), vec3(1.0));
	ROUGHNESS = 0.94;
}
