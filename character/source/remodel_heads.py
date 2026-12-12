"""Build the two PSX heads from the equipment-slots meshes (0004505).

    python character/source/remodel_heads.py ORIGINAL_ASSETS OUTPUT_ASSETS

The two folders must differ. The output is just the glTF/bin pairs. Measurements
below are (half width, drop from the crown, forward depth) in millimetres.
Each pair of coordinates after a point is an offset from the face chart's
midline and a row in the painted 80 x 96 tile. Mirroring the *coordinates*
keeps the two halves of the artwork, including asymmetric details, intact.
"""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import zlib

import numpy as np

import transplant_head as gl


def sculpt(male):
    """Right half of the head. Strips run from front to back, crown to jaw."""
    points, chart, faces = {}, {}, []

    def row(name, coords):
        for i, (x, drop, z, *uv) in enumerate(coords):
            key = name + str(i)
            points[key] = (x, drop, z)
            if uv:
                chart[key] = uv

    # The skull has a short apex, broad parietal planes and a single brow break.
    row("top", [(0, 0, -1)])
    row("cap", [
        (0, 16, 51), (30, 20, 44), (47, 28, 27), (52.5 if male else 51, 21.5 if male else 22.5, -9),
        (35, 25, -36), (0, 22, -51)])
    row("skull", [
        (0, 52, 96, 0, 2), (34, 60, 87, 13, 2), (57, 56, 70, 24, 2),
        (75, 61, 47, 32, 2), (82, 55, 5), (73, 57, -39),
        (44, 48, -68), (0, 46, -82)])
    row("fore", [
        (0, 84, 110, 0, 16), (38, 83, 103, 15, 16), (65, 83, 89, 26, 16),
        (80, 83, 60, 34, 16), (86, 84, 12), (82, 82, -42),
        (51, 78, -77), (0, 80, -96)])
    if male:
        row("brow", [
            (0, 113, 117, 0, 27), (15, 114, 115, 5.5, 29.6),
            (41, 113, 109, 15.6, 31.5), (68, 112, 94, 24.6, 33.5),
            (81, 112, 71, 31, 33), (86, 113, 14), (85, 112, -37),
            (62, 108, -77), (27, 105, -95), (0, 103, -103)])
        row("ridge", [
            (0, 131, 113, 0, 36), (16, 130, 110.5, 6.4, 36),
            (41, 124, 105.5, 16.2, 36), (68, 117, 92, 25.1, 36),
            (80, 117, 69, 32, 36)])
        # Break the brow into the eye sockets and start a straight nose plane.
        row("eye", [
            (0, 137, 111, 0, 43), (6, 137, 110.8, 2.1, 43),
            (17, 137, 107, 7, 43), (42, 131, 103, 16.5, 43),
            (68, 129, 87, 25.4, 43), (80, 129, 63, 33, 43)])
        row("lid", [
            (0, 148, 117, 0, 50), (5.7, 148, 116, 2, 50),
            (16, 148, 107, 6, 50), (42, 149, 104, 16.6, 50),
            (67, 147, 89, 25.4, 50), (78, 146, 63, 33, 50)])
        row("cheek", [
            (0, 158, 122, 0, 56), (5.6, 158, 121, 2, 56),
            (15, 156, 108, 6.5, 53.5), (40, 157, 105, 16.4, 54.5),
            (64, 155, 90, 26, 55), (77, 153, 63, 33, 55)])
        row("nose", [
            (0, 186, 137, 0, 65.25), (5, 186, 136, 1.65, 65.25),
            (14.5, 189, 112, 5.8, 67), (39, 187, 103, 13.5, 65),
            (61, 181, 84, 22, 62), (73, 182, 56, 31, 61),
            (77, 189, 12), (73, 187, -23), (55, 177, -53),
            (26, 173, -69), (0, 172, -78)])
        row("lip", [
            (0, 197, 117, 0, 68.3), (11, 192, 115, 4.5, 68),
            (37, 204, 103, 10.7, 69), (58, 208, 80, 20, 70)])
        row("mouth", [
            (0, 220, 114.5, 0, 75.75), (17, 220, 112, 3.2, 75.75),
            (35, 220, 103.5, 8, 75.7), (54, 224, 78, 17, 76)])
        row("chin", [
            (0, 233, 111, 0, 81.7), (15, 233, 109.5, 4.4, 81.7),
            (32, 235, 102, 9, 80.8)])
        row("jaw", [
            (0, 260, 108, 0, 88), (26, 258, 99, 7.8, 87),
            (48, 244, 66, 15.6, 82.8), (68, 229, 16, 27.5, 76),
            (63, 218, -18), (40, 209, -42), (0, 203, -60)])
    else:
        row("brow", [
            (0, 111, 118, 0, 29), (15, 113, 115, 5.8, 30),
            (41, 112, 108, 16, 31), (68, 113, 94, 26.6, 31),
            (81, 115, 69, 33, 32), (90, 115, 16), (85, 111, -38),
            (63, 104, -76), (28, 101, -95), (0, 94, -102)])
        row("eye", [
            (0, 144, 108, 0, 43), (4.5, 144, 107.5, 1.9, 43),
            (16, 145, 104, 6, 44.7), (42, 144, 101, 15.9, 43.8),
            (68, 144, 88, 25.8, 42.2), (79, 144, 64, 33.5, 43)])
        row("cheek", [
            (0, 168, 117, 0, 56), (4.4, 168, 116, 1.8, 56),
            (15, 168, 106, 6, 55), (42, 168, 103, 16.6, 54.5),
            (64, 167, 90, 25.5, 54.5), (76, 165, 62, 33, 54.5)])
        row("nose", [
            (0, 193, 134, 0, 65.5), (3.3, 193, 131.5, 1.5, 65.5),
            (10, 195, 114, 5, 67), (36, 194, 103, 14.5, 65),
            (58, 189, 84, 23, 62), (72, 187, 55, 31, 61),
            (78, 192, 12), (73, 189, -24), (54, 179, -55),
            # Taper the back of the skull in line with the occiput and nape.
            (26, 176, -72), (0, 174, -79)])
        row("lip", [
            (0, 203, 122, 0, 69.8), (9, 199, 117, 4.3, 69.8),
            (33, 208, 104, 13, 70), (54, 211, 80, 21, 71)])
        row("mouth", [
            (0, 223, 115, 0, 75.8), (12, 223, 113, 4.9, 75.5),
            (29, 225, 103.5, 11.5, 75.6), (49, 228, 75, 18, 77)])
        row("chin", [
            (0, 235, 111, 0, 82.3), (11, 236, 109, 4.4, 82),
            (26, 239, 100, 10, 81)])
        row("jaw", [
            (0, 259, 103, 0, 88), (17, 255.5, 98, 7, 87),
            (44, 240, 64, 16, 83), (66, 220, 13, 28, 76),
            (60, 209, -20), (40, 206, -43), (0, 202, -57)])
    # One shared rim, a recessed inner plane and a lobule. The rear edge
    # shares skull vertices so there are no intersecting ear shells.
    row("rim", [
        (92, 134, 9), (97, 122, -3), (99, 116, -16), (98, 120, -27),
        (98, 145, -34), (94, 166, -24), (88, 180, -10), (82, 180, 6)])
    row("fold", [
        (94, 139, 0), (99.5, 124, -14), (99, 129, -23),
        (96, 146, -25), (91, 164, -15), (89, 164, 1)])
    row("inner", [(90, 143, -12), (88, 157, -10)])

    def band(a, b, steps):
        # Advance either the upper (a) or lower (b) strip by one triangle.
        # Group pairs to show which diagonal splits each quad.
        i = j = 0
        for side in steps.replace(' ', ''):
            v = (a + str(i), b + str(j))
            if side == 'a':
                i += 1
                faces.append((*v, a + str(i)))
            else:
                j += 1
                faces.append((*v, b + str(j)))

    band('top', 'cap', 'bbbbb')
    band('cap', 'skull', 'ba b ba ab ba b ba')
    band('skull', 'fore', 'ab ba ab ba ba ab ba')
    band('fore', 'brow', 'b ba ba ab ba ab ab b ba')
    if male:
        band('brow', 'ridge', 'ba ab ba ab')
    band('ridge' if male else 'brow', 'eye', 'b ba ab ba ab')
    if male:
        band('eye', 'lid', 'ba ab ba ab ab')
    band('lid' if male else 'eye', 'cheek', 'ba ab ba ab ab')
    band('cheek', 'nose', 'ab ba ba ab ba')
    band('nose', 'lip', 'ab a ab ba')
    band('lip', 'mouth', 'ba ab ba')
    band('mouth', 'chin', 'ba ab a')
    band('chin', 'jaw', 'a ba')

    # Complete the cheeks, temples and occiput around the ear opening.
    if male:
        faces.extend([('brow4', 'ridge4', 'brow5'), ('ridge4', 'eye5', 'brow5')])
        faces.extend([('eye5', 'lid5', 'brow5'), ('lid5', 'cheek5', 'brow5')])
    else:
        faces.extend([('brow4', 'eye5', 'brow5'), ('eye5', 'cheek5', 'brow5')])
    faces.extend([
        ('cheek5', 'nose6', 'brow5'), ('cheek5', 'nose5', 'nose6'),
        ('nose4', 'lip3', 'nose5'), ('lip3', 'mouth3', 'nose5'),
        ('nose5', 'mouth3', 'jaw3'), ('nose5', 'jaw3', 'nose6'),
        ('mouth3', 'jaw2', 'jaw3'), ('mouth3', 'chin2', 'jaw2'),
        ('chin2', 'jaw1', 'jaw2')])
    row('occ', [(82, 148, -37), (59, 147, -72), (26, 145, -91), (0, 145, -94)])
    for i in range(3):
        a, b = 'brow'+str(6+i), 'brow'+str(7+i)
        c, d = 'occ'+str(i), 'occ'+str(i+1)
        e, f = 'nose'+str(7+i), 'nose'+str(8+i)
        faces.extend([(a, c, b), (c, d, b), (c, e, f), (c, f, d)])
    for i in range(4):
        a, b = 'nose'+str(6+i), 'nose'+str(7+i)
        c, d = 'jaw'+str(3+i), 'jaw'+str(4+i)
        if i == 2:
            faces.extend([(a, c, d), (a, d, b)])
        elif i == 3:
            faces.append((a, c, b))
        else:
            faces.extend([(a, c, b), (c, d, b)])
    # The outside winds back-to-front around the exposed rim.

    def recess(outer, inner, anchors):
        for i, a in enumerate(outer):
            b = outer[(i+1) % len(outer)]
            start, stop = anchors[i:i+2]
            faces.append((b, a, inner[start]))
            for k in range(start, stop):
                faces.append((b, inner[k], inner[(k+1) % len(inner)]))

    rim = ['rim'+str(i) for i in range(8)]
    fold = ['fold'+str(i) for i in range(6)]
    recess(['brow5', 'brow6', 'occ0', 'nose7', 'nose6'], rim, [0, 2, 4, 5, 7, 8])
    recess(rim, fold, [0, 0, 1, 2, 3, 4, 4, 5, 6])
    faces.extend([
        ('fold1', 'fold0', 'inner0'), ('fold2', 'fold1', 'inner0'),
        ('fold3', 'fold2', 'inner0'), ('fold4', 'fold3', 'inner1'),
        ('fold3', 'inner0', 'inner1'), ('fold5', 'fold4', 'inner1'),
        ('fold0', 'fold5', 'inner1'), ('fold0', 'inner1', 'inner0')])
    band('jaw', 'neck', 'a ba a ba ba ba')
    return points, chart, faces


