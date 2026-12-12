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
// Separate material and paint UV for the male hair; skin/wardrobe untouched.
uniform bool male_painted_hair_active = false;
uniform sampler2D male_painted_hair_atlas : source_color, filter_nearest, repeat_disable;
uniform float bust_size = 0.0;
uniform int facial_hair = 0;
uniform sampler2D wm_male_eyes : source_color, filter_nearest, repeat_disable;
uniform sampler2D wm_male_eye_tints : filter_nearest, repeat_disable;
uniform sampler2D wm_male_brows : filter_nearest, repeat_disable;
uniform sampler2D wm_male_beards : filter_nearest, repeat_disable;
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

float wm_male_sideburn(vec3 pose, bool full) {
	// Donor UV2.x=1; fit_position has already subtracted length_offsets.x.
	// The rig's actual height morph travels 1.656900715/1.75 of that offset.
	float y = pose.y + (1.0 - 1.656900715 / 1.75) * length_offsets.x;
	float z = pose.z;
	float x = abs(pose.x);
	float high = (full ? 1.437 : 1.429)
		+ (full ? .065 : .062) * (1.0-smoothstep(-.020,.075,z));
	float low = high - (full ? .033 : .023)
		- .009 * smoothstep(.028,.079,z);
	// Sideburn just ahead of the ear; the forward taper marries the
	// painted jaw fringe in the atlas. Nothing on the neck or rear face.
	float root = (full ? -.021 : -.012) + .46 * abs(y - (full ? 1.486 : 1.479));
	float back = smoothstep(root-.002,root+.003,z);
	float fore = 1.0-smoothstep(.063,.091,z);
	float lateral = smoothstep(.061,.071,x);
	return lateral * fore * back
		* smoothstep(low-.002,low+.002,y) * (1.0-smoothstep(high-.002,high+.002,y));
}

vec3 shade_male_donor(vec2 uv) {
	vec3 base = texture(retro_face,uv).rgb * skin_tint.rgb / skin_base.rgb;
	if (facial_hair > 0) {
		bool full = facial_hair == 2;
		vec2 beard_px = floor(clamp(uv, vec2(0.0), vec2(.998)) * 256.0);
		beard_px.x += full ? 256.0 : 0.0;
		float beard = texture(wm_male_beards, (beard_px + vec2(.5)) / vec2(512.0, 256.0)).r;
		beard = max(beard, wm_male_sideburn(fit_position, full));
		vec3 beard_tone = hair_tint.rgb * (full ? vec3(.57,.54,.53) : vec3(.68,.64,.61))
			+ base * (full ? .057 : .102);
		base = mix(base, beard_tone, beard * (full ? .98 : .94));
	}
	vec2 pixel = floor(uv * 256.0);
	if (pixel.x < 0.0 || pixel.x >= 80.0 || pixel.y < 0.0 || pixel.y >= 96.0) {
		return base;
	}
	// One painterly linework and iris convention for all 8 male cuts.
	int i = clamp(eye_shape,0,7);
	vec2 cell = vec2(80.0*float(i%3),80.0*float(i/3));
	vec2 style_uv = (pixel+cell+vec2(.5))/256.0;
	vec4 eye = texture(wm_male_eyes,style_uv);
	float iris = texture(wm_male_eye_tints,style_uv).r;
	base = mix(base,eye.rgb*mix(vec3(1.0),(eye_tint.rgb*vec3(.7758,.8500,.8294))/max(eye_base.rgb,vec3(.01)),iris),eye.a);
	// Same eight existing brow IDs; only the male atlas uses these tiles.
	int bi = clamp(brow_style,0,7);
	vec2 brow_uv = (pixel + vec2(80.0*float(bi%3),80.0*float(bi/3)) + vec2(.5))/256.0;
	float brow = texture(wm_male_brows,brow_uv).r;
	base = mix(base,hair_tint.rgb*vec3(.75,.68,.60)*vec3(.7577,.8899,.9192),brow);
	vec4 mouth = texture(retro_features,(pixel + vec2(.5,96.5))/256.0);
	vec3 lip = mouth.rgb * mix(clamp(skin_tint.rgb/skin_base.rgb,vec3(.26),vec3(1.14)),vec3(1.0),
		smoothstep(.48,.78,min(mouth.r,min(mouth.g,mouth.b))));
	return mix(base,lip,mouth.a);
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
	if (top_under==2 || (top_under==3 && !male_model)) {
		vec4 shirt=texture(tee_atlas,uv);
		if(top_under==3){
			shirt.rgb*=vec3(.080,.082,.105);
			if(vertex_color.b>.9 && vertex_color.r*288.0>30.0 && vertex_color.r<.99 && vertex_color.g*700.0>161.0 && vertex_color.g*700.0<207.0)shirt.a=1.0-smoothstep(154.0,155.0,vertex_color.r*288.0);
		}
		color=mix(color,shirt.rgb,shirt.a);
	}
	float row=vertex_color.g*700.0;
	if (!male_model && top_under==3 && row>=149.5 && row<184.0 && vertex_color.r*288.0<34.0){
		float top_edge=smoothstep(149.5,151.0,row);
		color=mix(color,vec3(.027,.024,.032)*(.85+.15*cos(vertex_color.r*180.0)),top_edge);
	}
	// Male Service compression top: use the original body registration so
	// the cuff, neck binding, and tucked hem do not slide in a morph.
	if (male_model && top_under==3) {
		float cuff = vertex_color.r*288.0;
		float torso = step(147.0,row) * (1.0-smoothstep(306.0,309.0,row));
		float sleeve = 1.0-smoothstep(158.0,164.0,cuff);
		float coverage_compression = max(torso*(1.0-smoothstep(58.0,79.0,cuff)), sleeve*smoothstep(45.0,67.0,cuff));
		float rib = .5+.5*cos(texel.x*.24);
		float binding = max(smoothstep(152.0,159.0,cuff)*sleeve*vertex_color.b,
			(1.0-smoothstep(171.0,175.5,row))*(1.0-vertex_color.b));
		vec3 charcoal = mix(vec3(.054,.047,.058)+vec3(.009,.008,.013)*rib,
			vec3(.020,.018,.024),binding*.79);
		color=mix(color,charcoal,coverage_compression);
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
	if (male_painted_hair_active) {
		vec2 paint_uv = vec2(fract(UV2.x), clamp(UV2.y,0.0,0.999));
		vec3 paint = texture(male_painted_hair_atlas,paint_uv).rgb;
		// The female hair's tint response and warm, broken painted glints.
		vec3 tinted = paint * hair_tint.rgb / max(hair_base.rgb,vec3(.01));
		float sheen = smoothstep(.43,.59,paint.r);
		color = tinted + sheen * vec3(.024,.017,.012);
	} else if (retro_hair_active) {
		vec4 hair = texture(retro_hair_atlas,UV - vec2(2.0,0.0));
		color = hair.rgb * mix(vec3(1.0),hair_tint.rgb/hair_base.rgb,step(0.75,hair.a));
	} else if (UV.x >= 3.5) {
		color = shade_neck_bridge(UV.y,fit_position.z);
		if (male_model && top_under==3) {
			color=mix(vec3(.032,.029,.036),color,smoothstep(.73,.97,UV.y));
		}
	} else if (UV.x > 1.5) {
		vec2 face_uv = UV - vec2(2.0,0.0);
		color = male_model ? shade_male_donor(face_uv) : shade_female_face(face_uv);
	} else {
		color = shade_original_body(UV,COLOR);
	}
	ALBEDO = clamp(color, vec3(0.0), vec3(1.0));
	ROUGHNESS = 0.94;
}
