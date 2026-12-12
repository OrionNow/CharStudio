"""Extract removable gear from the male legacy Wardrobe meshes.

Builds additive variants; original resources/legacy numbers are unchanged.
Islands are found by welding rounded positions across UV and normal seams,
then classified against the legacy asset by triangle count and bounds. There
are no position, normal, UV, or shape edits. Keeping the original stream
order and triangle winding preserves materials and slider behavior.
"""
from pathlib import Path
from copy import deepcopy
import json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from transplant_head import read, mesh, emit

ASSETS=Path(__file__).resolve().parents[1]/"assets"
OUT=ASSETS/"legacy_male_gear"
# Lists deliberately disjoint; named grouping is the sole policy decision.
FIELD_TOP={
    "field_jacket": [0,11],
    "field_vest": [2,6,8,9,10,12,13,14,18,21,22,23,24],
    "field_waist": [3,4,5,7,15,16,17,19,20,25,26],
    "field_arm_guards": [1,27],
}
FIELD_BOTTOM={
    "field_trousers": [0,1,2,3,8,9],
    "field_knee_pads": [4,5,6,7],
}
NAVY_COAT={
    "navy_coat": [0,1,2,15,18,23,25,26,27],
    "navy_crossbelt": [3,4,5,6,7,8,9,10,11,12,13,14,16,17,19,20,21,22,24,28,29,30,31,32,33,34,35],
}
SOURCES={
    "wm_field_top":(FIELD_TOP, [548,34,142,40,40,40,148,40,124,40,40,174,40,40,40,40,40,40,40,40,40,124,148,40,40,40,40,34]),
    "wm_field_pants":(FIELD_BOTTOM,[40,40,280,48,40,40,40,40,40,40]),
    "wm_service_tunic":({"service_tunic": [0,1,3,4,6,7,8], "service_belt": [2,5]},
                        [482,11,64,18,16,22,77,19,11]),
    "wm_blue_coat":(NAVY_COAT,[364,140,186,32,32,14,14,14,14,12,12,2,2,14,14,8,12,12,2,12,12,2,2,48,12,8,46,2,12,12,2,2,12,12,2,2]),
}


def island_ids(a,t):
    _,v=np.unique(a["POSITION"].round(5),axis=0,return_inverse=True)
    v=np.asarray(v).reshape(-1);w=v[t]
    g=coo_matrix((np.ones(w.size),(w.ravel(),np.roll(w,1,axis=1).ravel())),shape=(int(v.max()+1),)*2)
    count,labels=connected_components(g,directed=False)
    islands=labels[w[:,0]]
    sizes=np.bincount(islands,minlength=count)
    assert np.all(labels[w]==islands[:,None])
    return islands,sizes


def output(stem,constituents,expected_counts):
    original=read(ASSETS,stem)
    _,a,t,m=mesh(original)
    islands,count=island_ids(a,t)
    assert count.tolist()==expected_counts, (stem,"legacy source island layout changed")
    groups=[i for values in constituents.values() for i in values]
    assert sorted(groups)==list(range(len(count))), (stem,"parts do not partition all faces")
    src=original[0]
    written=np.empty(len(t),dtype=bool)
    written[:]=False
    for new,group in constituents.items():
        covered=np.isin(islands,group)
        assert covered.any() and not (written & covered).any()
        written |= covered
        ids,tri=np.unique(t[covered],return_inverse=True)
        tri=np.asarray(tri).reshape((-1,3))
        attrs={k:v[ids] for k,v in a.items()}
        morph={k:{key:v[ids] for key,v in d.items()} for k,d in m.items()}
        emit(OUT,new,[(new,attrs,tri,morph)],atlas=True)
        path=OUT/(new+".gltf")
        doc=json.loads(path.read_text())
        for key in ("materials","textures","samplers","images"):
            if key in src:doc[key]=deepcopy(src[key])
        for image in doc["images"]:
            image["uri"]="../"+image["uri"]
        doc["asset"]["generator"]="CharStudio exact fitted legacy gear extraction"
        doc["asset"]["extras"].update(source=stem,islands=group)
        path.write_text(json.dumps(doc,separators=(",",":"))+"\n")
        _,checked,c_t,c_m=mesh(read(OUT,new))
        assert np.array_equal(ids[c_t],t[covered])
        assert all(np.array_equal(checked[k],value) for k,value in attrs.items())
        assert list(c_m)==list(morph)
        assert all(np.array_equal(c_m[k][key],val) for k,d in morph.items() for key,val in d.items())
        print(stem,"=>",new,len(tri),"triangles,",len(morph),"unchanged fit channels")
    assert written.all()


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    for source,args in SOURCES.items(): output(source,*args)