def neck_border(p, tris, male):
    """Identify the original eight-vertex weld above the collar by landmarks."""
    # These are in the source mesh's neutral pose, independent of face selection.
    anchors = [(0, 1442, 46), (41, 1448, 30), (44, 1459, -5), (27, 1466, -34), (0, 1471, -42)] if male else [
        (0, 1425, 46), (30, 1430, 29), (37, 1438, -3), (24, 1446, -30), (0, 1450, -39)]
    v, ids = np.unique(p.round(6), axis=0, return_inverse=True)
    ids = ids.ravel()
    tri = ids[tris]
    edges = Counter(tuple(sorted(edge)) for face in tri for edge in zip(face, np.roll(face, 1)))
    collar = {i for edge, count in edges.items() if count == 1 for i in edge}
    weld = {}
    for side in (-1, 1):
        for j, xyz in enumerate(anchors):
            dist = np.linalg.norm(1000*v - np.array(xyz)*[side, 1, 1], axis=1)
            assert dist.min() < 1.0, "Expected the original equipment-slots head"
            weld[side, 'neck'+str(j)] = int(dist.argmin())
    keep = np.isin(tri, list(collar | set(weld.values()))).all(axis=1)
    assert keep.sum() == len(collar)+8
    refs = {k: np.flatnonzero(ids == i)[0] for k, i in weld.items()}
    return tris[keep], refs


