"""Refit the female operator master to the male body without reauthoring the outfit.

Keeps production vertex indices, UV charts, part identity, seams and materials.
The female builder is replayed in memory only to recover original skin anchors.
No female asset or helmet is written.
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from transplant_head import emit, mesh, read
import cloaked_operator_female as master
from w115_charcoal import Body, normalize_n

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
FEMALE = ASSETS / 'cloaked_operator_female'
MALE = ASSETS / 'cloaked_operator_male'
PARTS = tuple(slot for slot in master.PARTS if slot != 'helmet')


def surface_pairs(female, male):
    # Shared body UV charts also repeat or mirror. Tie-break by actual body
    # location, using up to 28 candidates to resolve repeated UV corners.
    dist, ids = cKDTree(male.a['TEXCOORD_0']).query(female.a['TEXCOORD_0'], k=28)
    spatial = np.linalg.norm(male.p[ids] - female.p[:, None], axis=-1)
    score = spatial + 35 * dist
    matches = ids[np.arange(len(ids)), score.argmin(axis=1)]
    if np.max(np.linalg.norm(male.p[matches][female.y < 1.405] - female.p[female.y < 1.405], axis=1)) > .105:
        raise ValueError('male body and female anchor charts no longer register')
    return matches


class Anchored(master.Builder):
    def __init__(self, female, male, pairs, name):
        super().__init__(female, name)
        self.male = male
        self.pairs = pairs
        self.fit_p = []
        self.fit_d = {k: [] for k in male.s}
        # Weld equal neutral skin positions across UV splits in the source fit;
        # the base male body does use different atlas islands on the same point.
        _, weld = np.unique(np.round(female.p, 6), axis=0, return_inverse=True)
        self.weld = weld
        self.skin_shift = self._weld_average(male.p[pairs] - female.p)
        self.skin_morph = {k: self._weld_average(d['POSITION'][pairs]) for k, d in male.s.items()}
        self.skin_normal = normalize_n(self._weld_average(male.normal[pairs]))
        self.zone_drivers = {}

    def _weld_average(self, value):
        result = np.zeros((self.weld.max()+1, 3), dtype=np.float64)
        np.add.at(result, self.weld, value)
        return (result / np.bincount(self.weld)[:,None])[self.weld]

    def append(self, xyz, uvs, tri, f, w, offsets, drivers=None):
        super().append(xyz, uvs, tri, f, w, offsets, drivers)
        f = np.asarray(f); w = np.asarray(w)
        # Cloth follows its original body triangle; shell padding retains the
        # original thickness along the adjusted body surface normal.
        positions = np.asarray(xyz) + np.einsum('ij,ijv->iv',w,self.skin_shift[f])
        positions += np.einsum('ij,ijv->iv',w,(self.skin_normal-self.b.normal)[f]) * np.asarray(offsets)[:,None]
        self.fit_p.extend(positions)
        for k in self.fit_d:
            self.fit_d[k].extend(np.einsum('ij,ijv->iv',w,self.skin_morph[k][f]))

    def patch(self, xyz, tri, tex, zone='torso', normal_hint=None):
        super().patch(xyz, tri, tex, zone, normal_hint)
        p = np.asarray(xyz)
        ids,tree = self.zone_trees[zone]
        dist,i = tree.query(p,k=min(5,len(ids)))
        ids=ids[i]
        w=1/np.maximum(dist,.007)**3
        w/=w.sum(axis=1,keepdims=True)
        shift = np.einsum('ij,ijv->iv', w, self.skin_shift[ids])
        if zone in ('cloak', 'torso'):
            # Preserve hard shape proportions across broad adjacent anchor
            # neighborhoods. Don't import a breast-surface asymmetry into a
            # rigid buckle, rectangular pouch, cowl lip or cape plane.
            shoulder = np.clip((p[:,1] - 1.25)/.12,0,1)
            if zone == 'cloak' or self.name == 'cloak':
                # Follow shoulder width locally, taper cheek/neck shifts out.
                xshift = np.sign(p[:,0]) * np.interp(np.abs(p[:,0]),[0,.044,.105,.18,.3],[0,.002,.032,.039,.041])
                shift[:,0] = .27 * shift[:,0] + .73 * xshift
                front = np.clip((p[:,2]+.018)/.11,0,1)
                # Retain the source drape depth: only reduce the raised bust area.
                reduction = np.interp(p[:,1],[.90,1.14,1.24,1.33,1.41],[0,.035,.049,.026,0])
                shift[:,2] = .28*shift[:,2]-.72*reduction*front
            else:
                shift[:,0] = .77 * shift[:,0] + .23 * np.sign(p[:,0]) * np.minimum(np.abs(p[:,0])*.18,.027)
        self.fit_p.extend(p+shift)
        for k in self.fit_d:
            val = np.einsum('ij,ijv->iv',w,self.skin_morph[k][ids])
            if zone in ('torso','cloak','hip','legs','feet') and k in ('IdleArms','IdleWide') and self.name not in ('hands','top'):
                # These pieces are carried by fixed torso/limb landmarks.
                val *= 0
            self.fit_d[k].extend(val)


def fitted_normals(p, tri, fallback):
    faces = p[tri]
    cross=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
    n=np.zeros_like(p)
    for k in tri.T: np.add.at(n,k,cross)
    return np.where(np.linalg.norm(n,axis=1,keepdims=True) > 1e-10,normalize_n(n),fallback)


def verify(f, m, name):
    assert len(f[1]['POSITION']) == len(m[1]['POSITION']),name
    assert np.array_equal(f[1]['TEXCOORD_0'],m[1]['TEXCOORD_0']),name
    assert np.array_equal(f[2],m[2]),name


def output(female_ground, male_ground, pair, slot):
    source = mesh(read(FEMALE,slot))
    obj = Anchored(female_ground,male_ground,pair,slot)
    master.PARTS[slot](obj)
    _, a, tri, morph = obj.finish()
    # Replay precise unique ordering used to write the production master.
    cols=np.column_stack([*a.values(),*(d['POSITION'] for d in morph.values())])
    _,at,inv=np.unique(np.round(cols,6),axis=0,return_index=True,return_inverse=True)
    replay=(slot,{k:v[at].astype(np.float32) for k,v in a.items()},inv[tri],morph)
    verify(source,replay,slot)
    if not np.allclose(source[1]['POSITION'],replay[1]['POSITION'],atol=1e-6):
        raise ValueError(f'{slot} master has changed since its source generator')
    p=np.asarray(obj.fit_p)[at]
    assert len(p)==len(source[1]['POSITION'])
    # Source normals at actual retained topology; output struct still follows
    # source vertices/UVs even where rounded, rather than welding the target.
    attrs={**source[1],'POSITION':p.astype(np.float32)}
    attrs['NORMAL']=fitted_normals(p,source[2],source[1]['NORMAL']).astype(np.float32)
    targets={k:{'POSITION':np.asarray(v)[at].astype(np.float32)} for k,v in obj.fit_d.items()
             if float(np.max(np.abs(np.asarray(v)[at])))>1e-7}
    emit(MALE,slot,[(slot,attrs,source[2],targets)],True)
    # Material references the same female source texture asset, not a recolor.
    fdoc=json.loads((FEMALE/(slot+'.gltf')).read_text())
    a_path=MALE/(slot+'.gltf')
    a_doc=json.loads(a_path.read_text())
    for k in ('materials','textures','samplers','images'):
        a_doc[k]=fdoc[k]
    a_doc['images'][0]['uri']='../cloaked_operator_female/operator_atlas.png'
    a_doc['asset']['generator']='CharStudio body refit from female operator master'
    a_path.write_text(json.dumps(a_doc,separators=(',',':'))+'\n')
    verify(source,mesh(read(MALE,slot)),slot)
    print(f'{slot:12s} {len(p):4d} vertices, {len(source[2]):4d} triangles, {len(targets):2d} male fit targets; UV/index exact')


def main():
    female=Body(mesh(read(ASSETS,'female_body')))
    male=Body(mesh(read(ASSETS,'male_body')))
    pairs=surface_pairs(female,male)
    for name in PARTS:
        output(female,male,pairs,name)


if __name__ == '__main__':
    main()
