"""Single Red-Lens Armor garment master with two body-specific fits."""
import json
import numpy as np
from PIL import Image, ImageDraw
import cloaked_operator_female as cf
from cloaked_operator_refit import Anchored, fitted_normals, surface_pairs, verify
from field_technician_cloth import side_utility_case
from transplant_head import emit, mesh, read
from w115_charcoal import Body
from pathlib import Path

ASSETS=Path(__file__).resolve().parents[1]/'assets'
SHARED=ASSETS/'red_lens_armor_shared'
FEMALE,MALE=[ASSETS/('red_lens_armor_'+s) for s in ('female','male')]
rig=cf.rig

def paint():
    palette=['#34333b','#302f37','#37343b','#302e36','#303037','#2c2d34',
             '#654050','#50313d','#565969','#4b4d5a','#3c3a46','#535463',
             '#484752','#35353b','#382832','#8a767b']
    im=Image.new('RGB',(512,512)); d=ImageDraw.Draw(im)
    rng=np.random.default_rng(16)
    for t,col in enumerate(palette):
        ox,oy=t%4*128,t//4*128
        rgb=np.array([int(col[1+i:3+i],16) for i in (0,2,4)])
        def rect(x,y,x1,y1,c):d.rectangle((ox+x,oy+y,ox+x1,oy+y1),fill=c)
        def line(co,c,w=1):d.line([(ox+x,oy+y) for x,y in co],fill=c,width=w)
        for y in range(0,128,4):
            for x in range(0,128,4):
                rect(x,y,x+3,y+3,tuple((rgb+int(rng.integers(-2,3))).tolist()))
        if t<6:
            if t in (2,3):
                for y in (15,29,45,61,75,118):
                    line([(0,y),(48,y-2),(102,y),(127,y)],'#29262c',2)
                    line([(0,y+2),(48,y),(102,y+2),(127,y+2)],'#3c3940')
            else:
                for x in (49,79):
                    line([(x,0),(x,34),(x+9,58),(x+9,110),(x+5,127)],'#523d4c',1)
                line([(0,94),(40,95),(88,95),(126,94)],'#26262c',2)
        if t in (6,7,8,11,12):
            light=tuple((rgb+22).tolist()); dark=tuple((rgb-15).tolist())
            line([(12,38),(29,16),(94,16),(116,35)],light,3)
            line([(12,83),(29,111),(95,111),(116,86)],dark,4)
            for x in (25,102):
                for y in (34,95):
                    rect(x,y,x+4,y+4,'#2e2e38')
                    rect(x,y,x+2,y+1,'#95909c')
            if t in (8,11):line([(25,70),(51,60),(81,60),(103,69)],dark,2)
        if t==10:
            line([(4,40),(19,33),(110,33),(124,42)],'#77717d',3)
            line([(6,60),(18,66),(108,66),(121,58)],'#292731',4)
            rect(58,52,69,70,'#77717d');rect(61,55,66,66,'#2c2932')
    # Preserve the small shared neutral chips used by chamfers and pouch walls.
    swatches=['#3b3940','#25252b','#5c4952','#55505c','#626273','#8d8792','#535361',
              '#383842','#34333d','#aaa0a9','#48434e','#232229','#383641','#5a535f']
    for i,c in enumerate(swatches):
        x,y=400+i%4*28,400+i//4*28
        d.rectangle((x-3,y-3,x+3,y+3),fill=c)
    im.save(SHARED/'cloth_atlas.png',optimize=True)

def top(o):
    b=o.b; S=rig.smooth; raw=b.raw
    arm=S(raw,44,73)
    cf.cloth_shell(o,(np.maximum(b.y-.988,(arm-.45)*.29),1.423-b.y,207-raw),
                   .009+.004*arm,0,arm_mapped=True)
    # Body-derived collar backing seals the side of the neck on both head fits.
    # The short front depth cut avoids covering the jaw.
    cf.cloth_shell(o,(b.y-1.381,1.449-b.y,.122-abs(b.x),.077+np.clip((1.441-b.y)*2.9,0,.038)-b.z),
                   .013+.023*rig.smooth(abs(b.x),.052,.097),13)
    seam=len(o.p)
    cf.ring_piece(o,[(1.374,.014,.098,.081),(1.401,.014,.072,.070),
                     (1.421,.013,.065,.066),(1.445,.013,.060,.061)],
                   12,13,'torso',False)
    for i in range(seam,len(o.p)):
        x,y,z=o.p[i]
        flare=1.-rig.smooth(y,1.396,1.445)
        o.fit_p[i][0] += .025*flare*np.clip(x/.070,-1,1)
        o.fit_p[i][1] += .021*flare
        o.fit_p[i][2] += .013*flare*np.clip((z-.014)/.061,-1,1)

def bottom(o):
    b=o.b
    cf.cloth_shell(o,(b.y-.174,1.014-b.y,.222-abs(b.x)),.010,4)