def face_option(pos, male, crown):
    """Keep the two saved face IDs. Female LowerChin is the default pose."""
    x, y, z = pos.T
    down = (crown-y)*1000

    def ramp(v, a, b):
        t = np.clip((v-a)/(b-a), 0, 1)
        return t*t*(3-2*t)
    if male:
        lateral = ramp(abs(x), .0, .025)
        angle = ramp(down, 177, 227)*ramp(z, -.024, .036)
        return .001*np.column_stack((
            np.sign(x)*lateral*angle*5.5, -angle*lateral*2.7,
            angle*(2.6-3.4*ramp(z, .080, .114))))
    tip = ramp(down, 190, 256)*ramp(z, .020, .086)
    return .001*np.column_stack((x*0, -tip*5.6, -.45*tip))


def normals(points, tri, faces):
    """Blend angle-weighted vertex normals with the original broad facets."""
    q = points[tri]
    facet = gl.norm(np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]))
    support = np.zeros_like(points)
    for i in range(3):
        sides = [gl.norm(q[:, j]-q[:, i]) for j in range(3) if i != j]
        angle = np.arccos(np.clip(np.sum(sides[0]*sides[1], axis=1), -1, 1))
        np.add.at(support, tri[:, i], facet * angle[:, None])
    smooth = gl.norm(support)[tri]

    def weight(keys):
        if any(k.startswith(('fold', 'inner', 'rim')) for k in keys):
            return .54
        if any(k.startswith('neck') for k in keys):
            return .93
        if any(k.startswith(('nose0', 'nose1', 'cheek0', 'cheek1')) for k in keys):
            return .38
        if any(k.startswith('jaw') for k in keys):
            return .55
        if any(k.startswith(('lip', 'mouth', 'chin', 'eye')) for k in keys):
            return .22
        return .30
    strength = np.array([weight(keys) for keys in faces])[:, None, None]
    return gl.norm((1-strength)*smooth + strength*facet[:, None]).reshape(-1, 3)


