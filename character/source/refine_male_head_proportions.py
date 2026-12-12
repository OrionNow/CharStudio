"""Lengthen the male neck and refine head proportions, retaining the nose–chin plane.

Usage: python refine_male_head_proportions.py BASE_ASSETS OUTPUT_ASSETS [HAIR_EDIT_ASSETS]
HAIR_EDIT_ASSETS optionally contains a male_body.gltf/bin with already-sculpted
hair. Its body mesh is also the source for this pass.
"""
import argparse
import json
from collections import Counter
from pathlib import Path
import zlib
import numpy as np
import transplant_head as gl
from lengthen_male_neck import store
from refine_male_head_concept import nrm, smooth

# Translate by 40 mm in the game's scaled coordinate system.
LIFT = .040 / (1.75 / 1.656900715)
ORBIT = .0034
CROWN = .0055

def shape(y):
    # About 8% across the 43 mm cheek–orbit zone. Give the added space
    # back gradually over the forehead and compress only the crown.
    return (ORBIT * smooth(1.451, 1.494, y) * (1 - smooth(1.550, 1.599, y))
            - CROWN * smooth(1.596, 1.663, y))

def warp(p, w, stem):
    q = p.copy()
    q[:, 1] += LIFT * w
    if stem == 'visor':
        q[:, 1] += ORBIT
    elif stem in ('cap', 'wm_parade_cap', 'wm_field_helmet'):
        # Headgear remains rigid. Lower it very slightly with the crown,
        # leaving the helmet's existing hair clearance.
        q[:, 1] -= .002
    else:
        q[:, 1] += w * shape(p[:, 1])
    return q

def update(src, output, stem):
    doc, raw = gl.read(src, stem)
    buf = bytearray(raw)
    for i, obj in enumerate(doc['meshes']):
        prim, = obj['primitives']
        name, a, t, morphs = gl.mesh((doc, raw), i)
        p = a['POSITION'].astype(float)
        old_n = a['NORMAL'].astype(float)
        _, ids = np.unique(p.round(6),axis=0,return_inverse=True)
        w = np.ones(len(p))
        body = stem == 'male_body' and i == 0
        if body:
            u, v = a['TEXCOORD_0'].T
            w = np.where(u >= 3.5, np.clip(v, 0, 1), (u >= 2.).astype(float))
        q = warp(p, w, stem)
        rigid = stem != 'male_body'
        if rigid:
            store(doc, buf, prim['attributes']['POSITION'], q)
            continue
        def shade(source, dest, normals):
            old = nrm(source, t, ids)
            new = nrm(dest, t, ids)
            sign = 1 if (old * normals).sum() >= 0 else -1
            diff = (new - old) * sign
            nn = normals.copy()
            changed = abs(diff).max(1) > 1e-7
            nn[changed] = gl.norm(normals[changed] + diff[changed]*.8)
            return nn
        fixed = shade(p, q, old_n)
        store(doc, buf, prim['attributes']['POSITION'], q)
        store(doc, buf, prim['attributes']['NORMAL'], fixed)
        for j,(key,m) in enumerate(morphs.items()):
            tattrs = prim['targets'][j]
            delta = m.get('POSITION', np.zeros_like(p))
            # Stature still applies to all headwear/face/hair together.
            # Do not derive the sculpt from morphed stature coordinates.
            if key.startswith('Height') or key.startswith('LegRatio'):
                if 'NORMAL' in m and body:
                    normals = old_n+m['NORMAL']
                    n = shade(p+delta, q+delta, normals)-fixed
                    store(doc,buf,tattrs['NORMAL'],n)
                continue
            v = p + delta
            moved = warp(v, w, stem)
            if 'POSITION' in m:
                store(doc,buf,tattrs['POSITION'],moved-q)
            if 'NORMAL' in m:
                nn = shade(v, moved, old_n+m['NORMAL'])
                store(doc,buf,tattrs['NORMAL'],nn-fixed)
        if body:
            assert np.array_equal(q[w==0],p[w==0])
            assert np.max(abs((q-p)[(w==1)&(p[:,1]<1.451),1]-LIFT))<1e-6
            lo = np.full((ids.max()+1,3),np.inf)
            hi = -lo.copy()
            np.minimum.at(lo,ids,q)
            np.maximum.at(hi,ids,q)
            assert (hi-lo).max() < 4e-6, 'Detached weld'
            edges = Counter((int(b),int(c)) for f in ids[t] for b,c in zip(f,np.roll(f,-1)))
            assert all(n==1 and edges.get((c,b))==1 for (b,c),n in edges.items())
            def crosses(x):
                y=x[t]; return np.cross(y[:,1]-y[:,0],y[:,2]-y[:,0])
            col = (w[t].var(1)>0)&(u[t]>=3.5).all(1)
            col_n=crosses(q)[col]
            radial=q[t[col]].mean(1)*[1,0,1]-[0,0,.003]
            assert np.min(np.sum(col_n*radial,1))>0, 'Neck ring reverses'
            active=(np.max(abs((q-p)[t]),axis=(1,2))>1e-6)&~col
            for k in (0.,.5,1.):
                before=p+k*morphs['LowerChin']['POSITION']
                after=warp(before,w,stem)
                old=crosses(before); new=crosses(after)
                test=active&(np.linalg.norm(old,axis=1)>1e-8)
                assert np.all((old[test]*new[test]).sum(1)>0), 'Head triangle reverses'
        print(f'{name}: {len(t)} triangles (unchanged)')
    doc['asset'].setdefault('extras',{})['buffer_crc']=hex(zlib.crc32(buf))
    (output/doc['buffers'][0]['uri']).write_bytes(buf)
    (output/(stem+'.gltf')).write_text(json.dumps(doc,separators=(',',':'))+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('hair',type=Path,nargs='?')
    args=parser.parse_args()
    assert args.base.resolve()!=args.output.resolve()
    for stem in ('male_body','visor','wm_parade_cap','wm_field_helmet','cap'):
        update(args.hair if args.hair is not None and stem=='male_body' else args.base,args.output,stem)
