"""Center one original Hair 1 ponytail and turn it back with a rigid 45° yaw."""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
import json
import shutil
from tempfile import TemporaryDirectory
import numpy as np
from transplant_head import read,mesh,emit

def retain_original_tail(hair):
    name,attrs,triangles,targets=hair
    p=attrs['POSITION']
    _,weld,ids=np.unique(p.round(6),axis=0,return_index=True,return_inverse=True)
    ids=ids.reshape(-1)
    adjacency=defaultdict(set)
    for f in ids[triangles]:
        for u,v in zip(f,np.roll(f,-1)):
            adjacency[u].add(v)
            adjacency[v].add(u)
    remaining=set(adjacency)
    components=[]
    while remaining:
        group=[remaining.pop()]
        for a in group:
            nearby=sorted(adjacency[a]&remaining)
            remaining.difference_update(nearby)
            group.extend(nearby)
        components.append(group)
    assert sorted(map(len,components))==[13,13,32], "Use the unedited Retro Face asset."
    shell=max(components,key=len)
    right=max((g for g in components if g!=shell),key=lambda g:p[weld[g],0].mean())
    ring=p[weld[right]]
    # Use the center of the original four root/upper tie corners. This
    # leaves the lopsided bend and tapered tip exactly as originally made.
    tie=ring[ring[:,1]>ring[:,1].max()-.008]
    assert len(tie)==4
    horizontal=np.float32(tie[:,0].mean())
    face=triangles[np.isin(ids[triangles],shell+right).all(axis=1)]
    keep,index=np.unique(face.ravel(),return_inverse=True)
    tail=np.isin(ids[keep],right)
    art={k:v[keep].copy() for k,v in attrs.items()}
    # +45° about the nape tie turns the natural outward bend back,
    # reducing the tip's front-view lean without reshaping the mesh.
    pivot=np.array((horizontal,tie[:,1].mean(),tie[:,2].mean()),dtype=float)
    angle=np.pi/4
    c,s=np.cos(angle),np.sin(angle)
    turn=np.array(((c,0,s),(0,1,0),(-s,0,c)))
    center=np.array((0,pivot[1],pivot[2]))
    art['POSITION'][tail]=(p[keep[tail]]-pivot)@turn.T+center
    art['NORMAL'][tail]=attrs['NORMAL'][keep[tail]]@turn.T
    blend={key:{k:v[keep].copy() for k,v in value.items()} for key,value in targets.items()}
    for key in blend:
        for k,v in blend[key].items():
            if k in ('POSITION','NORMAL'):
                v[tail]=v[tail]@turn.T
    np.testing.assert_array_equal(art['POSITION'][:,1],p[keep,1])
    np.testing.assert_array_equal(art['POSITION'][~tail],p[keep[~tail]])
    points0=p[keep[tail]].astype(float)
    points1=art['POSITION'][tail].astype(float)
    dist=lambda q:np.linalg.norm(q[:,None]-q[None,:],axis=2)
    np.testing.assert_allclose(dist(points0),dist(points1),atol=2e-7)
    print(f'Original +X ponytail centered from X={float(horizontal)*100:.3f} cm, rigid +45° yaw about upper tie.')
    return name,art,index.reshape(-1,3),blend

def build(assets):
    doc=read(assets,'female_body')
    parts=[mesh(doc,i) for i in range(len(doc[0]['meshes']))]
    assert parts[1][0]=='Hair'
    parts[1]=retain_original_tail(parts[1])
    with TemporaryDirectory(prefix='original-tail-') as temp:
        temp=Path(temp)
        emit(temp,'female_body',parts,atlas=True)
        out=temp/'female_body.gltf'
        desc=json.loads(out.read_text())
        for k in ('images','textures','materials'):
            desc[k]=doc[0][k]
        out.write_text(json.dumps(desc,separators=(',',':'))+'\n')
        for k in ('female_body.gltf','female_body.bin'):
            shutil.copyfile(temp/k,assets/k)

if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    build(cli.parse_args().assets)
