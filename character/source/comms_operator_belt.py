"""Produce one Comms Operator belt and refit it without changing its UVs/topology."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import cloaked_operator_female as construction
from cloaked_operator_refit import Anchored, fitted_normals, surface_pairs, verify
from transplant_head import emit, mesh, read
from w115_charcoal import Body

ASSETS = Path(__file__).resolve().parents[1] / "assets"
FEMALE, MALE = [ASSETS / ("comms_operator_" + s) for s in ("female", "male")]

def art():
    im = Image.new("RGB", (512,512), "#434047")
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(130)
    for t, col in {9:(49,44,48),10:(57,50,53),11:(113,103,104)}.items():
        ox,oy = (t%4)*128,(t//4)*128
        for y in range(0,128,4):
            for x in range(0,128,4):
                shift = int(rng.integers(-2,3))
                shade = tuple(int(a+shift) for a in col)
                d.rectangle((ox+x,oy+y,ox+x+3,oy+y+3),fill=shade)
        def rect(x,y,w,h,c):d.rectangle((ox+x,oy+y,ox+x+w,oy+y+h),fill=c)
        def line(points,c,w=1):d.line([(ox+x,oy+y) for x,y in points],fill=c,width=w)
        if t == 9:
            for y in (12,25,48,75,104):
                line([(0,y),(127,y)],"#51484b",2)
        elif t == 10:
            rect(9,13,109,34,"#4c4448")
            line([(9,45),(34,55),(101,55),(118,47)],"#292630",3)
            line([(11,13),(117,13)],"#696062",2)
            for x in (16,112):
                rect(x,28,3,4,"#897062")
                line([(x,62),(x,110)],"#62565a",2)
            rect(55,41,14,22,"#323038")
        else:
            line([(9,14),(118,14),(117,110),(11,111),(9,14)],"#a59491",4)
            line([(16,21),(109,100)],"#564b51",3)
            line([(111,21),(18,100)],"#564b51",3)
            for x in (20,106):
                for y in (23,102):
                    rect(x,y,4,4,"#6e5250")
    im.save(FEMALE/"belt_atlas.png",optimize=True)

def belt(o):
    b = o.b
    x,y = b.x,b.y
    construction.cloth_shell(o,(y-.975,1.035-y,.173-np.abs(x)),.037,tile=9)
    construction.torso_panel(o,0,1.005,.086,.051,11,.043,.022,'legs')
    for side in (-1,1):
        construction.torso_panel(o,side*.111,.979,.061,.094,10,.047,.027,'legs')
        construction.torso_panel(o,side*.153,.980,.044,.073,10,.033,.022,'legs',True)
        construction.torso_panel(o,side*.053,1.008,.017,.053,10,.033,.012,'legs')

def set_atlas(folder):
    source = folder/"waist.gltf"
    obj=json.loads(source.read_text())
    obj["asset"]["generator"] = "CharStudio shared Comms Operator belt"
    obj["images"][0]["uri"]= "belt_atlas.png" if folder==FEMALE else "../comms_operator_female/belt_atlas.png"
    obj["samplers"]=[{"magFilter":9728,"minFilter":9728,"wrapS":33071,"wrapT":33071}]
    obj["textures"][0]["sampler"]=0
    source.write_text(json.dumps(obj,separators=(",",":"))+"\n")

def main():
    for p in (FEMALE,MALE):
        p.mkdir(parents=True,exist_ok=True)
    art()
    female,male = [Body(mesh(read(ASSETS,s+"_body"))) for s in ("female","male")]
    source = construction.Builder(female,"waist")
    belt(source)
    record=source.finish_small()
    emit(FEMALE,"waist",[record],True)
    set_atlas(FEMALE)
    target=Anchored(female,male,surface_pairs(female,male),"waist")
    belt(target)
    _,a,_,morph = target.finish()
    cols = np.column_stack([*a.values(),*(d["POSITION"] for d in morph.values())])
    _,at=np.unique(np.round(cols,6),axis=0,return_index=True)
    p=np.asarray(target.fit_p)[at]
    attrs={**record[1],"POSITION":p.astype(np.float32),"NORMAL":fitted_normals(p,record[2],record[1]["NORMAL"]).astype(np.float32)}
    targets={k:{"POSITION":np.asarray(v)[at].astype(np.float32)} for k,v in target.fit_d.items()
             if np.max(np.abs(np.asarray(v)[at]))>1e-7}
    emit(MALE,"waist",[("waist",attrs,record[2],targets)],True)
    set_atlas(MALE)
    verify(mesh(read(FEMALE,"waist")),mesh(read(MALE,"waist")),"Comms belt")

if __name__ == "__main__":
    main()
