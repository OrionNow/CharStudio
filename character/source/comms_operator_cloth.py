"""Rebuild the Comms Operator shirt, cargo pants and leg kit from one master.

Only garment fit changes between bases: vertex order, indices, UV charts, and
the painted diffuse atlas are checked byte-for-byte against each other.
"""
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
FEMALE=ASSETS/'comms_operator_female'
MALE=ASSETS/'comms_operator_male'
PAINT='cloth_atlas.png'
COL=dict(graphite=(56,50,58),dark=(38,34,41),seam=(46,40,48),trim=(77,69,77),
         slate=(99,92,104),slatelo=(79,73,85),slatehi=(115,107,119),
         sleeve=(86,80,92),sleevedark=(75,68,81),sleevelight=(97,89,102),
         cuff=(103,94,104),plate=(65,58,69),edge=(40,35,43),bevel=(78,70,80),
         stitch=(110,95,105),steel=(119,102,103),dullsteel=(88,79,84),
         burgundy=(116,62,71),burglo=(88,51,61),burghi=(154,100,109),
         pouch=(53,46,55),pouchlid=(70,59,66),strap=(48,40,48))
CLOTH_TILES=('graphite','graphite','sleeve','sleeve','slate','slate','cuff',
             'burgundy','sleevedark','strap','pouch','plate','dark','slatelo','edge','steel')

