"""Extend the v1.1.7 male neck without reshaping the approved head.

Run from the source directory with the original and working character/assets
directories as separate arguments. The neutral offset is approximately 6 mm.
"""
from collections import Counter
from pathlib import Path
import argparse
import json
import zlib

import numpy as np
import transplant_head as gl

LIFT = .006

def store(doc, buf, idx, values):
    acc = doc['accessors'][idx]
    view = doc['bufferViews'][acc['bufferView']]
    assert acc['componentType'] == 5126 and acc['type'] == 'VEC3'
    dst = np.ndarray((acc['count'], 3), dtype='<f4', buffer=buf,
        offset=view.get('byteOffset', 0) + acc.get('byteOffset', 0),
        strides=(view.get('byteStride', 12), 4))
    dst[:] = values
    if 'min' in acc:
        acc['min'] = dst.min(0).tolist()
        acc['max'] = dst.max(0).tolist()

def update(src, out, stem):
    doc, original = gl.read(src, stem)
    buf = bytearray(original)
    for i, mesh in enumerate(doc['meshes']):
        prim, = mesh['primitives']
        _, attrs, faces, morphs = gl.mesh((doc, original), i)
        p = attrs['POSITION'].astype(float)
        q = p.copy()
        if stem != 'male_body' or i:
            q[:, 1] += LIFT
        else:
            uv = attrs['TEXCOORD_0']
            bridge = uv[:, 0] >= 3.5
            donor = (uv[:, 0] >= 2.) & ~bridge
            weight = np.where(bridge, uv[:, 1], donor.astype(float))
            q[:, 1] += LIFT * weight
            # The duplicated UV seam corners must stay spatially welded.
            _, ids = np.unique(p.round(6), axis=0, return_inverse=True)
            lo = np.full(ids.max()+1, np.inf)
            hi = -lo
            np.minimum.at(lo, ids, weight)
            np.maximum.at(hi, ids, weight)
            assert np.all(lo == hi)
            _, welded = np.unique(q.round(6), axis=0, return_inverse=True)
            edges = Counter((int(a),int(b)) for tri in welded[faces] for a,b in zip(tri,np.roll(tri,-1)))
            assert all(n==1 and edges.get((b,a))==1 for (a,b),n in edges.items())
            stitch = bridge[faces].all(axis=1)
            seam = np.isin(ids, ids[bridge])
            def normals(pos, strict=True):
                t = pos[faces[stitch]]
                n = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
                ray = t.mean(axis=1)
                ray[:,1] = 0.
                ray[:,2] -= .003
                if strict:
                    assert np.all((n*ray).sum(axis=1)>0), 'Inward neck triangle'
                acc = np.zeros((ids.max()+1, 3))
                for corners in faces[stitch].T:
                    np.add.at(acc, ids[corners], n)
                return gl.norm(acc[ids[seam]])
            n0 = attrs['NORMAL'].copy()
            n1 = n0.copy()
            n1[seam] = gl.norm(n0[seam] + .38*(normals(q)-normals(p)))
            store(doc, buf, prim['attributes']['NORMAL'], n1)
            for j,(name, morph) in enumerate(morphs.items()):
                if 'NORMAL' not in morph: continue
                pos_delta = morph.get('POSITION', np.zeros_like(p))
                value = morph['NORMAL'].copy()
                target = n0[seam] + value[seam]
                target = gl.norm(target + .38*(normals(q+pos_delta,False)-normals(p+pos_delta,False)))
                value[seam] = target - n1[seam]
                store(doc, buf, prim['targets'][j]['NORMAL'], value)
            assert np.array_equal(q[weight==0],p[weight==0])
            assert np.allclose((q-p)[donor], [0,LIFT,0])
        store(doc, buf, prim['attributes']['POSITION'], q)
    extra = doc.get('asset',{}).get('extras',{})
    if 'buffer_crc' in extra: extra['buffer_crc'] = hex(zlib.crc32(buf))
    (out/doc['buffers'][0]['uri']).write_bytes(buf)
    (out/(stem+'.gltf')).write_text(json.dumps(doc,separators=(',',':'))+'\n')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    assert args.source.resolve()!=args.output.resolve()
    for stem in ('male_body','cap','visor'):
        update(args.source,args.output,stem)
