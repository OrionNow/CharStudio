"""Rebalance female Bust projection while keeping width, drop and base geometry.

    python character/source/scale_bust_depth.py character/assets
    python character/source/scale_bust_depth.py character/assets --verify-against OLD_ASSETS
"""
from argparse import ArgumentParser
from pathlib import Path
import json
import zlib

import numpy as np

FACTOR = np.float32(.75)
STEMS = ('female_body', 'coat', 'jacket', 'cargo', 'dress', 'lab',
         'officer', 'suit', 'field')
TARGETS = ('BustPlus', 'BustMinus')
COMPONENTS = {5126:'<f4', 5121:'u1', 5123:'<u2', 5125:'<u4'}
WIDTHS = {'SCALAR':1, 'VEC2':2, 'VEC3':3, 'VEC4':4}


def view(doc, blob, index):
    a = doc['accessors'][index]
    assert 'sparse' not in a and not a.get('normalized')
    v = doc['bufferViews'][a['bufferView']]
    assert v['buffer'] == 0
    dt = np.dtype(COMPONENTS[a['componentType']])
    width = WIDTHS[a['type']]
    return np.ndarray((a['count'], width), dtype=dt, buffer=blob,
                      offset=v.get('byteOffset',0)+a.get('byteOffset',0),
                      strides=(v.get('byteStride',width*dt.itemsize),dt.itemsize))


def geo_normals(positions, triangles, copies):
    """Calculate a geometry-only differential, welded across atlas seams."""
    face = positions[triangles]
    normal = np.cross(face[:,1]-face[:,0], face[:,2]-face[:,0])
    total = np.zeros((int(copies.max())+1,3),dtype=float)
    indices = copies[triangles]
    for corner in indices.T:
        np.add.at(total,corner,normal)
    return (total/np.maximum(np.linalg.norm(total,axis=1,keepdims=True),1e-12))[copies]


def transformed(path):
    doc = json.loads(path.read_text())
    raw = (path.parent/doc['buffers'][0]['uri']).read_bytes()
    blob = bytearray(raw)
    counts = {}
    for mesh in doc['meshes']:
        names = mesh.get('extras',{}).get('targetNames',())
        if path.stem == 'female_body' and mesh.get('name') != 'FemaleBody':
            continue       # All hair meshes are outside this change.
        assert all(name in names for name in TARGETS), path
        for prim in mesh['primitives']:
            assert prim.get('mode',4)==4
            p = view(doc,blob,prim['attributes']['POSITION']).astype(float)
            n = view(doc,blob,prim['attributes']['NORMAL']).astype(float)
            triangles = view(doc,blob,prim['indices']).reshape(-1,3)
            _, copies = np.unique(p.round(6), axis=0, return_inverse=True)
            # Geometry winding may differ from vertex normals in generated
            # meshes. Use the source's orientation for the normal correction.
            rest = geo_normals(p,triangles,copies)
            orientation = 1 if np.sum(n*rest)>=0 else -1
            for name in TARGETS:
                spec = prim['targets'][names.index(name)]
                position, normal = (view(doc,blob,spec[k]) for k in ('POSITION','NORMAL'))
                assert position.dtype==np.float32 and normal.dtype==np.float32
                changed = position[:,2]!=0
                counts[name] = counts.get(name,0)+np.count_nonzero(changed)
                if not np.any(changed):
                    continue
                old = p+position
                position[:,2] *= FACTOR
                new = p+position
                adjustment = orientation*(geo_normals(new,triangles,copies)-
                                          geo_normals(old,triangles,copies))
                active = np.any(adjustment!=0,axis=1)
                # Retain authored normal layering; only change vertices
                # influenced by triangles whose area/angle actually changed.
                normal[active] = normal[active] + adjustment[active]
                # glTF morph POSITION accessor bounds must track the update.
                bounds = doc['accessors'][spec['POSITION']]
                if 'min' in bounds: bounds['min'][2] = float(position[:,2].min())
                if 'max' in bounds: bounds['max'][2] = float(position[:,2].max())
    extras = doc.get('asset',{}).get('extras',{})
    if 'buffer_crc' in extras:
        extras['buffer_crc'] = hex(zlib.crc32(blob))
    return doc, blob, counts


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('assets',type=Path)
    p.add_argument('--verify-against',type=Path, metavar='OLD_ASSETS')
    args = p.parse_args()
    changes = []
    for stem in STEMS:
        path = args.assets/(stem+'.gltf')
        source = path if args.verify_against is None else args.verify_against/path.name
        doc,blob,counts = transformed(source)
        binary = path.parent/doc['buffers'][0]['uri']
        if args.verify_against is None:
            changes.append((path,binary,doc,blob))
        else:
            assert json.loads(path.read_text())==doc, path
            assert binary.read_bytes()==blob, binary
        print(f"{stem}: {counts['BustPlus']} plus / {counts['BustMinus']} minus Z values")
    for path,binary,doc,blob in changes:
        # All assets are validated before writing any file.
        if binary.read_bytes()!=blob:
            binary.write_bytes(blob)
            path.write_text(json.dumps(doc,separators=(',',':'))+'\n')


if __name__=='__main__':
    main()
