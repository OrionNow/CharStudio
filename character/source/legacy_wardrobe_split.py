"""Extract separable geometry from the original fitted Legacy wardrobe.

Run from the Godot project: python character/source/legacy_wardrobe_split.py
Original scenes are left intact for pre-inventory callers.
"""
import json
from pathlib import Path

import numpy as np

from transplant_head import emit, mesh, read
import w115_classic_mechanic as mechanic
import w115_casual_maid as casual

ASSETS = Path(__file__).resolve().parent.parent / "assets"
OUT = ASSETS / "legacy_female"


def subset(record, keep):
    name, attrs, tris, shapes = record
    faces = tris[keep]
    used, inverse = np.unique(faces, return_inverse=True)
    return (name, {k: v[used] for k, v in attrs.items()}, inverse.reshape(-1, 3),
            {k: {a: b[used] for a, b in v.items()} for k, v in shapes.items()
             if np.max(abs(v["POSITION"][used])) > 1e-7})


def write(name, record, atlas):
    _, attrs, tris, shapes = record
    emit(OUT, name, [(name, attrs, tris, shapes)], atlas=True)
    path = OUT / (name + ".gltf")
    doc = json.loads(path.read_text())
    doc["asset"]["generator"] = "CharStudio legacy garment separation"
    doc["images"][0]["uri"] = "../" + atlas
    doc["samplers"] = [{"magFilter": 9728, "minFilter": 9728, "wrapS": 33071, "wrapT": 33071}]
    doc["textures"][0]["sampler"] = 0
    doc["materials"][0]["doubleSided"] = True
    path.write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    print(name, len(tris), "triangles")


def mechanic_split():
    stem = "w115_classic_mechanic_coveralls"
    original = mesh(read(ASSETS, stem))
    # Original generator emits the tank, cloth panels, gloves, then detailing.
    # Use the same generator ranges and culling, but retain original vertices,
    # UVs, normals and morph values verbatim when partitioning the scene.
    casual.SWATCH = list(mechanic.sw)
    obj = casual.Garment()
    sizes = {}
    for part in ("tank", "torso", "cuffs", "legs", "gloves"):
        start = len(obj.faces)
        mechanic.shell(obj, part)
        xyz = np.asarray(obj.p)[np.asarray(obj.faces[start:])]
        areas = np.linalg.norm(np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]), axis=1)
        sizes[part] = np.count_nonzero(areas > 1e-9)
    tank_end = sizes["tank"]
    glove_start = tank_end + sizes["torso"] + sizes["cuffs"] + sizes["legs"]
    glove_end = glove_start + sizes["gloves"]
    index = np.arange(len(original[2]))
    masks = (index < tank_end, (index >= glove_start) & (index < glove_end))
    # Guard the generator/production correspondence before assigning any face.
    pts = original[1]["POSITION"][original[2]]
    assert pts[masks[0], :, 1].min() > .90 and abs(pts[masks[0], :, 0]).max() < .13
    assert abs(pts[masks[1], :, 0]).max() > .26
    assert glove_end < len(index) and not (masks[0] & masks[1]).any()
    for name, take in zip(("mechanic_tank", "mechanic_gloves", "mechanic_jumpsuit"),
                          (*masks, ~(masks[0] | masks[1]))):
        write(name, subset(original, take), stem + ".png")


def parade_split():
    stem = "w115_classic_parade_tunic"
    original = mesh(read(ASSETS, stem))
    # Tiles 6/7 are the belt web and buckle; tile 8 is the pair of
    # epaulettes. The split skirt is part of the tunic, not a second garment.
    uv = original[1]["TEXCOORD_0"][original[2]].mean(axis=1)
    tile = np.floor(uv[:, 0] * 4).astype(int) + 4 * np.floor(uv[:, 1] * 4).astype(int)
    belt, epaulettes = np.isin(tile, [6, 7]), tile == 8
    assert belt.any() and epaulettes.any() and not (belt & epaulettes).any()
    for name, take in (("parade_tunic", ~(belt | epaulettes)), ("parade_belt", belt),
                       ("parade_epaulettes", epaulettes)):
        write(name, subset(original, take), stem + ".png")


def maid_split():
    stem = "w115_maid_dress"
    original = mesh(read(ASSETS, stem))
    uv = original[1]["TEXCOORD_0"][original[2]]
    pos = original[1]["POSITION"][original[2]]
    # White bib, scalloped front apron and rear ties. The petticoat, ruffles
    # and collar are sewn into the main dress; the apron can be unfastened.
    tile = (np.floor(uv[:, :, 0] * 4) + 4 * np.floor(uv[:, :, 1] * 2)).astype(int)
    apron = np.all(np.isin(tile, [4, 6]), axis=1)
    # Twelve rear tie triangles use pale swatches rather than a panel tile.
    ties = (pos[:, :, 2].max(axis=1) <= -.095) & (pos[:, :, 1].max(axis=1) <= 1.057) & \
        (pos[:, :, 1].max(axis=1) >= .99) & np.all(tile == 7, axis=1)
    apron |= ties
    assert np.count_nonzero(ties) == 12 and 300 < np.count_nonzero(apron) < 420
    write("maid_dress", subset(original, ~apron), stem + ".png")
    write("maid_apron", subset(original, apron), stem + ".png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    mechanic_split()
    parade_split()
    maid_split()
