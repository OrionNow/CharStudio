"""Join the approved head to the original female body without re-fitting its torso.

Usage: python character/source/transplant_head.py ORIGINAL_ASSETS DONOR_ASSETS OUTPUT_ASSETS
Dependencies: NumPy. OUTPUT_ASSETS must not be either input folder.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from pathlib import Path
import json
import zlib

import numpy as np
from head_registration import register_mesh

BASE_CUT=1.394
DONOR_CUT=1.418
NECK_MATCH=.006
NECK_RIGID=1.435
DT={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}
COUNT={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}

def read(folder, stem):
    doc=json.loads((folder/(stem+'.gltf')).read_text())
    return doc,(folder/doc['buffers'][0]['uri']).read_bytes()

def array(doc,buffer,k):
    a=doc['accessors'][k]
    view=doc['bufferViews'][a['bufferView']]
    dt=np.dtype(DT[a['componentType']])
    width=COUNT[a['type']]
    q=np.ndarray((a['count'],width),dtype=dt,buffer=buffer,
                 offset=view.get('byteOffset',0)+a.get('byteOffset',0),
                 strides=(view.get('byteStride',width*dt.itemsize),dt.itemsize)).copy()
    return q.astype(float)/np.iinfo(dt).max if a.get('normalized') else q

def mesh(source, i=0):
    doc,buffer=source
    m=doc['meshes'][i]; prim,=m['primitives']
    a={k:array(doc,buffer,v) for k,v in prim['attributes'].items()}
    f=array(doc,buffer,prim['indices']).reshape(-1,3)
    targets={n:{k:array(doc,buffer,v) for k,v in d.items()}
             for n,d in zip(m.get('extras',{}).get('targetNames',()),prim.get('targets',()))}
    return m['name'],a,f,targets

def emit(out,stem,objects,atlas=False):
    buf=bytearray(); views=[]; access=[]
    def add(a,kind,component=5126,bounds=False):
        while len(buf)%4:buf.append(0)
        data=np.asarray(a,dtype=DT[component])
        raw=data.tobytes()
        view=dict(buffer=0,byteOffset=len(buf),byteLength=len(raw),
                  target=34963 if kind=='SCALAR' else 34962)
        buf.extend(raw); views.append(view)
        v=dict(bufferView=len(views)-1,componentType=component,count=len(data),type=kind)
        if bounds:v.update(min=data.min(0).tolist(),max=data.max(0).tolist())
        access.append(v)
        return len(access)-1
    meshes=[]
    for name,a,t,targets in objects:
        attrs={k:add(v,'VEC'+str(v.shape[1]),bounds=k=='POSITION') for k,v in a.items()}
        p=dict(attributes=attrs,indices=add(t.ravel(),'SCALAR',5123 if t.max()<65536 else 5125))
        m=dict(name=name,primitives=[p])
        if atlas:p['material']=0
        if targets:
            m.update(weights=[0.]*len(targets),extras={'targetNames':list(targets)})
            p['targets']=[{k:add(v,'VEC3',bounds=k=='POSITION') for k,v in d.items()} for d in targets.values()]
        meshes.append(m)
    doc=dict(asset=dict(version='2.0',generator='CharStudio head and neck transplant',
             extras={'buffer_crc':hex(zlib.crc32(buf))}),scene=0,
             scenes=[dict(nodes=list(range(len(meshes))))],
             nodes=[dict(mesh=i,name=m['name']) for i,m in enumerate(meshes)],
             meshes=meshes,bufferViews=views,accessors=access,
             buffers=[dict(uri=stem+'.bin',byteLength=len(buf))])
    if atlas:
        doc.update(images=[dict(uri='female_512.png')],textures=[dict(source=0)],
                   materials=[dict(name='Original body',pbrMetallicRoughness=dict(
                   baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.94))])
    (out/(stem+'.bin')).write_bytes(buf)
    (out/(stem+'.gltf')).write_text(json.dumps(doc,separators=(',',':'))+'\n')

def norm(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-12)

def shift_neck(y,offset):
    t=np.clip((y-DONOR_CUT)/(NECK_RIGID-DONOR_CUT),0.,1.)
    return y+offset+NECK_MATCH*(1-t*t*(3-2*t))

def donor_transform(a,targets,offset):
    y=a['POSITION'][:,1].astype(float)
    t=np.clip((y-DONOR_CUT)/(NECK_RIGID-DONOR_CUT),0.,1.)
    a['POSITION'][:,1]=shift_neck(y,offset)
    slope=1.-NECK_MATCH*6*t*(1.-t)/(NECK_RIGID-DONOR_CUT)
    active=slope<.999999
    def reorient(n):
        r=n[active].copy(); length=np.linalg.norm(r,axis=1,keepdims=True)
        r[:,1]/=slope[active]
        return norm(r)*length
    n=a['NORMAL']; base=reorient(n)
    for d in targets.values():
        d['NORMAL'][active]=reorient(n+d['NORMAL'])-base
        # Each shape uses the same rest-space registration at the collar;
        # rigid translation (incl. Height) remains rigid above the neck.
        d['POSITION'][active,1]*=slope[active]
    n[active]=base

def key(v):
    return tuple(np.round(v[:3],6))

def join_body(body,head,offset):
    name,a,ta,ma=body
    _,b,tb,mb=head
    names=list(a)
    widths=np.cumsum([0]+[a[k].shape[1] for k in names])
    stride=widths[-1]; uv_at=widths[names.index('TEXCOORD_0')]
    names0=list(ma)
    def squash(attrs,morph):
        d=np.zeros((len(attrs['POSITION']),3))
        vectors=[attrs[k] for k in names]
        for m in names0:
            vectors.extend(morph.get(m,{}).get(k,d) for k in ('POSITION','NORMAL'))
        return np.column_stack(vectors)
    # Elevations used for clipping are in each rig's unregistered coordinates.
    # Interpolate attributes by the same spatial edge fractions.
    lo,hi=squash(a,ma),squash(b,mb)
    acc=[]; faces=[]; rings=[]
    def put(v):
        i=len(acc); acc.append(v); return i
    def clip(data,triangles,y,upper):
        ids0={}; ring=[]
        def original(i):
            if i not in ids0:ids0[i]=put(data[i].copy())
            return ids0[i]
        for f in triangles:
            poly=[]
            for i,j in zip(f,np.roll(f,-1)):
                va,vb=data[i],data[j]
                da,db=va[1]-y,vb[1]-y
                if (da>=0) if upper else (da<=0):poly.append(original(i))
                if da*db<0:
                    q=va+(vb-va)*(da/(da-db))
                    q[1]=y
                    poly.append(put(q))
            for e in range(1,len(poly)-1):
                faces.append((poly[0],poly[e],poly[e+1]))
            for i,j in zip(poly,np.roll(poly,-1)):
                if i!=j and abs(acc[i][1]-y)<1e-8 and abs(acc[j][1]-y)<1e-8 and key(acc[i])!=key(acc[j]):
                    ring.append((i,j))
        return ring
    rings.append(clip(lo,ta,BASE_CUT,False))
    split=len(acc)
    rings.append(clip(hi,tb,DONOR_CUT,True))
    donor_records=np.array(acc[split:])
    donor_attrs={k:donor_records[:,widths[i]:widths[i+1]] for i,k in enumerate(names)}
    donor_targets={m:{k:donor_records[:,stride+i*6+j*3:stride+i*6+(j+1)*3]
                      for j,k in enumerate(('POSITION','NORMAL'))} for i,m in enumerate(names0)}
    donor_transform(donor_attrs,donor_targets,offset)
    register_mesh(donor_attrs,donor_targets)
    donor_attrs['TEXCOORD_0'][:,0]+=2.
    acc[split:]=list(donor_records)
    def sort_ring(edges,s):
        graph=defaultdict(set); ids={}
        for i,j in edges:
            a,b=key(acc[i]),key(acc[j])
            graph[a].add(b); graph[b].add(a)
            ids.setdefault(a,i);ids.setdefault(b,j)
        assert 8<len(ids)<100 and all(len(x)==2 for x in graph.values()),(s,len(ids))
        zz=[v[2] for v in ids]
        zc=(min(zz)+max(zz))*.5
        start=min(ids,key=lambda v:(abs(v[0]) if v[2]<zc else 1.,v[2]))
        route=[start]; prev=None
        while True:
            at=route[-1]
            nxt=next(w for w in sorted(graph[at]) if w!=prev)
            if nxt==start:break
            assert nxt not in route
            route.append(nxt);prev=at
        assert len(route)==len(ids), 'Unexpected disconnected collar loop'
        coords=np.array(route)
        if np.sum(coords[:,0]*np.roll(coords[:,2],-1)-coords[:,2]*np.roll(coords[:,0],-1))<0:
            route=[route[0]]+route[1:][::-1]
        coords=np.array(route)
        zscale=(max(zz)-min(zz))*.5
        xscale=np.max(abs(coords[:,0]))
        phase=np.unwrap(np.arctan2((coords[:,2]-zc)/zscale,coords[:,0]/xscale))
        phase=np.maximum.accumulate((phase-phase[0])/(2*np.pi))
        ends=[]
        for u in route:
            r=acc[ids[u]].copy()
            # The bridge uses a small blend of the two skin palettes.
            r[uv_at:uv_at+2]=[4.,s]
            ends.append(put(r))
        return ends+[ends[0]],np.r_[phase,1.]
    x,theta=sort_ring(rings[0],0.)
    y,phi=sort_ring(rings[1],1.)
    i=j=0
    while i+1<len(x) or j+1<len(y):
        tx=theta[i+1] if i+1<len(x) else 2.
        ty=phi[j+1] if j+1<len(y) else 2.
        if tx<=ty:
            faces.append((x[i],y[j],x[i+1]));i+=1
        else:
            faces.append((x[i],y[j],y[j+1]));j+=1
    records=np.asarray(acc); faces=np.asarray(faces)
    pos=records[:,:3]
    # Every geometric edge (including UV splits) must be sewn exactly twice.
    unique,ids=np.unique(pos.round(6),axis=0,return_inverse=True)
    edges=Counter((i,j) for tr in ids[faces] for i,j in zip(tr,np.roll(tr,-1)))
    assert all(n==1 and edges.get((j,i))==1 for (i,j),n in edges.items()),'Collar is not a closed, consistently wound shell'
    # Welded copies must not open when any individual morph is applied.
    groups=defaultdict(list)
    for i,k in enumerate(ids):groups[k].append(i)
    worst=0.
    for rows in groups.values():
        displacements=records[rows,stride:].reshape(len(rows),len(ma),2,3)[:,:,0,:]
        worst=max(worst,float(np.ptp(displacements,axis=0).max()))
    assert worst<3.e-5, f'Discontinuous slider at welded vertex: {worst}'
    print(f'Closed neck join, {len(x)-1} original and {len(y)-1} donor collar sections; {len(faces)} triangles.')
    # This is a single skin surface; seam and donor UV zones are render-only.
    attrs={k:records[:,widths[i]:widths[i+1]] for i,k in enumerate(names)}
    morph={m:{k:records[:,stride+i*6+j*3:stride+i*6+(j+1)*3]
             for j,k in enumerate(('POSITION','NORMAL'))} for i,m in enumerate(names0)}
    return name,attrs,faces,morph

def main():
    p=ArgumentParser(description=__doc__)
    for k in ('original','donor','output'):p.add_argument(k,type=Path)
    args=p.parse_args()
    original,donor,out=args.original,args.donor,args.output
    assert out.resolve() not in (original.resolve(),donor.resolve())
    out.mkdir(parents=True,exist_ok=True)
    spec=read(original,'female_body')
    latest=read(donor,'female_body')
    base_head=mesh(spec)
    donor_head=mesh(latest)
    offset=float(base_head[1]['POSITION'][:,1].max()-donor_head[1]['POSITION'][:,1].max())
    graft=join_body(base_head,donor_head,offset)
    objects=[graft]
    for i in range(1,len(latest[0]['meshes'])):
        item=mesh(latest,i)
        item[1]['POSITION'][:,1]+=offset
        register_mesh(item[1],item[3],accessory=True)
        item[1]['TEXCOORD_0'][:,0]+=2.
        objects.append(item)
    emit(out,'female_body',objects,True)
    for stem in ('female_cap','female_visor'):
        obj=mesh(read(donor,stem))
        obj[1]['POSITION'][:,1]+=offset
        register_mesh(obj[1],obj[3],accessory=True)
        emit(out,stem,[obj])
    print('Restored the prior skull proportions with the original two face shapes.')

if __name__=='__main__':main()
