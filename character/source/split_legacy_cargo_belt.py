"""Extract the separately authored cargo waist belt, preserving legacy assets."""
import json
from pathlib import Path
import numpy as np
from transplant_head import emit, mesh, read

ASSETS = Path(__file__).resolve().parents[1] / "assets"
OLD = "w115_cargo_pants"
BELT_TRIANGLES = slice(476, 564)  # w115_fidelity_cargos: cut(tile 12/13), panel(tile 10)


def main():
    doc, data = read(ASSETS, OLD)
    _, verts, triangles, morphs = mesh((doc, data))
    assert doc["asset"]["extras"]["buffer_crc"] == "0x45868006", "Review the authored belt split against the new source"
    assert len(triangles) == 884
    belt = np.arange(len(triangles))[BELT_TRIANGLES]
    pants = np.setdiff1d(np.arange(len(triangles)), belt)
    for stem, keep in (("legacy_cargo_belt", belt), ("legacy_cargo_trousers", pants)):
        used, indices = np.unique(triangles[keep], return_inverse=True)
        attrs = {name: values[used] for name, values in verts.items()}
        targets = {name: {key: values[used] for key, values in attrs.items()}
                   for name, attrs in morphs.items()}
        emit(ASSETS, stem, [(stem, attrs, indices.reshape(-1, 3), targets)], atlas=True)
        path = ASSETS / (stem + ".gltf")
        out = json.loads(path.read_text())
        for key in ("images", "textures", "samplers", "materials"):
            out[key] = doc[key]
        path.write_text(json.dumps(out, separators=(",", ":")) + "\n")
        _, decoded, faces, shaped = mesh(read(ASSETS, stem))
        for name, values in attrs.items():
            assert np.array_equal(values, decoded[name])
            assert np.array_equal(decoded[name][faces], verts[name][triangles[keep]])
        for name, keys in shaped.items():
            for key, value in keys.items():
                assert np.array_equal(value[faces], morphs[name][key][triangles[keep]])
        print(f"{stem}: {len(faces)} exact original triangles and {len(shaped)} unchanged shape targets")
    assert np.array_equal(np.sort(np.r_[belt, pants]), np.arange(len(triangles)))


if __name__ == "__main__":
    main()
