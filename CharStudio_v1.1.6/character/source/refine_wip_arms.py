"""Patch the female idle arm pose in a copy of the clean 1.2 WIP assets.

Reads only this project's source and assets. Preserves the transplanted head,
base mesh, topology, UVs, and all unrelated morph channels. Run once on a
clean 1.2 WIP copy: python character/source/refine_wip_arms.py
"""
from pathlib import Path
import json
import math
import tempfile
import zlib

import numpy as np

import garments
from transplant_head import read, mesh

m = garments.m
ASSETS = Path(__file__).resolve().parent.parent / 'assets'
KEYS = ('IdleArms', 'IdleWide')
CLOTHES = ('jacket', 'suit', 'coat', 'field', 'officer', 'dress', 'lab')
original_delta = m.target_delta


def refined(p, name, hair):
    dx, dy, dz = original_delta(p, name, hair)
    if hair or name not in KEYS:
        return dx, dy, dz
    x, h, z = p
    row = 648 - h
    if p not in m.arm_vertices or not 154 < row < 207:
        return dx, dy, dz
    # Move the first idle station down the upper arm so it doesn't read
    # as an elbow; let the next station turn into the forearm just above
    # the existing joint. Preserve shoulder root, wrists and fingers.
    if 70 < abs(x) < 90:
        lateral, vertical = -.004, -.031
    elif 90 < abs(x) < 130:
        lateral, vertical = .007, .012
    else:
        return dx, dy, dz
    if name == 'IdleWide':
        theta = math.radians(7.5)
        lateral, vertical = (lateral*math.cos(theta)-vertical*math.sin(theta),
                             lateral*math.sin(theta)+vertical*math.cos(theta))
    return dx + math.copysign(1, x)*lateral, dy + vertical, dz


def get_matches(old, generated, mask):
    # The WIP body is a head transplant; unchanged torso/arm corners match
    # the native generator exactly. Match position + normal (including the
    # intended flat facet splits), not UVs which were re-authored upstream.
    pos = generated['POSITION']
    normal = generated['NORMAL']
    tables = {}
    for j, p in enumerate(pos):
        tables.setdefault(tuple(p), []).append(j)
    idx = np.flatnonzero(mask)
    mapped = []
    for i in idx:
        pt = old['POSITION'][i]
        candidates = tables.get(tuple(pt))
        if candidates is None:
            candidates = np.flatnonzero(np.max(abs(pos-pt), axis=1) < 1.0e-6)
        assert len(candidates), ('No native source match for local corner', pt)
        distances = np.linalg.norm(normal[candidates]-old['NORMAL'][i], axis=1)
        at = int(np.argmin(distances))
        assert distances[at] < .0005, (pt, distances[at])
        mapped.append(candidates[at])
    return idx, np.array(mapped)


def patch(stem, before_dir, after_dir):
    live = read(ASSETS, stem)
    doc, raw = live
    name, rest, tri, targets = mesh(live)
    _, base, original_tri, previous = mesh(read(before_dir, stem))
    _, updated, new_tri, changed = mesh(read(after_dir, stem))
    assert np.array_equal(original_tri, new_tri)
    assert all(np.array_equal(base[k], updated[k]) for k in base)
    data = bytearray(raw)
    prim, = doc['meshes'][0]['primitives']
    patch_count = 0
    for key in KEYS:
        if key not in previous:
            assert key not in changed
            continue
        ix = list(targets).index(key)
        for attr in ('POSITION', 'NORMAL'):
            orig, new = previous[key][attr], changed[key][attr]
            diff = new-orig
            change = np.max(abs(diff),axis=1) > 1e-7
            if stem == 'female_body':
                # Include adjacent face corners whose normals change.
                hotspots = {tuple(p) for p in base['POSITION'][change]}
                band = np.array([tuple(p) in hotspots for p in rest['POSITION']])
                indices, mapping = get_matches(rest, base, band)
                assert len(indices)
            else:
                assert len(original_tri) == len(tri) and np.array_equal(tri, original_tri)
                assert all(np.array_equal(base[k], rest[k]) for k in base)
                indices = mapping = np.flatnonzero(change)
            assert np.allclose(targets[key][attr][indices], orig[mapping], atol=.0005)
            valid = change[mapping]
            patch_count += np.count_nonzero(valid)
            accessor = doc['accessors'][prim['targets'][ix][attr]]
            view = doc['bufferViews'][accessor['bufferView']]
            assert view.get('byteStride', 12) == 12
            a = np.ndarray((accessor['count'],3), '<f4', buffer=data,
                           offset=view.get('byteOffset',0)+accessor.get('byteOffset',0))
            a[indices[valid]] += diff[mapping[valid]]
            if 'min' in accessor:
                accessor['min'], accessor['max'] = a.min(0).tolist(), a.max(0).tolist()
    assert patch_count, stem
    doc['asset'].setdefault('extras', {})['buffer_crc'] = hex(zlib.crc32(data))
    (ASSETS / doc['buffers'][0]['uri']).write_bytes(data)
    (ASSETS / (stem+'.gltf')).write_text(json.dumps(doc,separators=(',',':'))+'\n')
    print(f'{stem}: patched {patch_count} local position/normal rows')


def main():
    with tempfile.TemporaryDirectory() as tmp:
        dirs = [Path(tmp)/p for p in ('native', 'contour')]
        for path, delta in zip(dirs, (original_delta, refined)):
            path.mkdir()
            m.ASSETS = path
            m.target_delta = delta
            m.write_asset(displacement=delta, models=[(m.body, 'FemaleBody', False)])
            garments.shell_positions.cache_clear()
            for stem in CLOTHES:
                garments.build(stem)
        for stem in ('female_body', *CLOTHES):
            patch(stem, *dirs)


if __name__ == '__main__':
    main()
