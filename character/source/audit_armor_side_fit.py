"""Audit live armor silhouettes, not just triangle intersections.

Export input with armor_side_fit.gd. Requires NumPy and SciPy. Optional
contact sheets require Pillow. Distances are in meters after pose/morphs.
"""
import argparse
import csv
import json
import math
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_fill_holes, distance_transform_edt

GEAR = {
    "chest_armor": ("top", "underwear_top"),
    "shoulders": ("top", "underwear_top"),
    "arms": ("top", "underwear_top"),
    "legs": ("bottom", "underwear_bottom"),
}
ANGLES = (0, 42, 90, -90, 180)
PALETTE = {
    "skin": (179, 138, 112), "underwear_top": (55, 54, 62),
    "underwear_bottom": (55, 54, 62), "top": (95, 106, 117),
    "bottom": (81, 91, 105), "coat": (150, 159, 169),
    "chest_armor": (113, 124, 144), "shoulders": (145, 69, 76),
    "arms": (125, 100, 108), "legs": (110, 126, 145),
    "face": (138, 145, 149),
}


def raster(parts, angle, center, scale, n, shade=False):
    """Depth and optional diagnostic shading of actual posed triangles."""
    a = math.radians(angle)
    eye = np.array([math.sin(a), 0, math.cos(a)])
    right = np.array([math.cos(a), 0, -math.sin(a)])
    image = np.full((n, n), -np.inf)
    values = np.zeros((n, n)) if shade else None
    for part in parts:
        if not part["f"]:
            continue
        p = np.array(part["p"]).reshape(-1, 3)
        faces = np.array(part["f"], dtype=np.intp).reshape(-1, 3)
        xyz = np.c_[n*.5 + (p-center)@right*scale,
                    n*.5 - (p[:, 1]-center[1])*scale, p@eye][faces]
        lo = np.clip(np.floor(xyz[:, :, :2].min(1)).astype(int), 0, n)
        hi = np.clip(np.ceil(xyz[:, :, :2].max(1)).astype(int), 0, n)
        edge = xyz[:, 1:] - xyz[:, :1]
        dets = edge[:, 0, 0]*edge[:, 1, 1] - edge[:, 0, 1]*edge[:, 1, 0]
        ids = np.flatnonzero((lo < hi).all(1) & (abs(dets) > 1e-8))
        if shade:
            normals = np.cross(p[faces[:, 1]]-p[faces[:, 0]], p[faces[:, 2]]-p[faces[:, 0]])
            normals /= np.maximum(1e-10,np.linalg.norm(normals,axis=1,keepdims=True))
            flip = np.where(normals@eye >= 0., 1., -1.)
            brightness = .73 + .23*np.maximum(0., (normals*flip[:, None])@(.62*eye + np.array([-.34, .54, 0.])))
        for i in ids:
            x0,y0=lo[i]; x1,y1=hi[i]
            px = np.arange(x0, x1)[None, :] + .5 - xyz[i, 0, 0]
            py = np.arange(y0, y1)[:, None] + .5 - xyz[i, 0, 1]
            u, v = edge[i]
            h1=(px*v[1]-py*v[0])/dets[i]
            h2=(u[0]*py-u[1]*px)/dets[i]
            z = xyz[i,0,2]+h1*u[2]+h2*v[2]
            tile=image[y0:y1,x0:x1]
            ok=(h1>=0)&(h2>=0)&(h1+h2<=1)&(z>tile)
            tile[ok]=z[ok]
            if shade:
                values[y0:y1,x0:x1][ok]=brightness[i]
    return (image, values) if shade else image


def probe(case, angle, n=100):
    meshes = case["meshes"]
    center = np.array([0., .90, .02])
    scale = n/1.95
    depths = {slot:raster(parts,angle,center,scale,n) for slot,parts in meshes.items()}
    empty = np.full((n,n), -np.inf)
    for slot, liners in GEAR.items():
        if slot not in depths:
            continue
        armor = depths[slot]
        body = depths.get("skin",empty)
        cloth = np.maximum.reduce([depths.get(k,empty) for k in liners])
        inner = np.maximum(body, cloth)
        visible = np.isfinite(armor)
        # Side views reveal empty space that would be hidden behind the plate
        # in a head-on view. Fill only enclosed voids; don't count overhang as
        # a hole merely because it widens the silhouette.
        skin_mask=np.isfinite(inner)
        union=skin_mask|visible
        holes=binary_fill_holes(union)&~union
        near=distance_transform_edt(~visible) <= max(2.,.032*scale)
        # Distinct measure for armor projectively detached from underlying
        # body by more than a typical beveled edge (12 mm).
        overhang = visible & (distance_transform_edt(~skin_mask)>.012*scale)
        clearance = inner[visible]-armor[visible]
        # Depth flags can include intentional overlaps, e.g. open straps,
        # profile limbs, or clothing rims. Confirm visually before editing.
        yield {
            "slot":slot, "angle":angle, "armor_px":int(visible.sum()),
            "gap_px":int((holes&near).sum()),
            "overhang_px":int(overhang.sum()),
            "body_overhang_px":int((visible & (distance_transform_edt(~np.isfinite(body))>.012*scale)).sum()),
            "cloth_ahead_px":int(((cloth[visible]-armor[visible]>.002)&(clearance<.062)).sum()),
            "skin_ahead_px":int(((body[visible]-armor[visible]>.002)&(clearance<.062)).sum()),
        }


