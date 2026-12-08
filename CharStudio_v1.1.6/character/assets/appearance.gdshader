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
uniform bool lab_dress_active = false;
uniform int top_under=1;
uniform int bottom_under=1;
uniform int hands_under=0;
uniform int feet_under=0;
uniform vec2 length_offsets;
uniform int eye_shape = 0;
// The donor head and hair use a second chart tagged by adding 2 to UV.x.
uniform int brow_style = 0;
uniform int mouth_shape = 0;
uniform int makeup_style = 0;
uniform int light_blush = 0;
uniform int freckles = 0;
uniform sampler2D retro_extra_eyes : source_color, filter_nearest, repeat_disable;
uniform sampler2D retro_extra_masks : filter_nearest, repeat_disable;
uniform sampler2D retro_face_accents : filter_nearest, repeat_disable;
uniform sampler2D retro_face : source_color, filter_nearest, repeat_disable;
uniform sampler2D retro_features : source_color, filter_nearest, repeat_disable;
uniform sampler2D retro_feature_masks : filter_nearest, repeat_disable;
uniform bool retro_hair_active = false;
uniform sampler2D retro_hair_atlas : source_color, filter_nearest, repeat_disable;
uniform float bust_size = 0.0;
varying vec3 fit_position;

void vertex() {
	fit_position = VERTEX;
	fit_position.y -= dot(UV2, length_offsets);
}

vec4 painted_eye(vec2 sheet_uv) {
	if (eye_shape < 3) {
		return texture(retro_features,sheet_uv);
	}
	return texture(retro_extra_eyes,sheet_uv);
}

vec3 shade_female_face(vec2 uv) {
	vec3 base = texture(retro_face, uv).rgb * skin_tint.rgb / skin_base.rgb;
	vec2 pixel = floor(uv * 256.0);
	if (pixel.x >= 0.0 && pixel.x < 80.0 && pixel.y >= 0.0 && pixel.y < 96.0) {
		int eye_index = eye_shape < 3 ? eye_shape : eye_shape - 3;
		vec2 tile = vec2(80.0 * float(eye_index % 3),96.0 * float(eye_index / 3));
		vec2 eye_uv = (pixel + tile + 0.5) / 256.0;
		vec2 brow_uv = (pixel + vec2(80.0 * float(brow_style % 3), brow_style < 3 ? 96.0 : 0.0) + 0.5) / 256.0;
		vec2 mouth_uv = (pixel + vec2(80.0 * float(mouth_shape), 96.0) + 0.5) / 256.0;
		vec3 accents = texture(retro_face_accents, uv).rgb;
		if (light_blush == 1) {
			base *= mix(vec3(1.0),vec3(1.01,.68,.72),accents.r * .43);
		}
		if (freckles == 1) {
			base *= mix(vec3(1.0),vec3(.69,.52,.48),accents.g * .52);
		}
		if (makeup_style == 2) {
			base *= mix(vec3(1.0),vec3(.95,.53,.63),accents.b*.47);
		}
		vec4 eye = painted_eye(eye_uv);
		float iris = eye_shape < 3 ? texture(retro_feature_masks, eye_uv).r : texture(retro_extra_masks, eye_uv).r;
		if (makeup_style == 1 && pixel.y > 35.0 && pixel.y < 47.0) {
			float liner = painted_eye(eye_uv + vec2(0.0,1.0)/256.0).a;
			liner = max(liner,painted_eye(eye_uv + vec2(pixel.x<40.0 ? 1.0 : -1.0,1.0)/256.0).a);
			base = mix(base,vec3(.048,.032,.036),max(0.0,liner-eye.a)*.78);
		}
		vec3 recolored = eye.rgb * mix(vec3(1.0), eye_tint.rgb / max(eye_base.rgb, vec3(.01)), iris);
		base = mix(base, recolored, eye.a);
		float brow = brow_style < 3 ? texture(retro_feature_masks, brow_uv).g : texture(retro_extra_masks,brow_uv).g;
		base = mix(base, hair_tint.rgb * vec3(0.75, 0.68, 0.60), brow);
		vec4 mouth = texture(retro_features, mouth_uv);
		// Darker skin slightly lowers lip/lining values, but leaves teeth opaque.
		vec3 lip = mouth.rgb * mix(clamp(skin_tint.rgb/skin_base.rgb, vec3(.26), vec3(1.14)), vec3(1.0),
			smoothstep(.48,.78,min(mouth.r,min(mouth.g,mouth.b))));
		base = mix(base, lip, mouth.a);
	}
	return base;
}

