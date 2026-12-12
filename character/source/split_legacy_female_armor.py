"""Split migrated female armor sets into physical equipment slots.

The legacy combined GLTFs stay intact for the old wardrobe API. Source
shell/panel operation boundaries identify which triangles belong to each
physical piece. Only the new armor slot pieces replay with reduced clearance;
unarmored clothing, UVs, original topology and legacy combined files stay intact.
"""
from argparse import ArgumentParser
from copy import deepcopy
from inspect import signature
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
from transplant_head import emit, mesh, read
import w115_charcoal as charcoal
import w115_fidelity_patrol as patrol
import w115_fidelity_sleeveless as tactical


# Indexes refer to the source builder's outer shell/panel calls in order.
# Sewn cargo pockets remain with patrol trousers; hanging carriers come off
# with their belt. Charcoal arm/leg plates remain usable independently.
PIECES = {
    "w115_tactical_pants": {
        "tactical_pants": (0,),
        "tactical_belt": (1, 4, 7, 8),
        "tactical_leg_kit": (2, 3, 5, 6, 9, 10),
    },
    "w115_armor_top": {
        "patrol_liner": (0,),
        "patrol_chest": (1, 2, 3, 7, 8, 9, 12, 13, 14),
        "patrol_shoulders": (4, 5, 6, 10, 11),
        "patrol_bracers": (15, 16, 17, 18),
    },
    "w115_armor_pants": {
        "patrol_pants": (0, 6, 7, 10, 11),
        "patrol_belt": (1, 3, 4, 5, 9),
        "patrol_leg_plates": (2, 8, 12),
    },
    "w115_charcoal_plate_top": {
        "charcoal_chest": (0, 1, 2, 7, 8, 9, 10, 13, 14, 15, 16),
        "charcoal_shoulders": (3, 5, 6, 11, 12),
        "charcoal_bracers": (4,),
    },
    "w115_charcoal_plate_legs": {
        "charcoal_belt": (0, 3, 4, 10, 16),
        "charcoal_leg_kit": (1, 2, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15),
    },
}


# Trim air clearance, not the visible design. Keep at least the same fraction
# of shaped bevels on every edge and do not shave the cloth or the belt slots.
CLEARANCE = {
    "tactical_leg_kit": (.74, .78, .90),
    "patrol_chest": (.72, .80, .90),
    "patrol_shoulders": (.66, .71, .88),
    "patrol_bracers": (.74, .76, .92),
    "patrol_leg_plates": (.73, .78, .90),
    "charcoal_chest": (.70, .73, .90),
    "charcoal_shoulders": (.64, .69, .88),
    "charcoal_bracers": (.71, .76, .92),
    "charcoal_leg_kit": (.76, .79, .90),
}


def trace_geometry(stem, body, clearances=None):
    ranges = []

    class Recorder(charcoal.Builder):
        def replay(self, method, args, kwargs):
            start = len(self.tri)
            recipe = (clearances or {}).get(len(ranges))
            call = signature(method).bind(*args, **kwargs)
            if recipe:
                pad, gap, relief = recipe
                call.apply_defaults()
                a = call.arguments
                if "offset" in a:
                    a["offset"] = a["offset"] * pad
                else:
                    a["gap"] *= gap
                    for dim in ("rise", "wall", "soft"):
                        a[dim] *= relief
            method(*call.args, **call.kwargs)
            ranges.append((start, len(self.tri)))

        def shell(self, *args, **kwargs):
            self.replay(super().shell, args, kwargs)

        def panel(self, *args, **kwargs):
            self.replay(super().panel, args, kwargs)

    if stem.startswith("w115_tactical"):
        with patch.object(tactical, "Builder", Recorder):
            record = tactical.build_model("pants", body)
    elif stem.startswith("w115_armor"):
        with patch.object(patrol.rig, "Builder", Recorder):
            record = patrol.sculpt(body, stem)
    else:
        with patch.object(charcoal, "Builder", Recorder):
            record = charcoal.sculpt(body, stem.removeprefix("w115_charcoal_"))
    return record, ranges