def paint(out):
    atlas=Image.new('RGB',(512,512))
    d=ImageDraw.Draw(atlas)
    rng=np.random.default_rng(3982)
    def tile(i):
        x,y=i%4*128,i//4*128
        base=np.asarray(COL[CLOTH_TILES[i]])
        # Low-frequency pixel clusters only; shading stays mostly on facets.
        for a in range(0,128,8):
            for b in range(0,128,8):
                tone=2*((a//8+b//8)%2)-1+int(rng.integers(-1,2))
                d.rectangle((x+a,y+b,x+a+7,y+b+7),fill=tuple(map(int,base+tone)))
        def p(points,col):d.polygon([(x+a,y+b) for a,b in points],fill=COL[col])
        def l(points,col,w=2):d.line([(x+a,y+b) for a,b in points],fill=COL[col],width=w,joint='curve')
        def r(a,b,c,e,col):d.rectangle((x+a,y+b,x+c,y+e),fill=COL[col])
        def dot(a,b,rr,col):d.ellipse((x+a-rr,y+b-rr,x+a+rr,y+b+rr),fill=COL[col])
        return p,l,r,dot
    for i in range(16):
        p,l,r,o=tile(i)
        if i in (0,1):
            # Tall closed shirt: broad dark center, subtle oxblood closure
            # and fitted seam angles, no painted-over external plate.
            p([(0,22),(21,11),(31,82),(25,127),(0,127)],'dark')
            p([(127,22),(106,11),(96,82),(102,127),(127,127)],'dark')
            l([(12,18),(34,30),(64,35),(93,30),(115,18)],'seam',3)
            l([(62,7),(62,119),(57,127)],'dark',4)
            if i==0:
                l([(64,8),(64,112),(59,124)],'burglo',3)
                l([(65,15),(65,103)],'seam',1)
                for y in (22,60,99):o(65,y,1,'burgundy')
                l([(13,48),(27,56),(31,88),(29,106)],'trim',1)
                l([(114,48),(100,56),(96,88),(98,106)],'trim',1)
            else:
                l([(22,70),(41,79),(62,77),(89,79),(106,70)],'seam',2)
            r(0,117,127,127,'dark')
        elif i in (2,3):
            p([(0,24),(32,17),(56,25),(94,17),(127,20),(127,30),(70,44),(0,34)],'sleevedark')
            p([(0,49),(23,42),(57,51),(101,40),(127,45),(127,59),(106,55),(69,69),(0,64)],'sleevelight')
            p([(0,72),(42,82),(60,72),(91,84),(127,74),(127,89),(39,96),(0,90)],'sleevedark')
            p([(0,114),(31,102),(76,105),(127,98),(127,106),(74,115),(0,121)],'sleevelight')
            l([(11,5),(14,35),(10,70),(13,112)],'seam',2)
            l([(107,3),(104,40),(111,78),(108,121)],'trim',2)
        elif i in (4,5):
            l([(61,1),(62,24),(63,41),(61,50)],'slatelo',2)
            l([(64,3),(65,27),(66,42)],'slatehi',1)
            for sign in (False,True):
                mir=lambda pts:[(127-x,y) if sign else (x,y) for x,y in pts]
                p(mir([(0,8),(18,15),(22,31),(15,52),(0,66)]),'slatelo')
                p(mir([(6,75),(27,72),(51,82),(29,83),(12,80)]),'slatelo')
                p(mir([(4,99),(31,85),(56,93),(35,99),(27,105),(10,107)]),'slatehi')
                p(mir([(0,115),(26,109),(52,116),(45,122),(6,125)]),'slatelo')
                l(mir([(7,15),(15,32),(18,45),(14,65)]),'seam',1)
        elif i==6:
            p([(0,24),(40,20),(68,26),(103,19),(127,27),(127,44),(91,43),(57,49),(0,44)],'sleevelight')
            p([(0,78),(34,74),(64,84),(100,72),(127,77),(127,93),(94,93),(55,106),(0,99)],'sleevedark')
            l([(0,99),(39,99),(64,104),(95,96),(127,97)],'trim',3)
        elif i==7:
            r(0,0,127,127,'burglo');r(7,8,120,118,'burgundy')
            l([(8,8),(118,8),(118,116)],'burghi',3)
            # Restrained fictional compass glyph, painted on the small patch.
            p([(62,31),(68,55),(92,57),(72,68),(76,91),(62,76),(45,90),(50,69),(31,58),(55,55)],'burghi')
            for x in (12,113):
                for y in (14,111):o(x,y,2,'stitch')
        elif i==9:
            r(0,0,127,9,'edge');r(0,119,127,127,'edge')
            l([(0,13),(127,13)],'bevel',3);l([(0,113),(127,113)],'bevel',2)
        elif i in (10,13):
            p([(4,7),(121,7),(118,42),(96,51),(25,49),(6,43)],'pouchlid' if i==10 else 'slatehi')
            l([(5,43),(25,50),(96,51),(119,42)],'edge',3)
            l([(12,51),(14,110),(112,110),(113,49)],'trim',2)
            r(56,42,70,48,'edge');r(60,46,66,52,'steel')
            for x in (11,116):
                for y in (12,107):o(x,y,2,'stitch')
        elif i==11:
            p([(11,15),(116,15),(116,84),(103,112),(30,113),(11,88)],'plate')
            p([(11,15),(116,15),(109,32),(23,35)],'bevel')
            p([(21,38),(32,93),(102,96),(103,38)],'plate')
            l([(12,37),(26,100),(36,113),(103,112)],'edge',4)
            l([(24,36),(103,37)],'trim',2)
            for x in (27,100):
                for y in (34,98):o(x,y,2,'steel')
        elif i==15:
            r(5,7,122,120,'dullsteel');r(13,17,114,109,'edge')
            l([(13,18),(112,19),(112,108)],'steel',4)
    atlas.save(out/PAINT,optimize=True)

def add_sleeve_badge(o, sign, gap=.026):
    # Take the outer surface at each point of the patch in the side
    # plane so the cloth follows arm thickness and both idle shoulder cuts.
    b=o.b; P=b.p; C=b.t; y=b.y; x=b.x
    mean=P[C].mean(axis=1)
    faces=C[(mean[:,0]*sign>.119)&(mean[:,0]*sign<.259)&(mean[:,1]>1.19)]
    yz=P[faces][:,:,[2,1]]
    a=np.transpose(yz[:,1:]-yz[:,:1],(0,2,1))
    ok=np.abs(np.linalg.det(a))>1e-10
    yz,yfaces,a=yz[ok],faces[ok],np.linalg.inv(a[ok])
    points=np.array([(-.031,1.252),(.025,1.247),(.030,1.300),(-.023,1.306),(-.035,1.287)])
    tri=[]; anchors=[]
    for q in points:
        W=np.einsum('nij,nj->ni',a,q-yz[:,0])
        W=np.c_[1-W.sum(axis=1),W]
        depth=(P[yfaces,0]*W).sum(axis=1)*sign
        good=np.where(W.min(1)>-.0001)[0]
        if len(good):
            i=good[depth[good].argmax()];w=W[i]
        else:
            safe=np.maximum(W,0);safe/=np.maximum(1e-9,safe.sum(1,keepdims=True))
            closest=np.einsum('ni,nic->nc',safe,yz)
            # Favor the outside surface if the little plate overhangs its edge.
            i=(((closest-q)**2).sum(1)-.00005*depth.clip(0,.35)).argmin();w=safe[i]
        anchors.append(w);tri.append(yfaces[i])
    src=np.asarray(tri);w=np.asarray(anchors)
    p=np.c_[np.einsum('ni,ni->n',w,P[src,0])+sign*gap,points[:,1],points[:,0]]
    n=np.cross(p[1]-p[0],p[2]-p[0]);idx=rig.fan(len(p))
    if n[0]*sign<0:idx=np.asarray(idx)[:,::-1]
    o.append(p,rig.tile_uv(7,(points[:,0]+.036)/.067,(1.31-points[:,1])/.065),idx,src,w,np.zeros(len(p)))

def shirt(o):
    b=o.b;r=b.raw;x,y,z=b.x,b.y,b.z;S=rig.smooth
    arms=S(r,49,76)
    # The master is cut to the shared underlayer's black field collar,
    # narrow waist, geometric charcoal sleeves and thick fold over each elbow.
    fold1=S(r,80,105)*(1-S(r,107,119))
    fold2=S(r,108,125)*(1-S(r,127,142))
    pad=.012+.010*arms+.007*fold1+.005*fold2
    builder.cloth_shell(o,(np.maximum(y-.985,(arms-.46)*.32),1.432-y,143-r),pad,0,arm_mapped=True)
    builder.cloth_shell(o,(r-124,148-r,abs(x)-.214),.027,tile=6,plate_wrap=(124,148))
    th=np.linspace(-2.945,2.945,13)
    rows=[]
    for i,(yy,zc,rx,rz) in enumerate([(1.365,.010,.100,.089),(1.403,.012,.084,.075),(1.426,.012,.068,.069),(1.443,.011,.061,.064)]):
        rows.append([(rx*np.sin(a),yy- (.014*abs(np.sin(a/2)) if i else 0),zc-rz*np.cos(a)) for a in th])
    builder.strip(o,np.array(rows),1,'torso',reverse=True)
    for s in (-1,1):add_sleeve_badge(o,s,.035)

def pants(o):
    b=o.b;x,y,z=b.x,b.y,b.z;S=rig.smooth
    calves=(S(y,.216,.276)*(1-S(y,.376,.450)))
    calf_fold=(S(y,.231,.262)*(1-S(y,.286,.316)))
    upper_fall=S(y,.562,.632)*(1-S(y,.777,.855))
    knee=S(y,.427,.471)*(1-S(y,.546,.602))
    knee_fold=S(y,.400,.436)*(1-S(y,.455,.477))
    ease=.014+.018*calves+.009*calf_fold+.010*upper_fall+.011*knee+.009*knee_fold
    builder.cloth_shell(o,(y-.217,1.052-y,.207-abs(x)),ease,tile=4)
    # One low-profile sewn charcoal slate pocket on the wearer's left only.
    o.panel(rig.octagon(.151,.744,.078,.133,.13),'legs',13,rise=.014,wall=.008,gap=.016,bevel=.84,soft=.001,guard=True)

def thigh_case(o):
    # Big loose rectangular electronics case on the wearer's right. The board
    # is deliberately not a weapon/accessory and has a rounded fold-over lid.
    cx,cy=-.176,.794
    base=rig.octagon(cx,cy,.081,.155,.12)
    xy=base
    front=np.c_[xy,.138+(.58*np.clip(xy[:,0]-cx,-.06,.06))]  # face cants around the outer thigh
    u=(xy[:,0]-xy[:,0].min())/np.ptp(xy[:,0]);v=(xy[:,1].max()-xy[:,1])/np.ptp(xy[:,1])
    builder.shallow_plate(o,front,rig.tile_uv(10,u,v),'edge','legs')
    # Profile thickness visible at the side, with tiny hardware in the atlas.
    outer=front.copy()
    strap=outer.copy();strap[:,:2]=(front[:,:2]-front[:,:2].mean(0))*1.025+front[:,:2].mean(0);strap[:,2]-=.041
    for j in range(len(outer)):
        k=(j+1)%len(outer)
        q=np.array([outer[j],outer[k],strap[j],strap[k]])
        cc=q.mean(0)-outer.mean(0);cc[2]=0
        o.patch(q,[(0,2,1),(1,2,3)],'edge','legs',cc)

def legs(o):
    b=o.b;x,y,z=b.x,b.y,b.z
    # Both thigh bands live on the same right leg; left cargo is sewn to pants.
    for yy in (.823,.754):
        builder.cloth_shell(o,(y-(yy-.012),yy+.013-y,-x-.033,.218+x),.018,tile=9)
        o.panel(rig.octagon(-.098,yy,.027,.031,.17),'legs',15,rise=.012,wall=.006,gap=.018,bevel=.78,soft=.001)
    thigh_case(o)
    # Paired faceted knee plates cover only the visible front silhouette.
    # Calf folds and the dark rear attachment straps stay separate.
    builder.cloth_shell(o,(y-.466,.529-y,abs(x)-.026,.183-abs(x)),.017,tile=9)
    for s in (-1,1):
        pts=rig.octagon(s*.094,.505,.112,.156,.19)
        o.panel(pts,'legs',11,rise=.023,wall=.012,gap=.018,bevel=.81,soft=.0015,guard=True)

PARTS={'top':shirt,'bottom':pants,'legs':legs}

def build_pair(female_ground,male_ground,paired,slot,make):
    obj=Anchored(female_ground,male_ground,paired,slot)
    # Comms source is the only palette customized here. Preserve pre-existing
    # builder swatch locations so one atlas can be shared by both body fits.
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
        d['asset']['generator']='CharStudio Comms Operator fitted garment master'
        d['images'][0]['uri']=PAINT if out==FEMALE else '../comms_operator_female/'+PAINT
        d['textures'][0]['sampler']=0
        d['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
        d['materials'][0]['name']='Comms: hand-painted charcoal and dusty slate'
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
