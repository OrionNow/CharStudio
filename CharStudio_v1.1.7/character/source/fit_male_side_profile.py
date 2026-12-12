"""Match the horizontal under-chin break without changing the approved three-quarter face."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json,zlib
import numpy as np
from scipy.optimize import minimize
import transplant_head as gl
from fit_study_male_head import shade_normals
from align_male_to_turnaround import donor_rows
from refine_male_neck import smooth

def solve(donor,graft):
    _,a,t,m=graft
    positions=a['POSITION'].astype(float)
    normals=a['NORMAL'].astype(float)
    jaw_delta=m['LowerChin']['POSITION'].astype(float)
    jaw_norm=m['LowerChin']['NORMAL'].astype(float)
    uv=a['TEXCOORD_0']
    selection=np.flatnonzero((uv[:,0]>=1.5)&(uv[:,0]<3.5))
    src=donor_rows(donor)
    assert np.allclose(src[:,9:],uv[selection],rtol=0,atol=6e-7)
    _,first,g=np.unique(positions.round(6),axis=0,return_index=True,return_inverse=True)
    p=positions[first]*1000.
    d=jaw_delta[first]*1000.
    tri=g[t]
    raw=src[:,:3]
    ideal=src[:,3:6]*1000.
    remaining=np.linalg.norm(ideal-p[g[selection]],axis=1)
    x,y,z=p.T
    # The principal side-view mismatch is the high throat point behind the
    # chin. Move the center-front neck and supporting rings as a unit so
    # the ventral jaw can lie flatter without pinching the graft.
    focus=smooth(raw[:,2],.034,.046)*(1-smooth(raw[:,2],.055,.075))*(1-smooth(abs(raw[:,0]),.014,.047))
    focus*=smooth(raw[:,1],1.4158,1.419)* (1-smooth(raw[:,1],1.435,1.449))
    loose=(focus>.06)&(remaining>.04)
    source_weight=np.zeros(len(p));goal=p.copy()
    for row in np.flatnonzero(loose):
        ix=g[selection[row]]
        if focus[row]>source_weight[ix]:
            source_weight[ix]=focus[row]
            goal[ix,1:]=ideal[row,1:]
    support=(1-smooth(abs(x),18,58))*smooth(z,29,46)*(1-smooth(z,52,69))
    support*=smooth(y,1374,1412)*(1-smooth(y,1419,1438))
    follow=(source_weight<.01)&(support>.015)
    source_weight[follow]=.65*support[follow]
    goal[follow,1]-=9.0*support[follow]
    zone=((source_weight>.015)|(support>.035))&(y>1374)&(y<1450)
    idx=np.flatnonzero(zone)
    assert 8<len(idx)<230
    lut=np.full(len(p),-1);lut[idx]=np.arange(len(idx))
    # Pairs model cloth-free anatomical continuity in the original mesh.
    pairs=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
    pairs=pairs[((lut[pairs]>=0).any(axis=1))&(pairs[:,0]!=pairs[:,1])]
    span=np.linalg.norm(p[pairs[:,0]]-p[pairs[:,1]],axis=1)
    pair_weight=.17*np.clip(10./np.maximum(span,2.),.65,2.6)
    scan=tri[(lut[tri]>=0).any(1)]
    def make_constraint(base):
        tri0=base[scan]
        norm=np.cross(tri0[:,1]-tri0[:,0],tri0[:,2]-tri0[:,0])
        area=np.linalg.norm(norm,axis=1)
        valid=area>4e-4
        weight=np.clip(area[valid]/8.,.14,10.)
        return scan[valid],norm[valid]/np.square(area[valid,None]),weight
    constraints=[make_constraint(p),make_constraint(p+d)]
    def f(v,need_gradient=True):
        q=p.copy();q[idx]=v.reshape(-1,3)
        shift=q-p
        mix=source_weight[idx,None]
        residual=(q[idx]-goal[idx])
        plane_bias=np.array([1.,2.1,.62])
        cost=np.sum(3.5*mix*residual**2*plane_bias+.17*shift[idx]**2)
        grad=np.zeros_like(p)
        grad[idx]=7.*mix*residual*plane_bias+.34*shift[idx]
        dif=shift[pairs[:,0]]-shift[pairs[:,1]]
        dd=pair_weight[:,None]*dif
        cost+=np.sum(dd*dif)
        np.add.at(grad,pairs[:,0],2*dd)
        np.add.at(grad,pairs[:,1],-2*dd)
        for j,(faces,nf,ww) in enumerate(constraints):
            r=(q+d*j)[faces]
            ab=r[:,1]-r[:,0]; ac=r[:,2]-r[:,0]
            signed=(np.cross(ab,ac)*nf).sum(1)
            err=np.minimum(0,signed-.30)
            cost+=np.sum(120.*ww*err**2)
            factor=240.*ww[:,None]*err[:,None]
            gb=np.cross(ac,nf)*factor
            gc=np.cross(nf,ab)*factor
            np.add.at(grad,faces[:,0],-gb-gc)
            np.add.at(grad,faces[:,1],gb)
            np.add.at(grad,faces[:,2],gc)
        return cost,grad[idx].ravel()
    size=6.+12.*source_weight[idx,None]
    lo=p[idx]-size
    hi=p[idx]+size
    # Never overshoot the matched front/back outline: let the support
    # vertices move in depth only, and constrain head x/y to the interval
    # from the previous fit to its corresponding reference vertex.
    lo[:,0]=p[idx,0]
    hi[:,0]=p[idx,0]
    lo[:,1]=np.minimum(p[idx,1],goal[idx,1])
    hi[:,1]=np.maximum(p[idx,1],goal[idx,1])
    # Do not let a generic smoothness term widen the nape beyond the
    # available collar clearance or move the shoulders.
    opt=minimize(f,p[idx].ravel(),method='L-BFGS-B',jac=True,
                 bounds=list(zip(lo.ravel(),hi.ravel())),options={'maxiter':270,'ftol':1.e-11})
    delta=np.zeros_like(p)
    delta[idx]=opt.x.reshape(-1,3)-p[idx]
    def minimum_quality(pts,variant):
        f,nf,_=constraints[variant]
        tr=(pts+d*variant)[f]
        return np.min((np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])*nf).sum(1))
    gain=1.
    while min(minimum_quality(p+gain*delta,j) for j in (0,1))<.10:
        gain*=.9
        if gain<.1:
            raise ValueError("A revision would fold the collar")
    # Symmetric welded offsets; don’t round or rewrite fixed vertices.
    dp=gain*delta[g]*.001
    q=positions+dp
    qn=normals.copy()
    qa=positions+jaw_delta
    alt=jaw_norm.copy()
    changed=np.linalg.norm(dp,axis=1)>1e-7
    b=shade_normals(gl,q,t)-shade_normals(gl,positions,t)
    c=shade_normals(gl,qa+dp,t)-shade_normals(gl,qa,t)
    qn[changed]=gl.norm(normals[changed]+b[changed])
    alt[changed]=gl.norm(normals[changed]+jaw_norm[changed]+c[changed])-qn[changed]
    assert np.max(np.abs(dp[positions[:,1]<=1.374]))==0.
    r_new=np.linalg.norm(ideal-q[selection]*1000.,axis=1)
    before=np.average(remaining[loose],weights=focus[loose])
    after=np.average(r_new[loose],weights=focus[loose])
    quality=min(minimum_quality(p+gain*delta,j) for j in (0,1))
    assert after<before and quality>=.10
    print(f'{len(idx)} editable welded groups. Weighted residual {before:.3f} -> {after:.3f} mm; minimum triangle orientation quality {quality:.3f}.')
    return q,qn,alt

def main():
    pa=ArgumentParser(description=__doc__)
    pa.add_argument('before',type=Path)
    pa.add_argument('out',type=Path)
    args=pa.parse_args()
    assert args.before.resolve()!=args.out.resolve()
    source=gl.read(args.before,'male_body')
    q,n,v=solve(gl.mesh(gl.read(args.before,'female_body')),gl.mesh(source))
    doc,raw=source
    mesh=doc['meshes'][0]
    prim=mesh['primitives'][0]
    out=bytearray(raw)
    def put(i,a):
        ac=doc['accessors'][i]
        view=doc['bufferViews'][ac['bufferView']]
        v=np.ndarray(a.shape,dtype='<f4',buffer=out,offset=view.get('byteOffset',0)+ac.get('byteOffset',0))
        v[:]=a
        if 'min' in ac:ac.update(min=v.min(0).tolist(),max=v.max(0).tolist())
    put(prim['attributes']['POSITION'],q)
    put(prim['attributes']['NORMAL'],n)
    put(prim['targets'][mesh['extras']['targetNames'].index('LowerChin')]['NORMAL'],v)
    doc['asset'].setdefault('extras',{})['buffer_crc']=hex(zlib.crc32(out))
    (args.out/doc['buffers'][0]['uri']).write_bytes(out)
    (args.out/'male_body.gltf').write_text(json.dumps(doc,separators=(',',':'))+'\n')
if __name__=='__main__':main()