vec3 shade_original_body(vec2 source_uv, vec4 vertex_color) {
	// Keep facial pixels crisp while interpolating the curved clothing edges.
	vec2 uv = source_uv.y < 0.375 && (source_uv.x < 0.8125 || source_uv.y < 0.207) ? (floor(source_uv * 512.0) + 0.5) / 512.0 : source_uv;
	vec2 pixel = uv*512.0;
	float eye_x = abs(pixel.x-80.0)-31.5;
	if ((male_model || eye_shape>0) && pixel.x<160.0 && abs(eye_x)<24.0 && pixel.y>=93.0 && pixel.y<125.0) {
		// The brow stays at its original source_uv. Never fetch brow ink for an eyelid.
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
	// share this curve, including across the underarm source_uv seam.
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
			if(vertex_color.b>.9 && vertex_color.r*288.0>30.0 && vertex_color.r<.99 && vertex_color.g*700.0>161.0 && vertex_color.g*700.0<207.0)shirt.a=1.0-smoothstep(154.0,155.0,vertex_color.r*288.0);
		}
		color=mix(color,shirt.rgb,shirt.a);
	}
	float row=vertex_color.g*700.0;
	if (top_under==3 && row>=149.5 && row<184.0 && vertex_color.r*288.0<34.0){
		float top_edge=smoothstep(149.5,151.0,row);
		color=mix(color,vec3(.027,.024,.032)*(.85+.15*cos(vertex_color.r*180.0)),top_edge);
	}
	if(feet_under==2 && row>352.0 && row<680.0){
		color=mix(color,vec3(.061,.046,.060),.70);
	}
	if(bottom_under==2 && row>295.0 && row<395.0){
		float shorts=smoothstep(301.0,302.0,row)*(1.0-smoothstep(379.0,380.0,row));
		color=mix(color,vec3(.032,.030,.042)*(1.0-.30*exp(-.3*abs(row-375.0))),shorts);
	}
	if(hands_under==1 && row>145.0 && row<218.0){
		float hand=vertex_color.r*288.0;
		float glove=smoothstep(191.0,192.0,hand)*(1.0-smoothstep(230.0,231.0,hand));
		color=mix(color,vec3(.039,.035,.045),glove);
	}
	return color;
}

vec3 shade_neck_bridge(float progress, float depth) {
	// Exposed collar-to-neck bridge. Match front and back neck tones
	// without passing through either atlas's nearby garment texels.
	float front = smoothstep(-0.028,0.024,depth);
	vec3 lower = mix(texture(atlas,vec2(384.5,203.5)/512.0).rgb,
		texture(atlas,vec2(128.5,210.5)/512.0).rgb,front);
	vec3 upper = mix(texture(retro_face,vec2(384.5,210.5)/512.0).rgb,
		texture(retro_face,vec2(128.5,193.5)/512.0).rgb,front);
	return mix(lower,upper,smoothstep(0.0,1.0,progress))*skin_tint.rgb/skin_base.rgb;
}

void fragment() {
	// These body fragments are always inside the close-fit dress. Remove
	// their overlap rather than spacing the fabric further off the skin.
	if (lab_dress_active && !male_model && !retro_hair_active && UV.x <= 1.5 && UV.y > 0.55 && COLOR.g > 0.365
			&& fit_position.y > 0.73 && fit_position.y < 1.025
			&& abs(fit_position.x) < 0.30) {
		discard;
	}
	vec3 color;
	if (retro_hair_active) {
		vec4 hair = texture(retro_hair_atlas,UV - vec2(2.0,0.0));
		color = hair.rgb * mix(vec3(1.0),hair_tint.rgb/hair_base.rgb,step(0.75,hair.a));
	} else if (!male_model && UV.x >= 3.5) {
		color = shade_neck_bridge(UV.y,fit_position.z);
	} else if (!male_model && UV.x > 1.5) {
		color = shade_female_face(UV - vec2(2.0,0.0));
	} else {
		color = shade_original_body(UV,COLOR);
	}
	ALBEDO = clamp(color, vec3(0.0), vec3(1.0));
	ROUGHNESS = 0.94;
}
