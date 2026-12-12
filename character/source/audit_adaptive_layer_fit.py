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
                        stable.append(counts)
    for link,c in totals.items():
        print(f"{link}: {c[0]} -> {c[1]} contacting outer triangles across fixture samples")
    if output is not None:
        with output.open("w",newline="") as f:
            w=csv.writer(f)
            w.writerow(["base","pose","layer_pair","before_triangle_contacts","after_triangle_contacts","items"])
            w.writerows(rows)
    assert len(stable) == 24 and all(after < before*.75 for before,after in stable), stable

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--")+1:]
    audit(Path(args[0]),Path(args[1]) if len(args)>1 else None)
