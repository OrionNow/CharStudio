"""Implement the five-view jaw, chin, brow and nose concept on the current male head.

Usage: python refine_male_head_concept.py BASE_ASSETS OUTPUT_ASSETS
The rest of the character remains byte-identical.
"""
import numpy as np
from pathlib import Path
from argparse import ArgumentParser
import json,zlib
import transplant_head as gl
from lengthen_male_neck import store

def smooth(a,b,v):
    t=np.clip((v-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)

def bell(v,c,w):
    return np.exp(-((v-c)/w)**2)

def sculpt(p):
    """Smooth local displacement fields in project model coordinates."""
    q=p.copy()
    x,y,z=p.T
    ax=abs(x)
    face=smooth(-.030,.048,z)
    side=smooth(.038,.069,ax)
    # Lower the actual mandibular corner rather than adding cheek width.
    hinge=bell(y,1.447,.022)*side*bell(z,.052,.064)
    q[:,1]-=.0028*hinge*smooth(1.409,1.436,y)
    q[:,0]+=np.sign(x)*.0006*hinge
    lower=bell(y,1.417,.015)*smooth(.010,.048,ax)*(1.-smooth(.077,.102,ax))*face
    q[:,0]+=np.sign(x)*.0065*lower
    # Widen and blunt the rounded front of the chin; avoid shifting
    # the lip texture or giving the jaw a separate 'shelf'.
    chin=bell(y,1.4185,.0130)*smooth(.062,.094,z)*(1.-smooth(.040,.081,ax))
    q[:,2]+=.0058*chin
    q[:,1]-=.0028*chin*smooth(.005,.036,ax)
    q[:,1]+=.0009*chin*(1.-smooth(.003,.020,ax))
    # Tone down the upper cheek corner as the larger lower jaw replaces
    # it as the face accent, without undoing the previous cheek fit.
    upper=bell(y,1.447,.015)*smooth(.055,.082,ax)*smooth(.018,.071,z)
    q[:,0]-=np.sign(x)*.0050*upper
    # More evident brow/nose planes without moving pupils or eye spacing.
    brow=bell(y,1.546,.0125)*bell(ax,.046,.021)*smooth(.076,.112,z)
    q[:,2]+=.0017*brow
    nose=bell(y,1.479,.023)*bell(ax,0.,.016)*smooth(.083,.111,z)
    q[:,2]+=.0042*nose
    return q-p

def nrm(pos,t,remap):
    tris=pos[t]
    cross=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
    accum=np.zeros((remap.max()+1,3),float)
    for ix in remap[t].T:
        np.add.at(accum,ix,cross)
    return gl.norm(accum[remap])

def build(src,dst,support=None):
    doc,raw=gl.read(src,'male_body')
    out=bytearray(raw)
    obj=doc['meshes'][0]
    prim,=obj['primitives']
    _,a,tri,m=gl.mesh((doc,raw))
    p=a['POSITION'].astype(float)
    n=a['NORMAL'].astype(float)
    uv=a['TEXCOORD_0']
    _,w=np.unique(p.round(6),axis=0,return_inverse=True)
    # Work on the weld groups in the face chart; freeze the collar/neck
    # weld entirely, including overlaps between UV islands.
    is_face=(uv[:,0]>=2.)&(uv[:,0]<3.5)
    frozen=np.unique(w[~is_face])
    allowed=~np.isin(w,frozen)
    weight=(smooth(1.395,1.408,p[:,1]) if support is None else support(p))*allowed
    delta=sculpt(p)*weight[:,None]
    q=p+delta
    assert np.max(abs(delta[:,0]))<.012
    assert np.all(delta[~is_face]==0)
    assert np.all(delta[p[:,1]>1.581]<1.e-6)
    # Preserve intentional facet shading and adjust only around changed faces.
    a0=nrm(p,tri,w);a1=nrm(q,tri,w)
    sign=1 if (a0*n).sum()>0 else -1
    diff=sign*(a1-a0)
    active=(np.abs(diff).max(1)>1.e-7)&is_face
    fixed=n.copy()
    fixed[active]=gl.norm(n[active]+diff[active]*.68)
    store(doc,out,prim['attributes']['POSITION'],q)
    store(doc,out,prim['attributes']['NORMAL'],fixed)
    # Carry the optional jaw design through the same local transform,
    # without changing any height, body, and clothing morph data.
    b=m['LowerChin']
    k=obj['extras']['targetNames'].index('LowerChin')
    targets=prim['targets'][k]
    old_shape=p+b['POSITION']
    new_shape=old_shape+sculpt(old_shape)*weight[:,None]
    off=new_shape-q
    store(doc,out,targets['POSITION'],off)
    if 'NORMAL' in targets:
        aa0=nrm(old_shape,tri,w);aa1=nrm(new_shape,tri,w)
        nn=b['NORMAL'].astype(float)
        mask=is_face & ((abs(aa1-aa0).max(1)>1.e-7)|active)
        nn[mask]=gl.norm(n[mask]+nn[mask]+sign*.68*(aa1-aa0)[mask])-fixed[mask]
        store(doc,out,targets['NORMAL'],nn)
    qtri=q[tri]
    ptri=p[tri]
    nn=np.cross(qtri[:,1]-qtri[:,0],qtri[:,2]-qtri[:,0])
    ref=np.cross(ptri[:,1]-ptri[:,0],ptri[:,2]-ptri[:,0])
    change=(abs(delta[tri]).max((1,2))>1.e-7)&(np.linalg.norm(ref,axis=1)>1e-9)
    assert np.all((nn[change]*ref[change]).sum(1)>0.),'Inverted face'
    # Existing binary offsets, vertex counts, indices and every other
    # mesh stay the same so all seven hair fits and visor stay registered.
    doc['asset'].setdefault('extras',{})['buffer_crc']=hex(zlib.crc32(out))
    (dst/doc['buffers'][0]['uri']).write_bytes(out)
    (dst/'male_body.gltf').write_text(json.dumps(doc,separators=(',',':'))+'\n')
    for name,bound in [('jaw width',delta[:,0]),('chin height',delta[:,1]),('nose and chin profile',delta[:,2])]:
        print(name,np.round(np.array([bound.min(),bound.max()])*1000,2),'mm')
if __name__=='__main__':
    a=ArgumentParser(description=__doc__)
    a.add_argument('source',type=Path)
    a.add_argument('output',type=Path)
    p=a.parse_args()
    assert p.source.resolve()!=p.output.resolve()
    build(p.source,p.output)
