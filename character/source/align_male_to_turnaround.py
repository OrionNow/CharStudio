"""Register the default male head against its approved 3D turnaround."""
from argparse import ArgumentParser
from pathlib import Path
from collections import Counter
import json,zlib
import numpy as np
import transplant_head as gl
from fit_study_male_head import CROWN,DONOR_CROWN,DONOR_CUT,study,shade_normals
from refine_male_neck import smooth

def donor_rows(donor):
    _,a,t,m=donor
    neutral=a['POSITION'].astype(float)
    pose=neutral+m['LowerChin']['POSITION']
    target=study(pose)
    target[:,1]+=CROWN-DONOR_CROWN
    # Same vertex normals used by the turnaround lighting. The
    # prior fit used a local normal transform, changing some cheek facets.
    nn=a['NORMAL']+m['LowerChin']['NORMAL']
    tn=nn+shade_normals(gl,target,t)-shade_normals(gl,pose,t)
    # Same order and plane as the original donor graft.
    features=np.c_[neutral,target,tn,a['TEXCOORD_0']]
    out=[];seen={}
    def original(i):
        if i not in seen:
            seen[i]=len(out)
            out.append(features[i].copy())
    for f in t:
        for i,j in zip(f,np.roll(f,-1)):
            x,y=neutral[[i,j],1]-DONOR_CUT
            if x>=0:
                original(i)
            if x*y<0:
                q=features[i]+(features[j]-features[i])*(x/(x-y))
                q[1]=DONOR_CUT
                out.append(q)
    return np.asarray(out)

def fit(donor,graft,gain):
    _,a,t,m=graft
    p=a['POSITION'].astype(float)
    n=a['NORMAL'].astype(float)
    src=donor_rows(donor)
    u=a['TEXCOORD_0']
    take=np.flatnonzero((u[:,0]>=1.5)&(u[:,0]<3.5))
    assert len(take)==len(src)
    assert np.max(np.abs(u[take]-src[:,9:]))<6e-7
    raw=src[:,:3]
    desired=src[:,3:6]
    # Copy the face and cranial form exactly outside the collar. Only
    # the section physically connecting to the male shoulders remains
    # transitioned through the neck solve rather than the donor pose.
    high=smooth(raw[:,1],1.422,1.452)
    forward=smooth(raw[:,2],.041,.050)*smooth(raw[:,1],DONOR_CUT,1.422)
    w=np.maximum(high,forward)
    # Keep the welded collar ring exactly. A visible back-of-jaw point
    # retains the mockup by the final head row, not by scaling its neck.
    w*=smooth(raw[:,1],DONOR_CUT,1.421)
    w=np.where((raw[:,2]>.065)&(raw[:,1]>1.418),1.,w)
    w*=gain
    # Follow the reference right up to the welded seam, then locally back
    # off the few under-jaw faces that would otherwise fold past their
    # original orientation. Damping is shared by all copies of a vertex.
    _,weld=np.unique(p.round(6),axis=0,return_inverse=True)
    gains=np.ones(weld.max()+1)
    d=m['LowerChin']['POSITION'].astype(float)
    def face_vectors(q):
        return np.cross(q[t[:,1]]-q[t[:,0]],q[t[:,2]]-q[t[:,0]])
    n0,n1=face_vectors(p),face_vectors(p+d)
    masks=[(v*v).sum(1)>1.e-15 for v in (n0,n1)]
    total=0
    for _ in range(24):
        target=p.copy()
        amount=w*gains[weld[take]]
        target[take]+=amount[:,None]*(desired-p[take])
        bad=np.zeros(len(t),bool)
        for ix,(qa,na) in enumerate(((target,n0),(target+d,n1))):
            dotted=(face_vectors(qa)*na).sum(1)
            bad |= masks[ix] & (dotted<.13*(na*na).sum(1))
        if not np.any(bad):break
        group=np.unique(weld[t[bad]])
        gains[group]*=.73
        total+=len(group)
    else:
        raise ValueError('Could not fit the lower jaw without folding collar triangles')
    w=amount
    print(f'Local shape guards applied at {np.count_nonzero(gains<1.)} shared collar vertices.')
    realn=gl.norm(n+shade_normals(gl,target,t)-shade_normals(gl,p,t))
    result_n=n.copy()
    result_n[take]=gl.norm((1-w[:,None])*realn[take]+w[:,None]*src[:,6:9])
    # Carry the second jaw option forward around the new base shape.
    alt_n=m['LowerChin']['NORMAL'].astype(float)
    shift=target-p
    alt=p+d
    next_alt=target+d
    newalt=gl.norm(n+alt_n+shade_normals(gl,next_alt,t)-shade_normals(gl,alt,t))
    alt_delta=alt_n.copy()
    active=take[w>0]
    alt_delta[active]=newalt[active]-result_n[active]
    assert np.max(abs(target[p[:,1]<1.385]-p[p[:,1]<1.385]))<1e-8
    # Surface and morph seams must remain welded across duplicate UV corners.
    _,ids=np.unique(p.round(6),axis=0,return_inverse=True)
    for data in (target,next_alt):
        mins=np.full((ids.max()+1,3),np.inf)
        maxs=-mins
        np.minimum.at(mins,ids,data)
        np.maximum.at(maxs,ids,data)
        assert abs(maxs-mins).max()<3.e-5
    orig=1000*np.linalg.norm(desired-p[take],axis=1)
    new=1000*np.linalg.norm(desired-target[take],axis=1)
    measurable=(w>.99) if gain>=.99 else (w>.99*gain)
    print(f'Head vertices outside the neck blend: {measurable.sum()}; mean deviation {orig[measurable].mean():.3f} -> {new[measurable].mean():.3f} mm; max displacement {1000*np.linalg.norm(shift,axis=1).max():.2f} mm.')
    return target,result_n,alt_delta

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('before',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--gain',type=float,default=1.)
    args=parser.parse_args()
    assert args.before.resolve()!=args.out.resolve()
    a=gl.read(args.before,'male_body')
    donor=gl.mesh(gl.read(args.before,'female_body'))
    graft=gl.mesh(a)
    target,normal,alt=fit(donor,graft,args.gain)
    doc=a[0]
    mesh=doc['meshes'][0]
    prim=mesh['primitives'][0]
    buf=bytearray(a[1])
    def put(i,v):
        attr=doc['accessors'][i]
        view=doc['bufferViews'][attr['bufferView']]
        q=np.ndarray(v.shape,dtype='<f4',buffer=buf,offset=view.get('byteOffset',0)+attr.get('byteOffset',0))
        q[:]=v
        if 'min' in attr:attr.update(min=q.min(0).tolist(),max=q.max(0).tolist())
    put(prim['attributes']['POSITION'],target)
    put(prim['attributes']['NORMAL'],normal)
    put(prim['targets'][mesh['extras']['targetNames'].index('LowerChin')]['NORMAL'],alt)
    doc['asset'].setdefault('extras',{})['buffer_crc']=hex(zlib.crc32(buf))
    (args.out/doc['buffers'][0]['uri']).write_bytes(buf)
    (args.out/'male_body.gltf').write_text(json.dumps(doc,separators=(',',':'))+'\n')
if __name__=='__main__':main()
