"""Move the male head/neck junction below the reference jaw instead of lifting the jaw."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
import numpy as np
import transplant_head as gl
from fit_study_male_head import CROWN,DONOR_CROWN,study,shade_normals,smooth

def knit(native, female, center_y, donor_cut):
    name,a,fa,ma=native
    _,b,fb,mb=female
    keys=list(a)
    columns=np.cumsum([0]+[a[k].shape[1] for k in keys])
    stride=columns[-1]
    uv_index=columns[keys.index('TEXCOORD_0')]
    shape_names=list(ma)
    def pack(attrs,ms):
        zeros=np.zeros_like(attrs['POSITION'],dtype=float)
        data=[attrs[k] for k in keys]
        for m in shape_names:
            data.extend(ms.get(m,{}).get(k,zeros) for k in ('POSITION','NORMAL'))
        return np.column_stack(data)
    lo=pack(a,ma)
    p=a['POSITION'].astype(float)
    # The lower junction is a bowl, not a plane: it dips below the
    # prospective jaw centrally and rises out of the untouched shoulders.
    body_dist=p[:,1]-(center_y+.030*smooth(abs(p[:,0]),.051,.105))
    b={k:v.copy().astype(float) for k,v in b.items()}
    raw=b['POSITION'].copy()
    pose=raw+mb['LowerChin']['POSITION']
    head=study(pose)
    base_norm=b['NORMAL']+mb['LowerChin']['NORMAL']
    head_norm=gl.norm(base_norm+shade_normals(gl,head,fb)-shade_normals(gl,pose,fb))
    head[:,1]+=CROWN-DONOR_CROWN
    b['POSITION']=head
    b['NORMAL']=head_norm
    b['TEXCOORD_1'][:]=[1.,0.]
    # Keep the alternate jaw control on the new base. It fades before
    # the collar ring so the opening cannot split when toggled.
    x,y,z=head.T
    goal=head.copy()
    jaw=np.exp(-((y-1.430)/.024)**2)*smooth(z,.033,.076)*smooth(raw[:,1],donor_cut,donor_cut+.018)
    goal[:,0]+=x*.085*jaw
    goal[:,1]-=.0024*jaw
    goal[:,2]+=.0029*jaw
    alt_norm=shade_normals(gl,goal,fb)-shade_normals(gl,head,fb)
    donor_m={
        'LowerChin':{'POSITION':goal-head,'NORMAL':alt_norm},
        'HeightPlus':{'POSITION':np.tile([0.,.22,0.],(len(head),1))},
        'HeightMinus':{'POSITION':np.tile([0.,-.18,0.],(len(head),1))}
    }
    hi=pack(b,donor_m)
    records=[]; tris=[]
    def put(v):
        records.append(v.copy())
        return len(records)-1
    def clip(rows, faces, distance, upper):
        ids={}; ring=[]
        d=distance if upper else -distance
        for f in faces:
            poly=[]
            for i,j in zip(f,np.roll(f,-1)):
                s,t=d[i],d[j]
                if s>=0:
                    if i not in ids:ids[i]=put(rows[i])
                    poly.append((ids[i],abs(s)<1e-10))
                if s*t<0:
                    row=rows[i]+(rows[j]-rows[i])*(s/(s-t))
                    poly.append((put(row),True))
            if len(poly)<3:continue
            for i in range(1,len(poly)-1):
                tris.append((poly[0][0],poly[i][0],poly[i+1][0]))
            for (i,e),(j,f2) in zip(poly,poly[1:]+poly[:1]):
                if e and f2 and gl.key(records[i])!=gl.key(records[j]):
                    ring.append((i,j))
        return ring
    ringlo=clip(lo,fa,body_dist,False)
    body_faces=len(tris)
    ringhi=clip(hi,fb,raw[:,1]-donor_cut,True)
    body_and_head_faces=len(tris)
    def cycle(edges,tint):
        near=defaultdict(set)
        ids={}
        for i,j in edges:
            a,b=gl.key(records[i]),gl.key(records[j])
            near[a].add(b);near[b].add(a)
            ids.setdefault(a,i);ids.setdefault(b,j)
        assert len(ids)>7 and all(len(w)==2 for w in near.values()),(tint,[len(w) for w in near.values()])
        zc=.5*(min(k[2] for k in ids)+max(k[2] for k in ids))
        a=min(ids,key=lambda q:(abs(q[0]) if q[2]<zc else 1.,q[2]))
        path=[a];prev=None
        while True:
            nxt=next(v for v in sorted(near[path[-1]]) if v!=prev)
            if nxt==a:break
            assert nxt not in path
            prev=path[-1];path.append(nxt)
        assert len(path)==len(ids)
        xyz=np.array(path)
        if np.sum(xyz[:,0]*np.roll(xyz[:,2],-1)-xyz[:,2]*np.roll(xyz[:,0],-1))<0:
            path=[path[0]]+path[:0:-1]
            xyz=np.array(path)
        a=np.unwrap(np.arctan2((xyz[:,2]-zc)/max(.001,np.ptp(xyz[:,2])*.5),xyz[:,0]/max(.001,max(abs(xyz[:,0])))))
        a=np.maximum.accumulate((a-a[0])/(2*np.pi))
        vertices=[]
        for v in path:
            r=records[ids[v]].copy()
            r[uv_index:uv_index+2]=[4.,tint]
            vertices.append(put(r))
        return vertices+[vertices[0]],np.r_[a,1.]
    lower,lp=cycle(ringlo,0.)
    upper,up=cycle(ringhi,1.)
    # Select the winding of the bridge by outward projection and aspect
    # ratio, not just nearest angular phase. This avoids thin inward fans
    # when a lower shoulder ring has fewer vertices than the donor rim.
    nl,nh=len(lower)-1,len(upper)-1
    cost=np.full((nl+1,nh+1),np.inf)
    prev={}
    cost[0,0]=0.
    def edge_cost(f,angle):
        p,q,r=[records[j][:3] for j in f]
        n=np.cross(q-p,r-p)
        c=(p+q+r)/3.
        ray=np.array([c[0],0.,c[2]-.003])
        area=np.linalg.norm(n)
        align=float(n@ray)/max(1e-12,area*np.linalg.norm(ray))
        thin=(np.linalg.norm(q-p)**2+np.linalg.norm(r-q)**2+np.linalg.norm(p-r)**2)/max(area,2.e-8)
        return .19*thin+20*angle**2+1000*max(0.,.013-align)**2+2.*(1-align)
    for l in range(nl+1):
        for h in range(nh+1):
            allow=[]
            if l<nl:
                allow.append((l+1,h,(lower[l],upper[h],lower[l+1]),.5*(lp[l]+lp[l+1])-up[h]))
            if h<nh:
                allow.append((l,h+1,(lower[l],upper[h],upper[h+1]),lp[l]-.5*(up[h]+up[h+1])))
            for a,b,f,angle in allow:
                c=cost[l,h]+edge_cost(f,angle)
                if c<cost[a,b]:
                    cost[a,b]=c
                    prev[a,b]=(l,h,f)
    l,h=nl,nh
    band=[]
    while l or h:
        l,h,f=prev[l,h]
        band.append(f)
    tris+=band[::-1]
    rows=np.array(records)
    f=np.array(tris)
    p=rows[:,:3]
    _,weld=np.unique(p.round(6),axis=0,return_inverse=True)
    edges=Counter((i,j) for t in weld[f] for i,j in zip(t,np.roll(t,-1)))
    assert all(n==1 and edges.get((j,i))==1 for (i,j),n in edges.items()),'Non-manifold neck join'
    stitch=f[body_and_head_faces:]
    # A collar-band triangle must face out rather than fold in on itself.
    c=p[stitch].mean(1)
    fn=np.cross(p[stitch[:,1]]-p[stitch[:,0]],p[stitch[:,2]]-p[stitch[:,0]])
    outward=c.copy();outward[:,1]=0;outward[:,2]-=.003
    ratio=(fn*outward).sum(1)/np.maximum(1e-12,np.linalg.norm(fn,axis=1)*np.linalg.norm(outward,axis=1))
    print(f'Band {len(lower)-1} / {len(upper)-1} corners; orientation range {ratio.min():.3f} to {ratio.max():.3f}')
    assert ratio.min()>0., "Inward-facing bridge triangle"
    # Share normals at the stitched rim; retain the original faceted
    # normals across the visible face and lower, untouched shoulders.
    seam=np.isin(weld,np.unique(weld[stitch]))
    normal=rows[:,3:6].copy()
    welded_normals=shade_normals(gl,p,f)
    rows[seam,3:6]=gl.norm(.57*normal[seam]+.43*welded_normals[seam])

    for j,m in enumerate(shape_names):
        q=rows[:,stride+j*6:stride+j*6+3]
        l=np.full((weld.max()+1,3),np.inf);h=-l
        np.minimum.at(l,weld,q);np.maximum.at(h,weld,q)
        assert np.max(abs(h-l))<4.e-5,f'Morph splits the collar: {m}'
    attrs={k:rows[:,columns[j]:columns[j+1]] for j,k in enumerate(keys)}
    ms={m:{k:rows[:,stride+i*6+j*3:stride+i*6+(j+1)*3] for j,k in enumerate(('POSITION','NORMAL'))} for i,m in enumerate(shape_names)}
    print('Lower/upper seam elevations (mm):',np.round(1000*p[lower,1].min(),2),np.round(1000*p[lower,1].max(),2),np.round(1000*p[upper,1].min(),2),np.round(1000*p[upper,1].max(),2))
    print(f'Unchanged native torso retained; {body_faces} body and collar-cut triangles before graft.')
    return name,attrs,f,ms

def main():
    a=ArgumentParser(description=__doc__)
    a.add_argument('published',type=Path)
    a.add_argument('before',type=Path)
    a.add_argument('out',type=Path)
    a.add_argument('--lower-cut',type=float,default=1.373)
    a.add_argument('--donor-cut',type=float,default=1.4143)
    v=a.parse_args()
    assert v.out.resolve() not in (v.published.resolve(),v.before.resolve())
    src=gl.read(v.published,'male_body')
    before=gl.read(v.before,'male_body')
    donor=gl.read(v.published,'female_body')
    graft=knit(gl.mesh(src),gl.mesh(donor),v.lower_cut,v.donor_cut)
    gl.emit(v.out,'male_body',[graft,*[gl.mesh(before,i) for i in range(1,len(before[0]['meshes']))]],atlas=True)
    p=v.out/'male_body.gltf';j=json.loads(p.read_text())
    for key in ('materials','textures','images','samplers'):
        if key in before[0]:j[key]=before[0][key]
    p.write_text(json.dumps(j,separators=(',',':'))+'\n')
if __name__=='__main__':main()
