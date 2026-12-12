"""Increase the male nose projection without moving the other features.

Usage: python project_male_nose.py ORIGINAL_ASSETS OUTPUT_ASSETS
"""
from argparse import ArgumentParser
from pathlib import Path
import json,zlib
import numpy as np
import transplant_head as gl
from refine_male_head_concept import smooth,nrm
from lengthen_male_neck import store

def sculpt(p):
    # Local depth only: peak at the tip, taper across the alae and up
    # the existing bridge. Under-nose plane, eye sockets and brow lock.
    x,y,z=p.T
    profile=np.interp(y,[1.4850,1.48895,1.50273,1.5230],[0,.0076,.0063,0])
    dz=profile*(1-smooth(.006,.022,abs(x)))*smooth(.097,.114,z)
    return np.column_stack((np.zeros_like(dz),np.zeros_like(dz),dz))

def oriented(points,t):
    a=points[t]
    return np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])

def build(source,out):
    doc,raw=gl.read(source,'male_body')
    buf=bytearray(raw)
    prim=doc['meshes'][0]['primitives'][0]
    _,a,t,m=gl.mesh((doc,raw))
    p=a['POSITION'].astype(float)
    n=a['NORMAL'].astype(float)
    _,w=np.unique(p.round(6),axis=0,return_inverse=True)
    chart=(a['TEXCOORD_0'][:,0]>=2.)&(a['TEXCOORD_0'][:,0]<3.5)
    allowed=~np.isin(w,w[~chart])
    def posed(v): return v+sculpt(v)*allowed[:,None]
    q=posed(p)
    z=(q-p)[:,2]
    moving=z>1.e-7
    normal_weight=(1-smooth(.016,.035,abs(p[:,0])))*smooth(1.479,1.486,p[:,1])*(1-smooth(1.536,1.554,p[:,1]))*chart
    sign=1 if (nrm(p,t,w)*n).sum()>0 else -1
    def shade(v,new,n0):
        diff=(sign*.80*normal_weight[:,None])*(nrm(new,t,w)-nrm(v,t,w))
        mask=abs(diff).max(1)>1e-7
        nn=n0.copy()
        nn[mask]=gl.norm(n0[mask]+diff[mask])
        return nn
    fixed=shade(p,q,n)
    store(doc,buf,prim['attributes']['POSITION'],q)
    store(doc,buf,prim['attributes']['NORMAL'],fixed)
    k=list(m).index('LowerChin')
    d=m['LowerChin']
    old=p+d['POSITION']
    new=posed(old)
    update=(abs((new-old)-(q-p)).max(1)>1e-9)
    dp=d['POSITION'].copy()
    dp[update]=(new-q)[update]
    store(doc,buf,prim['targets'][k]['POSITION'],dp)
    nn=shade(old,new,n+d['NORMAL'])-fixed
    dn=d['NORMAL'].copy()
    ns=(abs(nn-dn).max(1)>1e-8)&(normal_weight>0)
    dn[ns]=nn[ns]
    store(doc,buf,prim['targets'][k]['NORMAL'],dn)
    for amt in (0.,.5,1.):
        before=p+amt*d['POSITION']
        after=q+amt*dp
        x=oriented(before,t);y=oriented(after,t)
        test=(np.linalg.norm(x,axis=1)>1e-9)&moving[t].any(1)
        assert np.all((x[test]*y[test]).sum(1)>0.),'Triangle inversion'
    assert np.array_equal(q[:,:2],p[:,:2])
    assert np.array_equal(q[p[:,1]<=1.485],p[p[:,1]<=1.485])
    assert np.array_equal(q[np.abs(p[:,0])>=.022],p[np.abs(p[:,0])>=.022])
    assert np.array_equal(q[p[:,1]>=1.546],p[p[:,1]>=1.546])
    assert np.array_equal(q[~chart],p[~chart])
    for v in (q,dp):
        lo=np.full((w.max()+1,3),np.inf); hi=-lo.copy()
        np.maximum.at(hi,w,v); np.minimum.at(lo,w,v)
        assert (hi-lo).max()<3e-5
    doc['asset'].setdefault('extras',{})['buffer_crc']=hex(zlib.crc32(buf))
    (out/doc['buffers'][0]['uri']).write_bytes(buf)
    (out/'male_body.gltf').write_text(json.dumps(doc,separators=(',',':'))+'\n')
    print(f'Nose: {moving.sum()} UV vertices move forward, maximum {z.max()*1000:.2f} mm.')
if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('base',type=Path);cli.add_argument('out',type=Path)
    args=cli.parse_args()
    assert args.base.resolve()!=args.out.resolve()
    build(args.base,args.out)