def build(source, male):
    _, attrs, faces, morphs = gl.mesh(source)
    p, u = attrs['POSITION'], attrs['TEXCOORD_0'][:, 0]
    head = (u > 1.5) & (u < 3.5)
    assert not np.any(head[faces].any(axis=1) != head[faces].all(axis=1))
    seam, weld = neck_border(p.astype(float), faces[head[faces[:, 0]]], male)
    keep = np.vstack((faces[~head[faces[:, 0]]], seam))
    fixed, remap = np.unique(keep, return_inverse=True)
    crown = float(p[:, 1].max())

    coords, chart, patches = sculpt(male)
    vertex_ids, control = {}, {}
    corners, uv, tri = [], [], []
    for side in (1, -1):
        for patch in patches:
            keys = patch if side == 1 else patch[::-1]
            corners.append(keys)
            ids = []
            for k in keys:
                if (side, k) in weld:
                    point = tuple(p[weld[side, k]])
                else:
                    x, drop, z = coords[k]
                    point = (side*x*.001, crown-drop*.001, z*.001)
                index = vertex_ids.setdefault(point, len(vertex_ids))
                if (side, k) in weld:
                    control[index] = weld[side, k]
                ids.append(index)
                if all(j in chart for j in keys):
                    du, v = chart[k]
                    uv.append((40+side*du, v))
                else:
                    # Sample the scalp strip, away from facial paint and masks.
                    uv.append((180+point[2]*150, 2))
            tri.append(ids)
    tri = np.array(tri)
    # Every interior edge must have exactly one oppositely wound partner.
    # Only the eight edges above the preserved collar strip can be open.
    edges = Counter((u, v) for face in tri for u, v in zip(face, np.roll(face, -1)))
    boundary = [(u, v) for u, v in edges if (v, u) not in edges]
    assert max(edges.values()) == 1 and len(boundary) == 8
    assert {v for edge in boundary for v in edge} == set(control)
    target = np.array(list(vertex_ids))
    delta = face_option(target, male, crown)
    rest = target.copy() if male else target-delta
    for i, j in control.items():
        rest[i] = p[j]
        delta[i] = morphs['LowerChin']['POSITION'][j]

    count = tri.size
    base = normals(rest, tri, corners)
    alt = normals(rest+delta, tri, corners)
    data = dict(POSITION=rest[tri.ravel()], NORMAL=base,
                TEXCOORD_0=np.asarray(uv)/256 + [2, 0],
                TEXCOORD_1=np.tile([1., 0.], (count, 1)),
                COLOR_0=np.tile([0., .18, 1., 1.], (count, 1)))
    for i, j in control.items():
        data['TEXCOORD_1'][tri.ravel()==i] = attrs['TEXCOORD_1'][j]

    def join(array, extra):
        return np.concatenate([array[fixed], extra.astype(array.dtype)])
    output = {key: join(values, data[key]) for key, values in attrs.items()}
    triangles = np.vstack([remap.reshape(-1, 3), len(fixed)+np.arange(count).reshape(-1, 3)])
    targets = {}
    for name, channels in morphs.items():
        targets[name] = {}
        for key, values in channels.items():
            extra = np.zeros((count, 3))
            if name == 'LowerChin':
                extra = delta[tri.ravel()] if key == 'POSITION' else alt-base
            if name in ('HeightPlus', 'HeightMinus') and key == 'POSITION':
                extra[:, 1] = .22 if name == 'HeightPlus' else -.18
            for i, j in control.items():
                if key == 'POSITION':
                    extra[tri.ravel()==i] = values[j]
            targets[name][key] = join(values, extra)
    return output, triangles, targets


