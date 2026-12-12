"""One authoring master for both face rigs' Flight Crew costume.

The reference's light suit, segmented pressure collar, squared harness and
crimson plates are separate equipment items. Geometry and atlas stay shared;
only fitted positions and body slider targets vary.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
import w115_charcoal as rig
import cloaked_operator_female as kit
from cloaked_operator_refit import Anchored, fitted_normals, surface_pairs, verify
from transplant_head import emit, mesh, read

ASSETS=Path(__file__).resolve().parents[1]/'assets'
FEMALE=ASSETS/'flight_crew_female'
MALE=ASSETS/'flight_crew_male'
SHARED=ASSETS/'flight_crew_shared'
PAINT='flight_atlas.png'

def paint():
    bases=[(126,118,125),(107,101,110),(134,125,131),(111,104,111),
           (130,122,129),(113,105,112),(100,89,100),(154,80,92),
           (179,168,172),(59,52,58),(52,45,52),(71,61,72),
           (154,148,153),(126,60,72),(74,65,75),(181,171,171)]
    im=Image.new('RGB',(512,512))
    d=ImageDraw.Draw(im)
    rng=np.random.default_rng(44257)
    def rgb(i,diff=0):
        return tuple(int(v) for v in np.clip(np.array(bases[i])+diff,0,255))
    for i in range(16):
        x=i%4*128;y=i//4*128
        def poly(p,off):
            d.polygon([(x+a,y+b) for a,b in p],fill=rgb(i,off))
        def line(p,off,w=2):
            d.line([(x+a,y+b) for a,b in p],fill=rgb(i,off),width=w)
        def box(a,b,c,e,off):
            d.rectangle((x+a,y+b,x+c,y+e),fill=rgb(i,off))
        for u in range(0,128,8):
            for v in range(0,128,8):
                box(u,v,u+7,v+7,int(rng.integers(-2,3)))
        if i in range(6):
            for v in ((47,74,93) if i>=2 else (69,93)):
                jit=int(rng.integers(-7,7))
                poly([(7,v-3),(44,v+5),(81,v-12+jit),(107,v-2),(76,v+5),(30,v+9)],-9)
                poly([(30,v+9),(76,v+5),(107,v-2),(77,v+10),(52,v+12)],8)
            for u in (8,119) if i>=2 else (25,103):
                line([(u,15),(u+2,62),(u,115)],-13,2)
            if i in (0,1):
                line([(64,5),(63,43),(64,88),(63,124)],-18,3)
                line([(65,21),(65,95)],6,1)
        elif i in (8,12,15):
            line([(7,8),(118,8)],23,7)
            line([(7,118),(120,118)],-37,7)
            if i==8:
                for u in range(4,124,10):
                    box(u,6,u+1,123,-54)
                    box(u+2,10,u+2,115,14)
            elif i==15:
                box(31,29,96,97,-52);box(42,40,85,86,-24)
                line([(46,66),(82,66)],41,4)
        elif i in (9,10,11,14):
            box(8,8,119,119,5)
            if i in (10,11):
                poly([(8,8),(118,8),(113,43),(13,43)],16)
                line([(14,44),(113,44)],-21,4)
                line([(20,47),(20,111),(106,111),(106,48)],8,2)
            if i in (9,14):
                line([(11,11),(11,113),(116,113)],-15,3)
                line([(15,15),(113,15),(113,111)],13,3)
            if i==11:
                poly([(8,79),(31,109),(98,99),(121,76),(113,117),(15,119)],-10)
        elif i in (7,13):
            line([(6,7),(117,7)],13,5)
            if i==13:
                for v in (27,50,74,97):
                    line([(12,v),(115,v-4)],-26,4)
                    line([(12,v-2),(115,v-6)],13,2)
    # Shared builder samples solid hardware bevel colours from these chips.
    for name, value in {'edge':(57,49,56),'bevel':(82,72,82),'plate':(69,61,70),
                        'pouchlight':(79,70,81),'seam':(74,65,73),'dark':(53,46,55)}.items():
        i=rig.SWATCH.index(name)
        x,y=400+(i%4)*28,400+(i//4)*28
        d.rectangle((x-1,y-1,x+1,y+1),fill=value)
    im.save(SHARED/PAINT)

def top(o):
    b=o.b;y,r=b.y,b.raw
    S=rig.smooth
    arms=S(r,50,71); bend=S(r,89,111)*(1-S(r,130,151))
    lower=S(r,136,161)*(1-S(r,182,211))
    ease=.010+.010*arms+.015*bend+.014*lower
    # One joined jacket surface. Separate sleeve/torso cutouts could
    # expose an unpainted strip when the shoulder plate moved inboard.
    sleeve_drop=.119*S(r,56,84)
    kit.cloth_shell(o,(y-.984+sleeve_drop,1.422-y,222-r),ease,0,arm_mapped=True)
    kit.cloth_shell(o,(r-204,223-r,y-.853,abs(b.x)-.213),.024,6,plate_wrap=(204,223))
    # Thin graphite inner collar is visible only with the pressure ring off.
    o._neck_part=True
    kit.ring_piece(o,[(1.390,.006,.063,.064),(1.409,.006,.059,.060),
                      (1.419,.006,.057,.056)],18,9,'torso',False)
    o._neck_part=False
    # Crimson binding down the outer sleeve, kept clear of cuff and shoulder.
    nz=b.normal[:,2]
    kit.cloth_shell(o,(r-77,203-r,y-.875,.25-abs(nz),np.maximum(b.normal[:,0]*np.sign(b.x),b.normal[:,1])-.31),
                    ease+.002,7,plate_wrap=(77,203))
    kit.cloth_shell(o,(y-1.012,1.315-y,60-r,b.normal[:,0]*np.sign(b.x)-.60,.25-abs(nz)),
                    ease+.002,7,plate_wrap=(0,80))

def bottom(o):
    b=o.b;x,y=b.x,b.y
    S=rig.smooth
    pad=.014+.022*S(y,.233,.306)*(1-S(y,.377,.453))+.015*S(y,.448,.513)*(1-S(y,.541,.604))
    cut=(y-.224,1.054-y,.216-abs(x))
    kit.cloth_shell(o,cut,pad,4)
    kit.cloth_shell(o,(*cut, b.normal[:,0]*np.sign(x)-.61,.23-abs(b.normal[:,2])),
                    pad+.0015,7,plate_wrap=(0,110))

def shoulders(o):
    b=o.b;r=b.raw;x,y=b.x,b.y
    # Armour wraps the visible outer deltoid and stays separate from the sleeves.
    cut=(r-54,100-r,b.normal[:,1]+.35,abs(x)-.136,y-1.17)
    # plate_wrap forces a continuous single atlas tile across front/back.
    kit.cloth_shell(o,cut,.021,13,plate_wrap=(54,100))

def harness(o):
    b=o.b;x,y,z=b.x,b.y,b.z
    kit.cloth_shell(o,(y-1.036,1.363-y,.134-abs(x)),.010,9)
    for s in (-1,1):
        # Keep the webbing close to the torso, not hovering over the shoulder ridge.
        cx=.088+.010*np.clip((y-1.23)/.15,0,1)
        kit.cloth_shell(o,(y-1.076,1.393-y,.021-abs(s*x-cx)),.014,9)
        o.panel(rig.octagon(s*.09,1.280,.027,.031,.12),'torso',15,
                rise=.006,wall=.004,gap=.015,bevel=.90,soft=.001)
        o.panel(rig.octagon(s*.065,1.136,.098,.121,.12),'torso',10,
                rise=.009,wall=.006,gap=.014,bevel=.91,soft=.001)
    # The pale stripe is sewn across the curved harness itself.
    for side in (-1,1):
        kit.cloth_shell(o,(y-1.292,1.313-y,.055-abs(x),side*z-.016),.015,12,plate_wrap=(0,45))

def face(o):
    # Elliptical open collar: exposed throat, broad outer rim, dark mounting flange.
    # Each ring uses the same seam topology; fit transformation below follows neck only.
    profiles=[(1.377,.082,.083,9),(1.392,.100,.096,9),(1.403,.112,.101,9),
              (1.414,.117,.100,8),(1.442,.116,.098,8),(1.452,.106,.085,8),
              (1.448,.076,.072,12),(1.404,.066,.069,12),(1.377,.070,.071,9)]
    angles=np.linspace(0,2*np.pi,25)
    o._neck_part=True
    for a,b in zip(profiles,profiles[1:]+profiles[:1]):
        def ring(p):
            h,rx,rz,_=p
            # Tilt down toward front, leaving the lower jaw visible overhead.
            return [(rx*np.sin(t),h-.024*np.cos(t),.005+rz*np.cos(t)) for t in angles]
        kit.strip(o,np.asarray([ring(a),ring(b)]),b[3],'torso',reverse=True)
    o._neck_part=False

def legs(o):
    b=o.b;x,y=b.x,b.y
    for cy in (.798,.728,.508):
        kit.cloth_shell(o,(y-(cy-.015),cy+.016-y,abs(x)-.023,.218-abs(x)),.018,9)
    for s in (-1,1):
        p=rig.octagon(s*.157,.767,.071,.202,.115)
        f=np.c_[p,.132-.37*np.maximum(s*p[:,0]-.143,0)]
        uv=rig.tile_uv(10,(p[:,0]-p[:,0].min())/np.ptp(p[:,0]),(p[:,1].max()-p[:,1])/np.ptp(p[:,1]))
        kit.shallow_plate(o,f,uv,'edge','legs')
        o.panel(rig.octagon(s*.094,.502,.110,.159,.20),'legs',11,
                rise=.023,wall=.012,gap=.016,bevel=.86,soft=.0015,guard=True)

class FlightFit(Anchored):
    def patch(self, xyz, tri, tex, zone='torso', normal_hint=None):
        start=len(self.p)
        super().patch(xyz,tri,tex,zone,normal_hint)
        if not getattr(self,'_neck_part',False):
            return
        # Rigid transform and morph transfer preserve each of the curved ring's
        # panel boundaries; nearby cheek/chin vertices cannot distort the opening.
        p=np.array(xyz)
        def neck_mask(body):
            return (abs(body.x)<.09)&(body.y>1.399)&(body.y<1.495)
        fem=neck_mask(self.b); male=neck_mask(self.male)
        fmean=self.b.p[fem].mean(0); mmean=self.male.p[male].mean(0)
        scale=np.clip(np.ptp(self.male.p[male],axis=0)/np.maximum(np.ptp(self.b.p[fem],axis=0),1e-8),.89,1.14)
        scale[1]=1
        self.fit_p[start:]=(p-fmean)*scale+mmean
        for shapes,body,mask,dst in ((self.b.s,self.b,fem,self.d),(self.male.s,self.male,male,self.fit_d)):
            for k,v in shapes.items():
                delta=np.median(v['POSITION'][mask],axis=0) if k.startswith('Height') else np.zeros(3)
                dst[k][start:]=np.tile(delta,(len(p),1))

def build(female,male,match,slot,make):
    o=FlightFit(female,male,match,slot)
    make(o)
    _,a,tri,morph=o.finish()
    cols=np.column_stack([*a.values(),*(d['POSITION'] for d in morph.values())])
    _,at,inv=np.unique(np.round(cols,6),axis=0,return_index=True,return_inverse=True)
    f={k:v[at].astype(np.float32) for k,v in a.items()}
    faces=inv[tri]
    pos=np.array(o.fit_p)[at]
    m={**f,'POSITION':pos.astype(np.float32),
       'NORMAL':fitted_normals(pos,faces,f['NORMAL']).astype(np.float32)}
    for i,(out,attrib,shapes) in enumerate(((FEMALE,f,{k:v['POSITION'] for k,v in morph.items()}),
                                             (MALE,m,o.fit_d))):
        assert np.all(np.isfinite(attrib['POSITION'])) and len(faces)<2000,slot
        ds={k:{'POSITION':np.array(v)[at]} for k,v in shapes.items() if np.max(abs(np.array(v)[at]))>4e-5}
        emit(out,slot,[(slot,attrib,faces,ds)],atlas=True)
        path=out/(slot+'.gltf')
        d=json.loads(path.read_text())
        d['asset']['generator']='CharStudio Flight Crew fitting master'
        d['images'][0]['uri']='../flight_crew_shared/'+PAINT
        d['textures'][0]['sampler']=0
        d['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
        d['materials'][0]['name']='Flight crew: smoke grey and scarlet workwear'
        d['materials'][0]['doubleSided']=True
        path.write_text(json.dumps(d,separators=(',',':'))+'\n')
    verify(mesh(read(FEMALE,slot)),mesh(read(MALE,slot)),slot)
    print(f'{slot}: {len(faces)} triangles, {len(at)} vertices, shared triangles and UV')

def main():
    for path in (FEMALE,MALE,SHARED):path.mkdir(parents=True,exist_ok=True)
    paint()
    f=rig.Body(mesh(read(ASSETS,'female_body')))
    m=rig.Body(mesh(read(ASSETS,'male_body')))
    match=surface_pairs(f,m)
    parts={'top':top,'bottom':bottom,'face':face,'chest_armor':harness,'shoulders':shoulders,'legs':legs}
    for slot,make in parts.items():build(f,m,match,slot,make)

if __name__=='__main__':
    main()
