"""Measure geometric contact on the actual Godot-fitted meshes.

Export fixture: godot --headless -s res://character/tests/adaptive_armor_fit_smoke.gd -- --export /tmp/adaptive-fit.json
Measure: blender -b -t 2 --python-exit-code 1 --python character/source/audit_adaptive_layer_fit.py -- /tmp/adaptive-fit.json

Triangle contact is not equivalent to visible clipping. It is useful to detect
major regressions; remaining contacts near bevels, edges and hems need visual review.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

LINKS = {"chest_armor":["top"],"arms":["top"],"legs":["bottom"],
         "coat":["chest_armor","arms","legs","top","bottom"]}

def tree(piece, key):
    v = np.asarray(piece[key]).reshape(-1, 3)
    f = np.asarray(piece["indices"]).reshape(-1, 3)
    return BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True)

def depth_map(piece, key, angle, center, zoom, size=112):
    p = np.asarray(piece[key]).reshape(-1,3)
    f = np.asarray(piece["indices"]).reshape(-1,3)
    st,ct=np.sin(angle),np.cos(angle)
    eye=np.array([st,0.,ct])
    x = (p-center)@np.array([ct,0.,-st])
    xy = np.c_[size*.5+x*zoom,size*.5-(p[:,1]-center[1])*zoom]
    z = p@eye
    depth = np.full((size,size),-np.inf)
    for face in f:
        a,b,c=xy[face]
        lo=np.maximum(np.floor(np.min([a,b,c],axis=0)).astype(int),0)
        hi=np.minimum(np.ceil(np.max([a,b,c],axis=0)).astype(int),size-1)
        if np.any(lo>=hi):continue
        px,py=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5-a[0],np.arange(lo[1],hi[1]+1)+.5-a[1])
        u,v=b-a,c-a
        det=u[0]*v[1]-u[1]*v[0]
        if abs(det)<1e-8:continue
        x=(px*v[1]-py*v[0])/det
        y=(u[0]*py-u[1]*px)/det
        q=1-x-y
        zz=q*z[face[0]]+x*z[face[1]]+y*z[face[2]]
        tile=depth[lo[1]:hi[1]+1,lo[0]:hi[0]+1]
        mask=(q>=0)&(x>=0)&(y>=0)&(zz>tile)
        tile[mask]=zz[mask]
    return depth

def projected_poke(armor,cloth):
    p=np.asarray(armor["before"]).reshape(-1,3)
    assert np.array_equal(armor["before"],armor["after"]), "An immutable armor silhouette moved"
    center=(p.min(axis=0)+p.max(axis=0))*.5
    zoom=94./np.ptp(p,axis=0).max()
    result=[0,0]
    for angle in np.radians([0,42,90,180]):
        ar=depth_map(armor,"before",angle,center,zoom)
        hit=np.isfinite(ar)
        for j,key in enumerate(["before","after"]):
            sh=depth_map(cloth,key,angle,center,zoom)
            # A close fabric surface in front of the projected plate is the
            # risk being measured. Exclude unrelated far-side occlusion.
            gap=sh[hit]-ar[hit]
            result[j]+=int(np.count_nonzero((gap>.001)&(gap<.11)))
    return result

def audit(json_file, output=None):
    data = json.loads(json_file.read_text())
    rows = []
    totals = defaultdict(lambda: [0,0])
    stable = []
    for base in data:
        for case in base["cases"]:
            m = case["meshes"]
            for outer, sources in LINKS.items():
                if outer not in m:
                    continue
                for source in sources:
                    if source not in m:
                        continue
                    counts = []
                    for state in ("before", "after"):
                        contact = tree(m[outer],state).overlap(tree(m[source],state))
                        counts.append(len({a for a,_ in contact}))
                    link = outer + " over " + source
                    rows.append([base["base"], case["pose"], link,*counts, " | ".join(case["ids"])])
                    for i in (0,1):
                        totals[link][i] += counts[i]
                    if len(case["ids"])==2 and outer in ("chest_armor","legs"):
                        stable.append(projected_poke(m[outer],m[source]))
    for link,c in totals.items():
        print(f"{link}: {c[0]} -> {c[1]} contacting outer triangles across fixture samples")
    if output is not None:
        with output.open("w",newline="") as f:
            w=csv.writer(f)
            w.writerow(["base","pose","layer_pair","before_triangle_contacts","after_triangle_contacts","items"])
            w.writerows(rows)
    assert len(stable)==24, stable
    summed=np.sum(stable,axis=0).tolist()
    print(f"Close fabric overlay in four depth views: {summed[0]} -> {summed[1]} pixels across the eight verified pairs and three poses")
    assert summed[1] < summed[0]*.80, stable

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--")+1:]
    audit(Path(args[0]),Path(args[1]) if len(args)>1 else None)