def paint(case, angle, center, size=.87, n=250):
    from PIL import Image
    scale = n/size
    depth = np.full((n,n),-np.inf)
    rgb = np.empty((n,n,3),dtype=np.uint8)
    rgb[:] = (37, 43, 56)
    for slot in PALETTE:
        if slot not in case["meshes"]:
            continue
        d, brightness = raster(case["meshes"][slot],angle,center,scale,n,True)
        use = d>depth
        depth[use]=d[use]
        rgb[use]=(brightness[use,None]*np.array(PALETTE[slot])[None,:]).astype(np.uint8)
    return Image.fromarray(rgb)


def sheet(before, after, output):
    from PIL import Image, ImageDraw
    fields = [("female","Flight Crew","compact"), ("female","Flight Crew","neutral"),
              ("male","Flight Crew","neutral"), ("female","Red-Lens Armor","broad"),
              ("male","Red-Lens Armor","a_pose"), ("female","Comms Operator","neutral")]
    def index(cases):
        return {(item["base"],item["case"],item["fit"]):item for item in cases}
    pre, post = index(before),index(after)
    fields = [k for k in fields if k in pre and k in post]
    n=196
    all_angles=(90,42,0,180)
    sheet=Image.new("RGB",(n*len(all_angles)*2,54+(n+25)*len(fields)),(24,29,40))
    draw=ImageDraw.Draw(sheet)
    draw.text((14,9),"CharStudio armor review | posed Godot geometry (diagnostic colors)",fill="white")
    for k, name in enumerate(("Old profile", "Closer fit")):
        for j, angle_name in enumerate(("Side","3/4","Front","Back")):
            draw.text(((k*4+j)*n+10,30),f"{name} | {angle_name}",fill="#c8cfe1")
    for i, field in enumerate(fields):
        y=54+(n+25)*i
        draw.text((12,y),f"{field[1]} / {field[0]} / {field[2]}",fill="white")
        for k, source in enumerate((pre,post)):
            case=source[field]
            for j, angle in enumerate(all_angles):
                sheet.paste(paint(case,angle,np.array([0.,1.16,.02]),n=n),((k*4+j)*n,y+20))
    sheet.save(output,quality=91)


def audit_row(row):
    head={k:row[k] for k in ("base","case","fit")}
    return [head | metrics for angle in ANGLES for metrics in probe(row,angle)]


def compare_baseline(baseline, candidate, tolerance):
    """Catch regressions against an accepted audit at the same sweep settings."""
    def read(path):
        with path.open(newline="") as f:
            rows = list(csv.DictReader(f))
        keys = ("base", "case", "fit", "slot", "angle")
        result = {tuple(row[k] for k in keys): row for row in rows}
        if not rows or len(result) != len(rows):
            raise ValueError(f"{path.name}: expected unique, nonempty audit rows")
        return result

    old, new = read(baseline), read(candidate)
    if old.keys() != new.keys():
        raise ValueError("Baseline cases differ; export both with the same sweep settings.")
    totals = defaultdict(lambda: [0, 0])
    new_holes = []
    for k in old:
        side = abs(int(k[-1])) == 90
        # Compare armor to the skin, not to trousers that were deliberately tucked.
        stand_off = "body_overhang_px" if "body_overhang_px" in old[k] else "overhang_px"
        metrics = ("gap_px", stand_off, "cloth_ahead_px", "skin_ahead_px")
        for metric in metrics:
            bucket = ("side" if side else "other", k[-2], metric)
            totals[bucket][0] += int(old[k][metric])
            totals[bucket][1] += int(new[k][metric])
        if side and int(new[k]["gap_px"]) - int(old[k]["gap_px"]) >= 4:
            new_holes.append(k)
    for bucket, (prior, current) in sorted(totals.items()):
        if current > prior + max(10, math.ceil(prior * tolerance)):
            print("Review regression:", *bucket, f"{prior} -> {current}")
            new_holes.append(bucket)
    for k in new_holes:
        if len(k) == 5:
            print("Review new side gap:", *k)
    return not new_holes


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("csv",type=Path)
    parser.add_argument("--before",type=Path)
    parser.add_argument("--sheet",type=Path)
    parser.add_argument("--jobs",type=int,default=1)
    parser.add_argument("--baseline-csv",type=Path,
                        help="Compare against an accepted CSV with the same sweep cases")
    parser.add_argument("--tolerance",type=float,default=.05,
                        help="Relative increase allowed per slot/view group, above the 10 px noise floor")
    args=parser.parse_args()
    if not 0 <= args.tolerance <= 1:
        parser.error("--tolerance must be between 0 and 1")
    data=json.loads(args.input.read_text())
    if not data:
        parser.error("No posed geometry in the audit input; check the Godot export.")
    cols=("gap_px","overhang_px","body_overhang_px","cloth_ahead_px","skin_ahead_px")
    total=defaultdict(lambda:np.zeros(len(cols),dtype=int))
    workers=ProcessPoolExecutor(max_workers=args.jobs) if args.jobs>1 else nullcontext()
    with open(args.csv,"w",newline="") as f, workers as pool:
        writer=csv.DictWriter(f,fieldnames=["base","case","fit","slot","angle","armor_px",*cols])
        writer.writeheader()
        results=map(audit_row,data) if pool is None else pool.map(audit_row,data,chunksize=5)
        for rows in results:
            for metrics in rows:
                writer.writerow(metrics)
                total[("side" if abs(metrics["angle"])==90 else "other",metrics["slot"])]+=[metrics[k] for k in cols]
    print(f"{len(data)} configurations; five views each; {' / '.join(cols)}")
    for key,row in sorted(total.items()):
        print(*key,":",*row)
    if args.before and args.sheet:
        sheet(json.loads(args.before.read_text()),data,args.sheet)
    if args.baseline_csv:
        try:
            clean = compare_baseline(args.baseline_csv, args.csv, args.tolerance)
        except ValueError as error:
            parser.error(str(error))
        if not clean:
            raise SystemExit(1)


if __name__=="__main__":
    main()
