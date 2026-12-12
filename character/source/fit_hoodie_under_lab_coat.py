"""Build lab-coat underlayers, reusing their original texture and morph streams."""
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SOURCE = "w115_casual_hoodie"
TARGET = "w115_casual_hoodie_under_lab"
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}
TYPES = {5126: "<f4", 5125: "<u4", 5123: "<u2"}


def read_mesh(stem):
    doc = json.loads((ASSETS / (stem + ".gltf")).read_text())
    streams = [(ASSETS / item["uri"]).read_bytes() for item in doc["buffers"]]
    primitive = doc["meshes"][0]["primitives"][0]

    def read(index):
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        return np.frombuffer(streams[view["buffer"]], dtype=TYPES[acc["componentType"]],
                             count=acc["count"] * WIDTH[acc["type"]],
                             offset=view.get("byteOffset", 0) + acc.get("byteOffset", 0)).reshape(
                                 -1, WIDTH[acc["type"]])

    return doc, primitive, read


def ramp(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def nearest_skin(points, triangles):
    # Project onto nearby triangles or their edges, not just the sparse mesh vertices.
    _, idx = cKDTree(triangles.mean(axis=1)).query(points, k=36)
    a, b, c = triangles[idx].transpose(2, 0, 1, 3)
    p = points[:, None, :]
    ab, ac = b - a, c - a
    n = np.cross(ab, ac)
    dd = np.maximum(np.sum(n*n, axis=-1), 1e-20)
    q = p - (np.sum((p-a)*n, axis=-1)/dd)[..., None]*n
    s = np.sum(np.cross(ab, q-a)*n, axis=-1)
    t = np.sum(np.cross(c-b, q-b)*n, axis=-1)
    u = np.sum(np.cross(a-c, q-c)*n, axis=-1)
    distance = np.where((s >= -1e-10) & (t >= -1e-10) & (u >= -1e-10), np.sum((q-p)**2, axis=-1), np.inf)
    for end, start in ((b,a), (c,b), (a,c)):
        edge = end - start
        f = np.clip(np.sum((p-start)*edge, axis=-1)/np.maximum(np.sum(edge*edge,axis=-1),1e-20),0,1)
        trial = start + edge*f[...,None]
        d = np.sum((trial-p)**2,axis=-1)
        q = np.where((d<distance)[...,None],trial,q)
        distance = np.minimum(distance,d)
    return q[np.arange(len(points)), distance.argmin(axis=1)]


def append(doc, data, arr, component, label, target):
    # Add only the variant accessors; keep all original morph channels and UVs.
    data.extend(bytes(-len(data) % 4))
    view = len(doc["bufferViews"])
    doc["bufferViews"].append({"buffer": 1, "byteOffset": len(data), "byteLength": arr.nbytes, "target": target})
    data.extend(arr.tobytes())
    index = len(doc["accessors"])
    doc["accessors"].append({"bufferView": view, "componentType": component, "count": len(arr), "type": label,
                             "min": arr.reshape(len(arr), -1).min(0).tolist(),
                             "max": arr.reshape(len(arr), -1).max(0).tolist()})
    return index


def build(source, target, has_hood):
    doc, prim, load = read_mesh(source)
    _, skin, skin_load = read_mesh("female_body")
    p0 = load(prim["attributes"]["POSITION"])
    uv = load(prim["attributes"]["TEXCOORD_0"])
    f0 = load(prim["indices"]).reshape(-1, 3)
    base = skin_load(skin["attributes"]["POSITION"])
    skin_faces = skin_load(skin["indices"]).reshape(-1, 3)
    skin_tri = base[skin_faces]
    # Mesh atlas: first four panels are the fleece shell, lower panels 5/6 the hood.
    hood = ((uv[:, 0] >= .25) & (uv[:, 0] < .75) & (uv[:, 1] >= .5)) if has_hood else np.zeros(len(uv), dtype=bool)
    # Keep the original rolled lip and hood rim as a real silhouette. Gather the
    # lower drape upward and inward so it sits above the coat's back shoulder.
    p = p0.copy()
    p[hood, 0] *= .86
    p[hood, 1] += .010 + .048 * (1-ramp(1.265,1.413,p0[hood,1]))
    p[hood, 2] = p0[hood,2] * .87 - .008
    torso_sleeve = ~hood
    q = p0[torso_sleeve]
    near = nearest_skin(q, skin_tri)
    offset = q - near
    gap = np.sqrt(np.sum(offset * offset, axis=1))
    # Opaque coat covers the outer bulk. Retain a narrow fabric gap and a
    # little extra depth in the exposed front center, including the pocket.
    front = ramp(.03,.09,q[:,2]) * (1-ramp(.035,.085,np.abs(q[:,0])))
    clearance = .0035 + .0055 * front
    p[torso_sleeve] = near + offset * np.minimum(1.,clearance/np.maximum(gap,1e-8))[:,None]
    if not has_hood:
        # Keep the closed shorts topology and the clean hem in the opening.
        # Side and back ease are reduced without lifting the leg openings.
        p[:, 1] = p0[:, 1]
        p[:, 0] -= np.sign(p0[:,0])*.032*ramp(.085,.155,np.abs(p0[:,0]))
    else:
        # Let the upper insert finish just above the overlapped waistband.
        p[torso_sleeve, 1] += .010*(1-ramp(.967,1.010,q[:,1]))
        p[torso_sleeve, 2] += .010*(1-ramp(.971,1.021,q[:,1]))*front
        # Flatten the covered lapel edges a little more than the printed center.
        beside = ramp(.059,.102,np.abs(q[:,0]))*ramp(1.13,1.21,q[:,1])*(1-ramp(1.29,1.34,q[:,1]))*ramp(.015,.07,q[:,2])
        p[torso_sleeve, 2] -= .011*beside
    # The coat fully covers the back and sleeves. Keep only the front insert and
    # folded hood in this underlayer, so it cannot poke through the shoulder seams
    # at high bust/arm values. The full hoodie is still used without the coat.
    front_panel = ((uv[:, 0] < .25) & (p0[:, 2] > -.015))
    edge = .139 - .027*ramp(1.12,1.23,p0[:,1])
    keep = (front_panel & (np.abs(p0[:,0]) <= edge))[f0].all(axis=1) | hood[f0].all(axis=1)
    triangles = f0[keep] if has_hood else f0
    # Recompute smooth normals across coincident UV splits in the altered surface.
    q = p[triangles]
    n = np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    _, groups = np.unique(np.round(p,6),axis=0,return_inverse=True)
    acc = np.zeros((groups.max()+1,3))
    for k in range(3):
        np.add.at(acc,groups[triangles[:,k]],n)
    n = acc[groups]
    length = np.linalg.norm(n,axis=1,keepdims=True)
    n = np.where(length>1e-12, n/np.maximum(length,1e-12), load(prim["attributes"]["NORMAL"]))
    data = bytearray()
    prim["attributes"]["POSITION"] = append(doc,data,np.ascontiguousarray(p,dtype="<f4"),5126,"VEC3",34962)
    prim["attributes"]["NORMAL"] = append(doc,data,np.ascontiguousarray(n,dtype="<f4"),5126,"VEC3",34962)
    prim["indices"] = append(doc,data,np.ascontiguousarray(triangles.ravel(),dtype="<u2"),5123,"SCALAR",34963)
    doc["buffers"].append({"uri":target+".bin","byteLength":len(data)})
    doc["nodes"][0]["name"] = doc["meshes"][0]["name"] = target
    (ASSETS/(target+".bin")).write_bytes(data)
    (ASSETS/(target+".gltf")).write_text(json.dumps(doc,separators=(",",":"))+"\n")
    print(f"{target}: {len(triangles)} retained triangles; {int(hood.sum())} hood vertices; {len(data)} new bytes")


if __name__ == "__main__":
    build(SOURCE, TARGET, True)
    build("w115_casual_shorts", "w115_casual_shorts_under_lab", False)
