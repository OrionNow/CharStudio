"""Independent Field Technician layers, with exactly shared art between both bases."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
import w115_charcoal as rig
from w115_charcoal import Body
import cloaked_operator_female as builder
from cloaked_operator_refit import Anchored, fitted_normals, surface_pairs, verify
from transplant_head import emit, mesh, read

ASSETS=Path(__file__).resolve().parents[1]/'assets'
FEMALE=ASSETS/'field_technician_female'
MALE=ASSETS/'field_technician_male'
PAINT='cloth_atlas.png'
COL=dict(graphite=(53,48,55), dark=(41,37,45), edge=(48,41,49), seam=(45,40,49),
         trim=(72,64,73), slate=(101,93,103), slatehi=(125,114,120), soft=(77,69,77),
         light=(109,99,103), highlight=(129,116,120), steel=(158,145,144),
         burg=(104,59,70), burghi=(124,74,82), burglo=(76,48,59),
         pouch=(56,50,58), pouchlid=(76,64,69), knee=(112,103,109))
TILES=('graphite','graphite','graphite','graphite','graphite','graphite','light','burg','pouch',
       'dark','pouch','knee','soft','burg','slate','graphite')

def paint(out):
    dimg=Image.new('RGB',(512,512));d=ImageDraw.Draw(dimg);rng=np.random.default_rng(724083)
    for i,tag in enumerate(TILES):
        x,y=i%4*128,i//4*128; base=np.array(COL[tag])
        for a in range(0,128,8):
            for b in range(0,128,8):
                n=int(rng.integers(-1,2))
                d.rectangle((x+a,y+b,x+a+7,y+b+7),fill=tuple(map(int,base+n)))
        def p(points,c):d.polygon([(x+a,y+b) for a,b in points],fill=COL[c])
        def l(points,c,w=2):d.line([(x+a,y+b) for a,b in points],fill=COL[c],width=w,joint='curve')
        def r(a,b,c,t,k):d.rectangle((x+a,y+b,x+c,y+t),fill=COL[k])
        if i in (0,1):
            p([(0,0),(127,0),(127,33),(91,28),(64,26),(33,28),(0,33)],'slate')
            p([(0,0),(127,0),(127,12),(92,13),(63,6),(32,13),(0,12)],'slatehi')
            p([(0,25),(32,22),(64,19),(96,22),(127,25),(127,34),(96,31),(64,28),(32,31),(0,34)],'burg')
            l([(4,43),(32,35),(64,31),(95,35),(123,43)],'seam')
            r(0,117,127,127,'dark')
            if i==0:
                l([(64,38),(64,118)],'burg',4)
                l([(66,36),(66,117)],'dark',2)
                l([(62,40),(62,119)],'trim',1)
            else:
                p([(0,79),(31,81),(60,89),(90,80),(127,74),(127,89),(71,103),(39,91),(0,94)],'dark')
                l([(27,61),(42,74),(61,75),(82,68),(106,70)],'seam',2)
        elif i in (2,3,4,5):
            for k,w in enumerate((15,49,84,110)):
                shift=int(rng.integers(-8,8))
                p([(0,w),(23,w-3),(47,w+shift),(69,w+6),(95,w-5),(127,w-3),
                   (127,w+7),(95,w+4),(49,w+13+shift),(18,w+6),(0,w+9)],'dark' if k%2 else 'edge')
                if k%2==0:l([(5,w-1),(23,w-4),(47,w+shift)],'trim',1)
            if i in (2,3):l([(14,3),(19,29),(17,76),(14,123)],'seam',2)
            else:l([(32,2),(46,26),(37,38),(29,59)],'seam',2)
        elif i==6:
            p([(0,15),(44,11),(80,18),(127,14),(127,41),(76,44),(36,32),(0,42)],'highlight')
            p([(0,79),(38,75),(77,86),(127,77),(127,96),(84,103),(37,93),(0,98)],'soft')
            l([(0,111),(27,109),(69,116),(127,109)],'trim',4)
        elif i==7:
            r(4,4,124,124,'burglo');r(12,12,116,115,'burg')
            l([(13,114),(13,13),(114,13)],'burghi',2)
            r(57,31,69,96,'highlight');r(33,56,94,69,'highlight')
        elif i in (8,10):
            p([(0,8),(127,8),(127,34),(97,38),(26,39),(0,32)],'pouchlid')
            l([(0,37),(26,46),(99,46),(127,37)],'burg' if i==10 else 'edge',4)
            l([(11,44),(12,105),(116,105),(117,44)],'trim',2)
            r(52,42,69,61,'dark');r(56,46,65,54,'soft')
            if i==10:
                l([(11,16),(33,14),(94,14),(116,16)],'trim',3)
                l([(19,91),(30,96),(103,96),(114,90)],'soft',2)
                r(58,47,63,52,'light')
        elif i==11:
            p([(8,11),(116,11),(118,77),(101,109),(25,110),(9,87)],'knee')
            p([(9,12),(116,10),(108,30),(21,33)],'light')
            l([(11,45),(26,110),(102,107)],'trim',4)
            l([(28,32),(101,31)],'highlight',1)
        elif i==13:
            r(0,0,127,127,'burglo');r(33,0,94,127,'burg')
            r(57,0,87,127,'steel')
        elif i==12:
            r(6,6,121,117,'edge');r(11,14,115,109,'slate')
            for xx in (17,102):r(xx,21,xx+8,98,'dark')
            l([(32,35),(90,35)],'steel',6)
            l([(34,61),(77,61)],'trim',6)
        elif i==14:
            r(0,0,127,127,'burg')
        elif i==15:
            for j,c in enumerate(rig.SWATCH):
                sw={'pouch':'pouch','pouchlight':'light','cloth':'light','strap':'dark',
                    'bevel':'trim','edge':'edge','steel':'steel','plate':'knee',
                    'highlight':'highlight','dark':'dark','seam':'seam','trim':'trim',
                    'sole':'dark','suit':'graphite'}[c]
                a,b=16+j%4*28,16+j//4*28;r(a-6,b-6,a+6,b+6,sw)
    dimg.save(out/PAINT,optimize=True)

def jacket(o):
    b=o.b;x,y,z=b.x,b.y,b.z;r=b.raw;S=rig.smooth
    arms=S(r,49,76)
    fold1=S(r,76,91)*(1-S(r,95,104))
    fold2=S(r,99,110)*(1-S(r,112,125))
    # Soft tailored jacket: more room at the zipper and under the bust,
    # reduced flare at the sleeve cuffs and carefully overlapped layering.
    central=(1-S(abs(x),.058,.133))*S(z,.012,.101)
    chest=S(y,1.082,1.155)*(1-S(y,1.240,1.311))
    ease=.020+.004*arms+.007*fold1+.008*fold2+.010*central*chest
    # Shallow, narrow V, continuous standing collar elsewhere.
    entry=abs(x)-np.clip((y-1.279)*.55,0,.073)
    entry=np.maximum(entry,.024-z)
    builder.cloth_shell(o,(np.maximum(y-1.004,(arms-.46)*.3),1.402-y,139-r,entry),ease,0,arm_mapped=True)
    builder.cloth_shell(o,(r-123,144-r,abs(x)-.210),.032,tile=6,plate_wrap=(123,144))
    th=np.linspace(-2.54,2.54,13)
    rows=[]
    for i,(yy,zc,rx,rz) in enumerate([(1.379,.012,.069,.070),(1.408,.012,.068,.064),(1.430,.012,.067,.062)]):
        # Collar stands tallest at back; curls outward just off the front opening.
        rows.append([(rx*np.sin(a),yy-(.040*abs(np.sin(a/2))**3),zc-rz*np.cos(a)) for a in th])
    builder.strip(o,np.asarray(rows),9,'torso',reverse=True)
    # Chest pockets are sewn on (detachable external thigh packs are Legs).
    for s in (-1,1):
        o.panel(rig.octagon(s*.075,1.211,.082,.091,.12,lean=s*.009),'torso',
                8,rise=.006,wall=.004,gap=.029,bevel=.92,soft=.001,guard=False)
    o.panel(rig.octagon(.076,1.267,.056,.016,.10),'torso',12,rise=.005,wall=.004,gap=.032,bevel=.92,soft=.001)
    # Sleeve patches reuse a tightly surface-anchored arm mapping.
    from comms_operator_cloth import add_sleeve_badge
    for side in (-1,1):
        before=len(o.p)
        add_sleeve_badge(o,side)
        # This jacket has extra ease over the proven Comms badge anchor.
        # Move only the badge out and slightly down so the applique clears folds.
        for i in range(before,len(o.p)):
            o.p[i][0]+=side*.013
            o.fit_p[i][0]+=side*.014


def pants(o):
    b=o.b;x,y,z=b.x,b.y,b.z;S=rig.smooth
    calves=S(y,.194,.264)*(1-S(y,.358,.449))
    knee=S(y,.422,.473)*(1-S(y,.564,.607))
    upper=S(y,.59,.683)*(1-S(y,.78,.91))
    ease=.017+.021*calves+.009*knee+.008*upper
    builder.cloth_shell(o,(y-.188,1.042-y,.206-abs(x)),ease,tile=4)
    # Left thigh strap is assigned to Bottom, not part of the detachable cases.
    # Its long silver strip lies medial to the wearer's left-side electronics case.
    o.panel(rig.octagon(.080,.853,.021,.181,.12,lean=.036),'legs',13,
            rise=.003,wall=.001,gap=.027,bevel=.9,soft=.001)
    builder.cloth_shell(o,(y-.657,.676-y,x-.055,.205-x),ease+.003,tile=14)

def side_utility_case(o,s):
    # Same parts repurposed in exact mirror so both outer thigh views match.
    yz=rig.octagon(.094,.737,.111,.212,.092,lean=-.001)
    front=np.c_[s*(.190-.58*(yz[:,0]-.094)),yz[:,1],yz[:,0]+.012]
    u=(yz[:,0]-yz[:,0].min())/np.ptp(yz[:,0]);v=(yz[:,1].max()-yz[:,1])/np.ptp(yz[:,1])
    inset=front.mean(0)+(front-front.mean(0))*.93
    back=front.copy();back[:,0]-=s*.050;back[:,2]-=.023
    o.patch(inset,rig.fan(len(front)),rig.tile_uv(10,u,v),'legs',(s,0,0))
    for j in range(len(front)):
        k=(j+1)%len(front)
        # Both bevel and volume run to the outside of the reference trouser silhouette.
        for pp,qq,pig in [(front,inset,'pouchlight'),(front,back,'pouch')]:
            orient=(pp[[j,k]].mean(0)-front.mean(0));orient[0]=.1*s if pig=='pouchlight' else 0
            o.patch(np.asarray((pp[j],pp[k],qq[j],qq[k])),[(0,1,2),(1,3,2)],pig,'legs',orient)

def legs(o):
    b=o.b;x,y=b.x,b.y
    builder.cloth_shell(o,(y-.469,.537-y,abs(x)-.025,.188-abs(x)),.033,tile=9)
    for s in (-1,1):
        o.panel(rig.octagon(s*.092,.511,.113,.160,.17),'legs',11,rise=.023,wall=.014,
                gap=.034,bevel=.83,soft=.0010,guard=True)
        side_utility_case(o,s)

PARTS={'top':jacket,'bottom':pants,'legs':legs}

def build_pair(female_ground,male_ground,paired,slot,make):
    obj=Anchored(female_ground,male_ground,paired,slot)
    # Preserve pre-existing swatch locations for the shared atlas.
    make(obj)
    _,a,tri,morph=obj.finish()
    cols=np.column_stack([*a.values(),*(d['POSITION'] for d in morph.values())])
    _,at,inv=np.unique(np.round(cols,6),axis=0,return_index=True,return_inverse=True)
    original = {k:v[at].astype(np.float32) for k,v in a.items()}
    faces = inv[tri]
    assert len(faces)<900,slot
    fp={k:{'POSITION':v['POSITION'][at]} for k,v in morph.items() if np.max(abs(v['POSITION'][at]))>4e-5}
    p=np.asarray(obj.fit_p)[at]
    male={**original,'POSITION':p.astype(np.float32),
          'NORMAL':fitted_normals(p,faces,original['NORMAL']).astype(np.float32)}
    mp={k:{'POSITION':np.asarray(v)[at]} for k,v in obj.fit_d.items() if np.max(abs(np.asarray(v)[at]))>4e-5}
    for out,attr,shapes in ((FEMALE,original,fp),(MALE,male,mp)):
        emit(out,slot,[(slot,attr,faces,shapes)],atlas=True)
        path=out/(slot+'.gltf')
        d=json.loads(path.read_text())
        d['asset']['generator']='CharStudio Field Technician fitted garment master'
        d['images'][0]['uri']=PAINT if out==FEMALE else '../field_technician_female/'+PAINT
        d['textures'][0]['sampler']=0
        d['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
        d['materials'][0]['name']='Field Technician: graphite twill and muted burgundy'
        d['materials'][0]['doubleSided']=slot in ('top',)
        path.write_text(json.dumps(d,separators=(',',':'))+'\n')
    verify(mesh(read(FEMALE,slot)),mesh(read(MALE,slot)),slot)
    print(f'{slot}: {len(original["POSITION"])} vertices, {len(faces)} triangles; {len(fp)} female and {len(mp)} male fit targets')


def main():
    FEMALE.mkdir(parents=True,exist_ok=True)
    MALE.mkdir(parents=True,exist_ok=True)
    paint(FEMALE)
    f=Body(mesh(read(ASSETS,'female_body')))
    m=Body(mesh(read(ASSETS,'male_body')))
    pairs=surface_pairs(f,m)
    for slot,make in PARTS.items():
        build_pair(f,m,pairs,slot,make)

if __name__=='__main__':
    main()
