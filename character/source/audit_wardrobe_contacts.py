"""Find garment geometry contacts for every visible Wardrobe Mix pair.

  godot --headless --path . -s res://character/tests/wardrobe_mix_smoke.gd -- --export /tmp/pairs.json
  blender -b -t 2 --python-exit-code 1 --python character/source/audit_wardrobe_contacts.py -- /tmp/pairs.json /tmp/wardrobe-audit

Geometry intersects for intentional overlaps too (belt over loops, boots and
cuffs, layered seams). The output is a triage queue, not a screenshot or an
automatic verdict. Shader-only clothes are covered by the Godot rule test.
"""
import csv
import json
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from transplant_head import DT, COUNT

# Raw morph envelopes, rather than mathematical combinations of all sliders:
# neutral idle, A-pose/narrower, and standing/wider. Female bust ±1 is exact.
PROFILES = {
    "female": {
        "neutral_idle":{"IdleArms":1.0, "IdleThicknessMinus":.5, "ChestDownL":.18, "ChestDownR":.18},
        "small_a":{"HeightMinus":.35,"BustMinus":1.0,"HipsMinus":.75,"ThighsMinus":.25,
                   "WaistMinus":.50,"ShoulderWidthMinus":.50},
        "wide_idle":{"HeightPlus":.33,"BustPlus":1.0,"HipsPlus":.5,"ThighsPlus":.5,"WaistPlus":1.0,
                     "ShoulderWidthPlus":.50,"IdleArms":1.0,"IdleThicknessMinus":.5,"ChestDownL":.35,"ChestDownR":.35},
    },
    "male": {
        "neutral_idle":{"IdleArms":1.0},
        "small_a":{"HeightMinus":.5,"HipsMinus":.75,"ThighsMinus":.25,"WaistMinus":.5,"ShoulderWidthMinus":.5},
        "wide_idle":{"HeightPlus":.5,"HipsPlus":.5,"ThighsPlus":.5,"WaistPlus":1.0,"ShoulderWidthPlus":.5,"IdleArms":1.0},
    },
}


@lru_cache(maxsize=600)
def geometry(base, pose, resource):
    path = ROOT / resource.removeprefix("res://")
    document = json.loads(path.read_text())
    buffers = [(path.parent / b["uri"]).read_bytes() for b in document["buffers"]]

    def accessor(index):
        a = document["accessors"][index]
        view = document["bufferViews"][a["bufferView"]]
        dim, dtype = COUNT[a["type"]], np.dtype(DT[a["componentType"]])
        return np.ndarray((a["count"], dim), dtype,
            buffer=buffers[view["buffer"]], offset=view.get("byteOffset",0)+a.get("byteOffset",0),
            strides=(view.get("byteStride", dim*dtype.itemsize), dtype.itemsize))

    positions, indices = [], []
    offset = 0
    for mesh in document["meshes"]:
        names = mesh.get("extras", {}).get("targetNames", [])
        for primitive in mesh["primitives"]:
            p = accessor(primitive["attributes"]["POSITION"]).astype(float)
            for name, d in zip(names, primitive.get("targets", [])):
                k = PROFILES[base][pose].get(name, 0.)
                if k and "POSITION" in d:
                    p += k*accessor(d["POSITION"])
            t = accessor(primitive["indices"]).reshape(-1,3).astype(np.int64)
            positions.append(p)
            indices.append(t+offset)
            offset += len(p)
    p, t = np.vstack(positions), np.vstack(indices)
    # Drop degenerate render seams, not skin-facing layers.
    keep = np.linalg.norm(np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]),axis=1) > 1e-9
    t = t[keep]
    used=p[t.ravel()]
    return (BVHTree.FromPolygons(p.tolist(), t.tolist(), all_triangles=True),
            used.min(axis=0), used.max(axis=0), len(t), p[t].mean(axis=1))


def overlapping(base, pose, path_a, path_b):
    tree_a, lo_a, hi_a, na, ca = geometry(base,pose,path_a)
    tree_b, lo_b, hi_b, nb, cb = geometry(base,pose,path_b)
    if (lo_a > hi_b).any() or (lo_b > hi_a).any():
        return 0,0,0.,""
    hit=tree_a.overlap(tree_b)
    if not hit:
        return 0,0,0.,""
    aa,bb=np.asarray(hit,dtype=int).T
    a,b=len(np.unique(aa)),len(np.unique(bb))
    y=float(np.median((ca[aa,1]+cb[bb,1])*.5))
    zone=("head" if y>1.434 else "chest or upper arms" if y>1.101
          else "waist or lower arms" if y>.90 else "hips or legs" if y>.30 else "ankles or feet")
    return a,b,round(min(a/max(na,1),b/max(nb,1)),4),zone


def main(file, out):
    cases=json.loads(file.read_text())
    out.mkdir(parents=True,exist_ok=True)
    counts=Counter()
    slot_hits=Counter()
    examples=[]
    fields=["base","pose","item_a","item_b","slot_a","slot_b","triangles_a","triangles_b","min_fraction","zone"]
    with (out/"mesh-contacts.csv").open("w",newline="") as fp:
        csvout=csv.writer(fp)
        csvout.writerow(fields)
        for base,data in cases.items():
            pieces=data["entries"]
            for a,b in data["visible_pairs"]:
                sa,sb=pieces[a],pieces[b]
                pa=sa["fits"].get(b,sa["path"])
                pb=sb["fits"].get(a,sb["path"])
                if not pa or not pb:
                    counts[base+" shader-only or mixed pairs"]+=1
                    continue
                counts[base+" mesh pairs"]+=1
                for pose in PROFILES[base]:
                    counts["mesh profile checks"]+=1
                    h1,h2,fraction,zone=overlapping(base,pose,pa,pb)
                    if h1==0:
                        continue
                    row=[base,pose,sa["title"],sb["title"],sa["slots"][0],sb["slots"][0],h1,h2,fraction,zone]
                    csvout.writerow(row)
                    # Strong contact threshold is for ordering the review, not
                    # deciding if the overlap is visible.
                    if min(h1,h2)>=12 and fraction>=.06:
                        key=" + ".join(sorted([sa["slots"][0],sb["slots"][0]]))
                        slot_hits[key]+=1
                        examples.append(row)
    output={"counts":dict(counts),"recurring_slot_contacts":slot_hits.most_common(),
            "high_contact_examples":sorted(examples,key=lambda r:(-r[8],-min(r[6:8])))[:50]}
    (out/"mesh-contact-summary.json").write_text(json.dumps(output,indent=2)+"\n")
    print(json.dumps(output["counts"],indent=2))
    print("Leading slot pairs:", slot_hits.most_common(12))


if __name__ == "__main__":
    a,b=sys.argv[sys.argv.index("--")+1:]
    main(Path(a),Path(b))