def write(src, dst, sex):
    """Repack the skin accessors without re-exporting hair, materials or nodes."""
    stem = sex + '_body'
    doc, raw = gl.read(src, stem)
    attrs, faces, targets = build((doc, raw), sex == 'male')
    mesh = doc['meshes'][0]
    prim, = mesh['primitives']
    replace = {idx: attrs[name] for name, idx in prim['attributes'].items()}
    replace[prim['indices']] = faces.ravel()
    for key, values in zip(mesh['extras']['targetNames'], prim['targets']):
        replace.update({i: targets[key][channel] for channel, i in values.items()})
    out = bytearray()
    for i, view in enumerate(doc['bufferViews']):
        a = doc['accessors'][i]
        assert a['bufferView'] == i and not a.get('byteOffset')
        offset = view.get('byteOffset', 0)
        data = raw[offset:offset+view['byteLength']]
        if i in replace:
            val = np.asarray(replace[i], dtype=gl.DT[a['componentType']])
            a['count'] = len(val)
            if 'min' in a:
                a.update(min=val.min(0).tolist(), max=val.max(0).tolist())
            data = val.tobytes()
        out.extend(bytes(-len(out)%4))
        view.update(byteOffset=len(out), byteLength=len(data))
        out.extend(data)
    doc['buffers'][0]['byteLength'] = len(out)
    doc['asset']['extras']['buffer_crc'] = hex(zlib.crc32(out))
    (dst/doc['buffers'][0]['uri']).write_bytes(out)
    (dst/(stem+'.gltf')).write_text(json.dumps(doc, separators=(',', ':'))+'\n')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.out.resolve():
        parser.error('use separate input and output folders')
    args.out.mkdir(parents=True, exist_ok=True)
    for sex in ('male', 'female'):
        write(args.source, args.out, sex)
