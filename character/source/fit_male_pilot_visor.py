"""Eye-line registration for the male-only Pilot visor.

Example: python fit_male_pilot_visor.py ORIGINAL_ASSETS OUTPUT_ASSETS
Uses original production material, triangles, UV and height shapes unchanged.
"""
from argparse import ArgumentParser
from pathlib import Path
import json,zlib
import numpy as np
import transplant_head as gl
from lengthen_male_neck import store

def s(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.);return t*t*(3.-2.*t)

def fit(src,dst):
    j,raw=gl.read(src,'visor')
    _,a,f,m=gl.mesh((j,raw))
    assert set(m)=={'HeightPlus','HeightMinus'}
    p=a['POSITION'].astype(float)
    x,y,z=p.T
    q=p.copy()
    # Lens aperture mean at ±40 mm moves from 1.522 to the pupil
    # level near 1.504. At the rear mounting pads raise the track
    # slightly so it sits by the temple, not down on the cheek.
    q[:,1]-=.0180-.0060*(1.-s(.025,.085,z))
    # Open the lower lens edge a touch to include lower-set original eyes.
    q[:,1]-=.0038*(1.-s(1.515,1.530,y))*s(.061,.085,z)
    # Reduce the stand-off at the lens wings, with clearance across
    # the nose bridge. Keep the rear mounting depth the same.
    q[:,2]-=(.0135+.0085*s(.010,.066,abs(x)))*s(.036,.094,z)
    # Transformed geometric normals for the existing faceted surfaces.
    def face_normal(points):
        return gl.norm(np.cross(points[f[:,1]]-points[f[:,0]],points[f[:,2]]-points[f[:,0]]))
    n=a['NORMAL'].astype(float).copy()
    change=face_normal(q)-face_normal(p)
    for face,d in zip(f,change):
        n[face]+=d
    n=gl.norm(n)
    assert np.isfinite(q).all() and np.isfinite(n).all()
    assert (face_normal(q)*face_normal(p)).sum(1).min()>.94
    buf=bytearray(raw)
    prim=j['meshes'][0]['primitives'][0]
    store(j,buf,prim['attributes']['POSITION'],q)
    store(j,buf,prim['attributes']['NORMAL'],n)
    extra=j['asset'].get('extras',{})
    if 'buffer_crc' in extra:extra['buffer_crc']=hex(zlib.crc32(buf))
    (dst/j['buffers'][0]['uri']).write_bytes(buf)
    (dst/'visor.gltf').write_text(json.dumps(j,separators=(',',':'))+'\n')
if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('out',type=Path)
    arg=cli.parse_args()
    assert arg.source.resolve()!=arg.out.resolve()
    fit(arg.source,arg.out)