def regenerate(assets):
    out = assets / "legacy_female_armor"
    out.mkdir(exist_ok=True)
    body = charcoal.Body(mesh(read(assets, "female_body")))

    for stem, items in PIECES.items():
        original = read(assets, stem)
        _, source, old_faces, targets = mesh(original)
        (_, traced, faces, _), operation_ranges = trace_geometry(stem, body)
        # A source edit cannot silently move the boundaries on the old file.
        np.testing.assert_array_equal(old_faces, faces)
        for attr in ("POSITION", "TEXCOORD_0"):
            np.testing.assert_allclose(source[attr], traced[attr], rtol=0, atol=1e-6)
        assert operation_ranges[-1][1] == len(old_faces), stem
        assert sorted(i for group in items.values() for i in group) == list(range(len(operation_ranges))), stem

        offsets = {i: CLEARANCE[name] for name, ops in items.items() if name in CLEARANCE for i in ops}
        (_, fitted, fitted_faces, fitted_targets), fit_ranges = trace_geometry(stem, body, offsets)
        assert fit_ranges == operation_ranges, stem
        np.testing.assert_array_equal(fitted_faces, old_faces)
        np.testing.assert_allclose(fitted["TEXCOORD_0"], source["TEXCOORD_0"], rtol=0, atol=1e-7)
        fitted = {k: (v.astype(source[k].dtype) if k in ("POSITION","NORMAL") else source[k]) for k,v in fitted.items()}
        fitted_targets = {k: {tag: v.astype(np.float32) for tag,v in deltas.items()} for k,deltas in fitted_targets.items()}

        all_faces = []
        for name, indexes in items.items():
            triangles = np.concatenate([old_faces[start:end] for start, end in
                                        (operation_ranges[i] for i in indexes)])
            vertices, local_faces = np.unique(triangles, return_inverse=True)
            local_faces = local_faces.reshape(triangles.shape)
            attrs = fitted if name in CLEARANCE else source
            shapes = fitted_targets if name in CLEARANCE else targets
            attributes = {k: v[vertices] for k, v in attrs.items()}
            morphs = {k: {tag: v[vertices] for tag, v in deltas.items()}
                      for k, deltas in shapes.items()}
            # Avoid storing entirely stationary weight channels for this piece.
            morphs = {k: v for k, v in morphs.items() if any(np.any(d) for d in v.values())}
            emit(out, name, [(name, attributes, local_faces, morphs)], atlas=True)

            f = out / (name + ".gltf")
            d = json.loads(f.read_text())
            template = original[0]
            for key in ("images", "textures", "samplers", "materials"):
                if key in template:
                    d[key] = deepcopy(template[key])
            for ref in d["images"]:
                ref["uri"] = "../" + ref["uri"]
            d["asset"]["generator"] = "CharStudio legacy female armor equipment split"
            f.write_text(json.dumps(d, separators=(",", ":")) + "\n")

            # Verify the full triangle payload after GLTF serialization, not
            # just vertex counts. The union must reproduce the old mesh.
            _, split, split_faces, split_targets = mesh(read(out, name))
            for key, val in attrs.items():
                np.testing.assert_array_equal(val[triangles], split[key][split_faces])
            for key, deltas in shapes.items():
                for channel, val in deltas.items():
                    if key not in split_targets:
                        assert not np.any(val[triangles]), (name, key, channel)
                    else:
                        np.testing.assert_array_equal(val[triangles], split_targets[key][channel][split_faces])
            all_faces.extend(map(tuple, triangles.tolist()))
            print(f"{name}: {len(triangles)} triangles, {len(morphs)} blend targets")
        assert sorted(all_faces) == sorted(map(tuple, old_faces.tolist())), stem


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("assets", nargs="?", type=Path,
                        default=Path(__file__).resolve().parents[1] / "assets")
    regenerate(parser.parse_args().assets)
