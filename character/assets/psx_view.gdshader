shader_type canvas_item;
render_mode unshaded;
uniform bool pixel_grid=false;
uniform bool palette=false;
uniform bool dither=false;
const float BAYER[16]=float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.);
void fragment(){
	vec2 size=1.0/TEXTURE_PIXEL_SIZE;
	float pitch=max(1.0,round(size.y/240.0));
	vec2 grid=floor(UV*size/(pixel_grid?pitch:1.0));
	vec2 uv=pixel_grid?(grid+0.5)*pitch/size:UV;
	vec4 sample_color=texture(TEXTURE,clamp(uv,TEXTURE_PIXEL_SIZE*.5,1.0-TEXTURE_PIXEL_SIZE*.5));
	vec3 rgb=sample_color.rgb;
	if(dither){
		ivec2 cell=ivec2(mod(grid,4.0));
		rgb+=vec3(((BAYER[cell.y*4+cell.x]+0.5)/16.0-0.5)/31.0);
	}
	if(palette){rgb=floor(clamp(rgb,0.,1.)*31.+0.5)/31.;}
	COLOR=vec4(clamp(rgb,0.,1.),sample_color.a);
}