def chest(o):
    b=o.b;x,y=b.x,b.y
    cf.cloth_shell(o,(y-1.02,1.36-y,.159-abs(x)),.022,9)
    for sign in (-1,1):
        outline=np.array([[0,1.306],[.032,1.325],[.113,1.308],[.141,1.274],
                          [.119,1.199],[.036,1.170],[.014,1.192]]) * [sign,1]
        o.panel(outline,'torso',8,rise=.036,wall=.009,gap=.031,bevel=.79,soft=.002,breastplate=False)
        for yy,xx in [(1.153,.077),(1.108,.071),(1.063,.068)]:
            o.panel(rig.octagon(sign*xx,yy,.132,.045,.20,lean=sign*.010),'torso',11,
                    rise=.016,wall=.009,gap=.038,bevel=.83,soft=.003)
        cf.torso_panel(o,sign*.082,1.337,.045,.086,12,.025,.013,'shoulder')
        cf.torso_panel(o,sign*.087,1.331,.052,.093,12,.024,.013,'shoulder',True)
    for yy,w,h in [(1.279,.248,.133),(1.167,.223,.089),(1.101,.193,.049)]:
        o.panel(rig.octagon(0,yy,w,h,.24),'torso',8,back=True,rise=.027,wall=.014,
                gap=.031,bevel=.79,soft=.004)
    cf.torso_panel(o,0,1.240,.034,.130,12,.050,.006,'torso',True)

def shoulders(o):
    b=o.b;X=abs(b.x);r=b.raw
    for lo,hi,pad,tile in [(48,82,.041,8),(64,87,.044,6),(80,94,.036,7)]:
        # Push out the shield-like cap without moving its torso seam.
        start=len(o.p)
        cf.cloth_shell(o,(r-lo,hi-r,X-.143,np.maximum(b.y-1.222,X-.213)),pad,
                       tile,plate_wrap=(lo,hi))
        for i in range(start,len(o.p)):
            x=o.p[i][0]
            extra=np.sign(x)*.019*rig.smooth(abs(x),.170,.241)
            o.p[i][0]+=extra
            o.fit_p[i][0]+=extra

def arms(o):
    b=o.b;X=abs(b.x);r=b.raw
    for lo,hi,pad,tile in [(149,198,.025,8),(149,166,.032,6),(187,201,.029,7)]:
        cf.cloth_shell(o,(r-lo,hi-r,X-.201),pad,tile,plate_wrap=(lo,hi))

def legs(o):
    b=o.b;y=b.y;X=abs(b.x)
    for center in (.810,.751):
        cf.cloth_shell(o,(y-center+.013,center+.014-y,X-.018,.222-X),.023,9)
    cf.cloth_shell(o,(y-.409,.479-y,X-.032,.212-X),.026,14)
    # Reserve the added volume for outer mid-calf, fading near both cuffs.
    calf_window=rig.smooth(y,.225,.284)*(1-rig.smooth(y,.326,.384))
    outer=rig.smooth(X,.092,.139)
    cf.cloth_shell(o,(y-.201,.386-y,X-.024,.207-X),.019+.018*calf_window*outer,9)
    cf.cloth_shell(o,(y-.249,.278-y,X-.024,.207-X),.025,12)
    for s in (-1,1):
        side_utility_case(o,s)
        o.panel(rig.octagon(s*.087,.466,.104,.103,.24),'legs',7,rise=.021,wall=.009,
                gap=.031,bevel=.81,soft=.001,guard=True)
        o.panel(rig.octagon(s*.089,.325,.093,.158,.24,lean=s*.008),'legs',9,
                back=True,rise=.011,wall=.007,gap=.026,bevel=.76,soft=.002)
        o.panel(rig.octagon(s*.091,.305,.094,.227,.23,lean=s*.005),'legs',11,
                rise=.024,wall=.012,gap=.026,bevel=.77,soft=.003,guard=True)

def build_pair(f,m,pairs,key,make):
    a=Anchored(f,m,pairs,key); make(a)
    _,attrs,tri,morph=a.finish()
    fields=np.column_stack([*attrs.values(),*(v['POSITION'] for v in morph.values())])
    _,ids,idx=np.unique(np.round(fields,6),axis=0,return_index=True,return_inverse=True)
    faces=idx[tri]
    female={k:v[ids] for k,v in attrs.items()}
    p=np.asarray(a.fit_p)[ids]
    male={**female,'POSITION':p,'NORMAL':fitted_normals(p,faces,female['NORMAL'])}
    for dest,base,shapes in ((FEMALE,female,{k:v['POSITION'] for k,v in morph.items()}),
                             (MALE,male,a.fit_d)):
        ts={k:{'POSITION':q} for k,v in shapes.items() if np.max(abs(q:=np.asarray(v)[ids]))>4e-5}
        emit(dest,key,[(key,base,faces,ts)],True)
        path=dest/(key+'.gltf'); d=json.loads(path.read_text())
        d['asset']['generator']='CharStudio Red-Lens Armor shared garment master'
        d['images'][0]['uri']='../red_lens_armor_shared/cloth_atlas.png'
        d['textures'][0]['sampler']=0
        d['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
        d['materials'][0]['name']='Red-Lens Armor: warm graphite, blued slate and oxblood'
        d['materials'][0]['doubleSided']=key in ('top','shoulders','arms')
        path.write_text(json.dumps(d,separators=(',',':'))+'\n')
    verify(mesh(read(FEMALE,key)),mesh(read(MALE,key)),key)
    print(key,len(faces),'shared triangles',flush=True)

def main():
    for dest in (FEMALE,MALE,SHARED):dest.mkdir(parents=True,exist_ok=True)
    paint()
    f,m=[Body(mesh(read(ASSETS,s+'_body'))) for s in ('female','male')]
    pairs=surface_pairs(f,m)
    for key,make in [('top',top),('bottom',bottom),('chest_armor',chest),('shoulders',shoulders),('arms',arms),('legs',legs)]:
        build_pair(f,m,pairs,key,make)

if __name__=='__main__':main()
