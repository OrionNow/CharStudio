"""Refine the transplanted male head and fair the collar-to-skull transition."""
from argparse import ArgumentParser
from pathlib import Path
import json
import zlib
import numpy as np
import transplant_head as gl
from fit_study_male_head import shade_normals

def smooth(v,a,b):
    s=np.clip((v-a)/(b-a),0,1)
    return s*s*(3-2*s)

def refine(p):
    x,y,z=p.T
    ax=abs(x)
    q=p.copy()
    # Interpolate the collar, throat and nape as one continuous set of
    # section profiles. The lower trapezius and face behind the mouth are
    # excluded from the neck blend.
    levels=[1.365,1.380,1.394,1.410,1.424,1.438,1.453]
    half_width=np.interp(y,levels,[.070,.066,.061,.0575,.0568,.0590,.0620])
    rear=np.interp(y,levels,[-.059,-.054,-.0495,-.0488,-.0528,-.0590,-.0670])
    front=np.interp(y,levels,[.060,.055,.0500,.0475,.0448,.0430,.0430])
    z_center=np.interp(y,levels,[.001,.001,0,-.001,-.003,-.005,-.008])
    center=z_center
    z0=z-center
    yoke=smooth(y,1.365,1.398)
    skull=1-smooth(y,1.429,1.460)
    lateral=1-smooth(ax,.063-.016*smooth(y,1.421,1.450),.091-.017*smooth(y,1.421,1.450))
    throat=1-smooth(z,.043,.071)
    neck=yoke*skull*lateral*throat*.88
    angle=np.arctan2(x/.060,z0/.051)
    x_goal=np.sin(angle)*half_width
    c=np.cos(angle)
    depth=np.where(c>0,front-center,center-rear)
    z_goal=center+depth*c
    # Preserve the flatter PSX side planes: only the small surface
    # correction, rather than a remesh, is transferred to the native rings.
    q[:,0]+=neck*(x_goal-x)
    q[:,2]+=neck*(z_goal-z)
    throat_plane=np.exp(-((y-1.407)/.020)**2-(ax/.019)**2)*smooth(z,.017,.041)
    q[:,2]+=.0023*throat_plane
    # Short, stronger chin shelf at the midline; feather the far jaw
    # corner back into the softer neck without disturbing eyes or lips.
    chin=np.exp(-((y-1.405)/.016)**2-(ax/.032)**2)*smooth(z,.070,.089)
    corner=np.exp(-((y-1.450)/.018)**2-((ax-.060)/.024)**2)*smooth(z,.011,.042)
    low_jaw=np.exp(-((y-1.415)/.018)**2-((ax-.025)/.018)**2)*smooth(z,.070,.101)
    q[:,0]+=.0018*np.sign(x)*low_jaw
    q[:,1]+=.0060*chin+.0018*corner
    q[:,2]+=.0047*chin-.0011*corner
    # No displacement at the untouched lower neck, torso or accessories.
    q[y<=1.365]=p[y<=1.365]
    return q

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("before",type=Path,help="Transplanted v1.1.6 project's character/assets")
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    assert args.before.resolve()!=args.out.resolve()
    doc,raw=gl.read(args.before,'male_body')
    mb=doc['meshes'][0]
    primitive=mb['primitives'][0]
    base,attrs,tri,targets=gl.mesh((doc,raw))
    p=attrs['POSITION'].astype(float)
    n=attrs['NORMAL'].astype(float)
    dest=refine(p)
    nn=gl.norm(n+shade_normals(gl,dest,tri)-shade_normals(gl,p,tri))
    active=np.linalg.norm(dest-p,axis=1)>1e-8
    nn[~active]=n[~active]
    assert np.max(abs(dest-p))<.034 and np.array_equal(dest[p[:,1]<1.365],p[p[:,1]<1.365])
    buf=bytearray(raw)
    def put(i,v):
        attr=doc['accessors'][i]
        view=doc['bufferViews'][attr['bufferView']]
        assert attr['componentType']==5126 and attr['type']=='VEC3'
        a=np.ndarray(v.shape,dtype='<f4',buffer=buf,offset=view.get('byteOffset',0)+attr.get('byteOffset',0))
        a[:]=v
        if 'min' in attr:attr.update(min=a.min(0).tolist(),max=a.max(0).tolist())
    put(primitive['attributes']['POSITION'],dest)
    put(primitive['attributes']['NORMAL'],nn)
    # Keep the exact rigid stature movement and original morphs elsewhere.
    # Reorient the Square Jaw option through the same local warp.
    square=targets['LowerChin']
    v=p+square['POSITION']
    moved=refine(v)
    d=moved-dest
    e=(n+square['NORMAL']+shade_normals(gl,moved,tri)-shade_normals(gl,v,tri))
    e=gl.norm(e)-nn
    d[~active]=square['POSITION'][~active]
    e[~active]=square['NORMAL'][~active]
    ix=mb['extras']['targetNames'].index('LowerChin')
    put(primitive['targets'][ix]['POSITION'],d)
    put(primitive['targets'][ix]['NORMAL'],e)
    # Check welded seams and their alternate jaw weights.
    _,ids=np.unique(p.round(6),axis=0,return_inverse=True)
    for data in (dest,d):
        mins=np.full((ids.max()+1,3),np.inf)
        maxs=-mins
        np.minimum.at(mins,ids,data)
        np.maximum.at(maxs,ids,data)
        assert abs(maxs-mins).max()<3.e-5
    doc['asset'].setdefault('extras',{})['buffer_crc']=hex(zlib.crc32(buf))
    (args.out/doc['buffers'][0]['uri']).write_bytes(buf)
    (args.out/'male_body.gltf').write_text(json.dumps(doc,separators=(',',':'))+'\n')
    print(f'{np.count_nonzero(active)} collar and jaw corner vertices refined; topology, torso, hair and stature retained.')
if __name__=='__main__':
    main()
