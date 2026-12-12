"""Fit Dress Uniform to both bases, with a female skirt and male trousers."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
import w115_charcoal as rig
from w115_charcoal import Body
import cloaked_operator_female as cloth
from cloaked_operator_refit import Anchored, surface_pairs, fitted_normals, verify
from transplant_head import emit, mesh, read

ASSETS=Path(__file__).resolve().parents[1]/'assets'
FEMALE=ASSETS/'dress_uniform_female'
MALE=ASSETS/'dress_uniform_male'
SHARED=ASSETS/'dress_uniform_shared'
ATLAS='dress_uniform.png'
TROUSER_ATLAS='dress_trousers.png'
TILES=[(55,50,57),(53,48,55),(55,50,57),(53,48,55),(118,105,108),
       (90,81,85),(55,49,58),(53,47,56),(57,50,58),(48,42,51),
       (64,56,62),(52,46,54),(52,46,53),(52,46,53),(109,97,102),(96,86,90)]

def paint():
    im=Image.new('RGB',(512,512))
    d=ImageDraw.Draw(im)
    rng=np.random.default_rng(242842)
    graphite=(51,45,53); seam=(41,37,44); light=(69,61,69)
    red=(118,55,69); redlight=(139,68,83); redshadow=(75,43,54)
    labels=(210,192,177); gold=(182,144,98)
    for i,base in enumerate(TILES):
        ox,oy=(i%4)*128+4,(i//4)*128+4
        def c(f): return tuple(max(0,min(255,x+f)) for x in base)
        def poly(points,fill): d.polygon([(ox+x,oy+y) for x,y in points],fill)
        def line(points,fill,width=1): d.line([(ox+x,oy+y) for x,y in points],fill,width=width)
        def rect(x,y,x2,y2,fill): d.rectangle((ox+x,oy+y,ox+x2,oy+y2),fill)
        d.rectangle((ox-4,oy-4,ox+123,oy+123),base)
        for _ in range(850):
            x,y=rng.integers(0,120,2)
            d.point((ox+x,oy+y),fill=c(int(rng.integers(-2,3))))
        if i in (0,1):
            poly([(0,22),(120,22),(100,36),(18,39)],c(-4))
            poly([(0,40),(28,41),(33,95),(0,106)],c(5))
            poly([(120,40),(91,41),(87,95),(120,106)],c(-4))
            line([(0,117),(119,117)],seam,2)
            for x in (33,85):
                line([(x,80),(x-2,102),(x-3,117)],seam)
            if i==0:
                poly([(42,11),(48,19),(52,11),(55,33),(42,26),(48,25)],light)
                poly([(77,11),(71,19),(67,11),(64,33),(77,26),(71,25)],light)
                line([(42,11),(48,25),(42,26),(55,33)],red,2)
                line([(77,11),(71,25),(77,26),(64,33)],red,2)
                line([(54,33),(42,45),(43,67),(39,88),(34,119)],red,4)
                line([(54,32),(42,44),(43,67),(39,88),(34,119)],redlight)
                for y in (50,65,78,91):
                    rect(46,y,47,y+1,gold)
                rect(70,38,84,42,labels); line([(70,44),(84,44)],seam)
                line([(29,100),(44,99)],seam,2)
                line([(81,99),(99,100)],seam,2)
            else:
                line([(60,0),(59,117)],seam)
                line([(19,8),(60,13),(99,8)],light)
        if i in (2,3):
            poly([(0,29),(40,27),(111,42),(119,54),(32,43),(0,48)],c(7))
            poly([(0,62),(73,60),(119,73),(119,81),(31,72),(0,74)],c(-6))
            line([(5,7),(5,113)],seam)
            for y in (106,):
                rect(0,y,119,y+3,red); line([(0,y),(119,y)],redlight)
        if i in (4,5):
            poly([(0,0),(54,0),(42,36),(0,61)],c(12)); line([(0,114),(119,114)],c(-20),2)
            if i==4:
                poly([(57,13),(62,13),(62,19),(61,23),(63,102),(59,109),(56,102),(58,23),(57,20)],graphite)
                poly([(57,13),(59,11),(62,13),(62,20),(59,23),(57,20)],light)
                line([(50,3),(53,16),(58,24),(56,13)],c(-19),2)
                line([(69,3),(66,16),(61,24),(63,13)],c(-19),2)
        if i in (14,15):
            poly([(0,29),(53,24),(119,42),(119,53),(40,44),(0,49)],c(9))
            line([(0,106),(119,106)],c(-23),2)
        if i in (6,7):
            poly([(0,14),(24,15),(27,105),(21,119),(0,119)],c(-5))
            poly([(119,3),(98,8),(96,100),(101,119),(119,119)],c(2))
            for x in (32,92):
                line([(x,0),(x+2,80),(x+2,115)],c(-7))
            rect(0,116,119,119,c(-8))
            if i==6:
                poly([(36,0),(40,0),(37,119),(33,119)],red)
                line([(36,0),(33,119)],redlight)
            else:
                line([(60,0),(60,116)],seam)
        if i==8:
            rect(0,49,119,69,redshadow); rect(0,51,119,63,red)
            line([(0,51),(119,51)],redlight)
            line([(0,107),(119,107)],light)
            line([(0,74),(119,74)],seam)
        if i==10:
            poly([(59,16),(98,58),(59,101),(21,58)],gold)
            poly([(59,16),(98,58),(59,60),(21,58)],(200,167,113))
        if i==11:
            # Sparse oxblood cross-straps on the shaft, dark rubber at the sole.
            poly([(0,16),(22,17),(38,59),(6,66),(0,53)],c(6))
            poly([(119,17),(95,22),(74,55),(116,68),(119,55)],c(-7))
            line([(9,5),(72,46),(91,63)],redshadow,4)
            line([(9,5),(72,46),(91,63)],red,2)
            line([(108,5),(53,45),(38,62)],redshadow,4)
            line([(108,5),(53,45),(38,62)],red,2)
            line([(0,85),(30,81),(99,86),(119,85)],light,2)
            rect(0,105,119,119,c(-15))
            line([(0,106),(119,106)],c(2),2)
        if i in (12,13):
            poly([(39,8),(54,56),(68,83),(62,119),(50,119),(54,82),(43,61),(29,4)],c(5))
            line([(89,0),(89,119)],c(-3))
    im.save(SHARED/ATLAS,optimize=True)

class Pair(Anchored):
    def append(self, xyz, uvs, tri, f, w, offsets, drivers=None):
        begin=len(self.fit_p)
        super().append(xyz,uvs,tri,f,w,offsets,drivers)
        if self.name=='underwear_top':
            p=np.asarray(self.fit_p[begin:]); n=np.einsum('ij,ijv->iv',w,self.skin_normal[f]);
            ease=.009*rig.smooth(p[:,1],1.28,1.37)*(1-rig.smooth(p[:,1],1.415,1.43))
            self.fit_p[begin:]=(p+n*ease[:,None]).tolist()

    def patch(self,p,tri,uv,zone='torso',normal_hint=None):
        if zone != 'head':
            return super().patch(p,tri,uv,zone,normal_hint)
        cloth.Builder.patch(self,p,tri,uv,zone,normal_hint)
        p=np.array(p)
        center=np.array([0,1.62,.017])
        # Wider male crown keeps the same tilt and UVs without hair-sized gaps.
        self.fit_p.extend((p-center)*[1.07,1.06,1.025]+center+[0,.010,.000])
        for k in self.fit_d:
            b=self.male
            v=np.median(b.s[k]['POSITION'][b.y>1.51],axis=0) if k.startswith('Height') else np.zeros(3)
            self.fit_d[k].extend(np.tile(v,(len(p),1)))

def garment_shell(o,dist,pad,tile):
    b=o.b; dist=np.asarray(dist)
    off=np.broadcast_to(pad,(len(b.p),))
    for f in b.t:
        if np.any(np.all(dist[:,f]<-1e-7,axis=1)): continue
        w=np.eye(3)
        for cut in dist[:,f]:
            w=rig.clip(w,cut)
            if len(w)<3: break
        if len(w)<3: continue
        w=np.asarray(w); rest=w@b.p[f]
        p=w@(b.p[f]+b.normal[f]*off[f,None])
        front=np.mean(rest[:,2])>.012
        if np.mean(b.raw[f])>63 and np.mean(b.y[f])>.927:
            chart=(2 if tile==0 else 14)+int(not front)
            u=.5+(rest[:,2]-.010)*7
            v=(w@b.raw[f]-63)/145
        else:
            chart=tile+int(not front)
            u=.5+rest[:,0]/.40
            v=((1.423-rest[:,1])/.555 if tile==0 else (1.429-rest[:,1])/.485)
        o.append(p,rig.tile_uv(chart,u,v),rig.fan(len(p)),np.tile(f,(len(p),1)),w,w@off[f])

def jacket(o):
    b=o.b;x,y,z,r=b.x,b.y,b.z,b.raw
    arms=rig.smooth(r,48,76)
    front=abs(x)-np.clip((y-1.286)*.74,0,.075)
    opening=np.maximum(front,.025-z)
    hem=np.maximum(y-(.871+.009*np.maximum(0,-z)/.10),(arms-.50)*.56)
    # Less ease in the waist and lapels; extra room over shirt/tie and skirt waist.
    ease=.014+.006*arms + .019*(1-rig.smooth(y,.89,1.02)) + .003*rig.smooth(y,1.18,1.33)
    garment_shell(o,(hem,1.421-y,201-r,opening),ease,0)

def shirt(o):
    b=o.b;x,y,z,r=b.x,b.y,b.z,b.raw
    # Fitted full sleeve underlayer, independent of jacket and skirt.
    arms=rig.smooth(r,48,76)
    hem=np.maximum(y-.944,(arms-.49)*.56)
    garment_shell(o,(hem,1.427-y,198-r),.0044,4)

def socks(o):
    b=o.b
    cloth.cloth_shell(o,(b.y-.065,.833-b.y,abs(b.x)-.018,.228-abs(b.x),94-b.raw),.0035,12)

def skirt(o):
    # A faced cloth tube, not traced individual thighs. Circumscribed sectional
    # rings keep the front and back flat across the leg divide and preserve silhouette.
    theta=np.arange(20)*2*np.pi/20
    normals=np.stack((np.sin(theta),np.cos(theta)),axis=1)
    matrix=np.linalg.inv(np.stack((normals,np.roll(normals,1,axis=0)),axis=1))
    heights=np.array([.958,.923,.886,.849,.798,.729,.661,.613])
    pads=np.array([.009,.009,.012,.018,.026,.029,.030,.033])
    def body_sections(b):
        edg=np.unique(np.sort(np.concatenate([b.t[:,[j,(j+1)%3]] for j in range(3)]),axis=1),axis=0)
        edg=edg[np.all(abs(b.x[edg])<.23,axis=1)]
        def project(samples,j,pad):
            plane=np.max(samples[:,[0,2]]@normals.T,axis=0)+pad
            # Avoid the exaggerated two individual thigh valleys.
            xz=np.einsum('ijk,ik->ij',matrix,np.stack((plane,np.roll(plane,1)),axis=1))
            return np.c_[xz[:,0],np.full(len(theta),np.mean(samples[:,1])),xz[:,1]]
        rests=[]; deltas={k:[] for k in b.s}
        for j,(h,pad) in enumerate(zip(heights,pads)):
            v=b.y[edg]-h
            valid=v[:,0]*v[:,1]<0
            ix=edg[valid]
            u=v[valid,0]/(v[valid,0]-v[valid,1])
            def sample(a): return a[ix[:,0]]*(1-u[:,None])+a[ix[:,1]]*u[:,None]
            points=sample(b.p)
            rest=project(points,j,pad)
            rests.append(rest)
            for k,d in b.s.items():
                dp=sample(d['POSITION'])
                # The skirt doesn't breathe independently or stretch with arm motion.
                deltas[k].append(project(points+dp,j,pad)-rest)
        return np.asarray(rests), {k:np.asarray(d) for k,d in deltas.items()}
    fp,fd=body_sections(o.b);mp,md=body_sections(o.male)
    for i in range(len(heights)-1):
        for j in range(len(theta)):
            k=(j+1)%len(theta)
            q=[(i,j),(i+1,j),(i,k),(i+1,k)]
            front=np.cos(theta[j]-np.pi/20)+np.cos(theta[k]-np.pi/20)>0
            # Map to front/back atlas rather than extend the stripe to the rear.
            u=np.array([.50 + .465*np.sin(theta[c]-np.pi/20) for r,c in q])
            uv=rig.tile_uv(6 if front else 7,u,np.array([r/(len(heights)-1) for r,c in q]))
            at=len(o.p)
            o.p.extend([fp[a] for a in q]); o.fit_p.extend([mp[a] for a in q]);o.u.extend(uv)
            for key in fd: o.d[key].extend([fd[key][a] for a in q])
            for key in md: o.fit_d[key].extend([md[key][a] for a in q])
            o.tri.extend([(at,at+1,at+2),(at+2,at+1,at+3)])

def paint_trousers():
    """Mirrored leg panels, joined at the burgundy outseam."""
    im=Image.new('RGB',(256,128))
    d=ImageDraw.Draw(im)
    rng=np.random.default_rng(307)
    for panel,offset in enumerate((0,128)):
        base=(55,49,58) if panel==0 else (53,47,56)
        d.rectangle((offset,0,offset+127,127),fill=base)
        def line(pts,color,width=1):
            d.line([(x+offset,y) for x,y in pts],fill=color,width=width)
        def shade(pts,amount):
            d.polygon([(x+offset,y) for x,y in pts],fill=tuple(c+amount for c in base))
        for _ in range(800):
            x,y=rng.integers(0,128,2)
            amt=int(rng.integers(-2,3))
            d.point((offset+x,y),fill=tuple(c+amt for c in base))
        shade([(53,2),(68,2),(72,72),(64,117),(58,117),(62,72)],4)
        shade([(7,5),(25,20),(23,72),(17,108),(6,113)],-5)
        line([(56,23),(60,69),(58,111)],(65,57,65))
        line([(4,116),(73,116),(114,116)],(43,38,46))
        line([(4,118),(113,118)],(59,53,62))
        if panel==0:
            line([(78,15),(96,10),(108,10)],(42,36,44),2)
        else:
            line([(54,18),(72,17),(87,18)],(42,36,44),2)
        d.rectangle((offset+118,0,offset+127,127),fill=(118,55,69))
        line([(118,0),(118,127)],(141,69,83))
    im.save(MALE/TROUSER_ATLAS,optimize=True)

def male_trousers(b):
    # Cut the actual male body surface. The crotch and hem stay attached to
    # the existing pose and body morphs; give the cuff clearance over the boot.
    o=cloth.Builder(b,'bottom')
    limits=np.array([b.y-.135,1.015-b.y,.221-abs(b.x)])
    calf=rig.smooth(b.y,.23,.31)*(1-rig.smooth(b.y,.49,.59))
    cuff=1-rig.smooth(b.y,.151,.224)
    ease=.010+.009*calf+.009*cuff
    padded=b.p+b.normal*ease[:,None]
    heights=np.arange(.12,1.055,.028)
    centers=[]
    for y in heights:
        leg=b.p[(abs(b.y-y)<.045)&(b.x>.018)&(b.x<.218)]
        centers.append((leg[:,[0,2]].min(0)+leg[:,[0,2]].max(0))*.5 if len(leg) else centers[-1])
    centers=np.asarray(centers)
    for f in b.t:
        if np.any(np.all(limits[:,f]<-1e-7,axis=1)): continue
        w=np.eye(3)
        for cut in limits[:,f]:
            w=rig.clip(w,cut)
            if len(w)<3: break
        if len(w)<3: continue
        # Split precisely at the front/back seam so the piping meets on the side.
        mid=b.z[f]-np.interp(b.y[f],heights,centers[:,1])
        for i,sign in enumerate((1,-1)):
            q=np.asarray(rig.clip(w,sign*mid))
            if len(q)<3: continue
            p=q@b.p[f]
            dx=abs(p[:,0])-np.interp(p[:,1],heights,centers[:,0])
            dz=q@mid
            u=np.clip(.5+np.arctan2(dx,abs(dz))/np.pi,0,1)
            v=np.clip((1.015-p[:,1])/.880,0,1)
            o.append(q@padded[f],np.c_[(128*i+4+119*u)/256,(4+119*v)/128],
                     rig.fan(len(q)),np.tile(f,(len(q),1)),q,q@ease[f])
    _,a,t,m=o.finish_small()
    morphs={k:d for k,d in m.items() if np.max(abs(d['POSITION']))>4e-5}
    emit(MALE,'bottom',[('DressTrousers',a,t,morphs)],atlas=True)
    finish_material(MALE,'bottom',TROUSER_ATLAS,'Dress trousers | graphite twill and burgundy outseams')
    paint_trousers()
    print('male trousers',len(t),'triangles',len(morphs),'fit morphs')

def finish_material(folder,slot,texture,name='Dress Uniform | graphite twill and burgundy piping'):
    path=folder/(slot+'.gltf')
    d=json.loads(path.read_text())
    d['asset']['generator']='CharStudio Dress Uniform body fit'
    d['images'][0]['uri']=texture
    d['textures'][0]['sampler']=0
    d['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
    d['materials'][0]['name']=name
    d['materials'][0]['doubleSided']=slot in ('hat','top','bottom')
    path.write_text(json.dumps(d,separators=(',',':'))+'\n')

def hat(o):
    angles=np.linspace(0,2*np.pi,15)
    cx,zc=.013,.020
    rows=[]
    for y,rx,rz in [(1.596,.109,.126),(1.619,.114,.126),(1.648,.109,.123),(1.696,.096,.107),(1.711,.074,.087)]:
        points=[]
        for a in angles:
            x=cx+rx*np.sin(a);z=zc+rz*np.cos(a)
            points.append([x,y-.215*(x-cx)-.055*(z-zc),z])
        rows.append(points)
    rows=np.array(rows)
    cloth.strip(o,rows[:3],8,'head',reverse=True)
    cloth.strip(o,rows[2:],9,'head',reverse=True)
    p=rows[-1,:-1]
    uv=rig.tile_uv(9,.5+(p[:,0]-cx)/.102,.5+(p[:,2]-zc)/.102)
    o.patch(p,rig.fan(len(p)),uv,'head',normal_hint=(0,1,0))
    # Flat, modest brass diamond at the offset front closure.
    a=.39; x=cx+.118*np.sin(a);z=zc+.131*np.cos(a);y=1.621-.215*(x-cx)-.055*(z-zc)
    p=[(x-.011,y,z+.003),(x,y+.010,z+.001),(x+.011,y,z-.003),(x,y-.010,z+.001)]
    o.patch(p,[(0,2,1),(0,3,2)],rig.tile_uv(10,[.18,.50,.82,.50],[.49,.13,.49,.85]),'head',normal_hint=(0,0,1))

def shoes(o):
    # Upper follows the ankle and foot instead of copying the tall field boots.
    b=o.b
    sole=(1-rig.smooth(b.y,.009,.039))*.011
    cuff=rig.smooth(b.y,.119,.143)*.003
    off=.010+sole+cuff
    limits=np.array([.161-b.y,.205-abs(b.x)])
    for f in b.t:
        if np.any(np.all(limits[:,f]<-1e-7,axis=1)):continue
        w=np.eye(3)
        for cut in limits[:,f]:
            w=rig.clip(w,cut)
            if len(w)<3:break
        if len(w)<3:continue
        w=np.asarray(w); skin=w@b.p[f]
        p=w@(b.p[f]+b.normal[f]*off[f,None])
        # Keep the sole at its original ground plane; slight offset on the upper.
        p[:,1]=np.maximum(p[:,1],-.003)
        side=np.sign(np.mean(skin[:,0]))
        u=.50+(abs(skin[:,0])-.090)/.115
        v=(.161-skin[:,1])/.161
        # Keep the straps on the front and slip the rear under a plain patch
        # of the same UV cell, preserving the same cut on both bodies.
        rear=rig.smooth(-skin[:,2],-.006,.032)
        v=v*(1-rear)+rear*(.66+.34*v)
        o.append(p,rig.tile_uv(11,u,v),rig.fan(len(p)),np.tile(f,(len(p),1)),w,w@off[f])

PARTS={'hat':hat,'top':jacket,'bottom':skirt,'socks':socks,'underwear_top':shirt,'shoes':shoes}

def main():
    for d in (SHARED,FEMALE,MALE):d.mkdir(parents=True,exist_ok=True)
    import sys
    female_fit_only=sys.argv[1:]==["female_fit"]
    if not female_fit_only: paint()
    f=Body(mesh(read(ASSETS,'female_body')))
    m=Body(mesh(read(ASSETS,'male_body')))
    if sys.argv[1:]==['male_trousers']:
        male_trousers(m)
        return
    pairs=surface_pairs(f,m)
    for slot,make in PARTS.items():
        if female_fit_only and slot!="top": continue
        if not female_fit_only and len(sys.argv)>1 and slot not in sys.argv[1:]: continue
        o=Pair(f,m,pairs,slot)
        make(o)
        _,a,tri,morph=o.finish()
        cols=np.column_stack([*a.values(),*(d['POSITION'] for d in morph.values())])
        _,at,inv=np.unique(np.round(cols,6),axis=0,return_index=True,return_inverse=True)
        original={k:v[at].astype(np.float32) for k,v in a.items()}
        faces=inv[tri]
        if slot=='top':
            # Bust -100 and raised chest can just kiss the female armhole
            # at shortest height. Small local seam ease leaves the outer
            # silhouette and the matching male cut unchanged.
            p0=original['POSITION']
            x,y,z=p0.T
            mask=(rig.smooth(abs(x),.064,.092)*(1-rig.smooth(abs(x),.126,.155))
                *rig.smooth(y,1.19,1.239)*(1-rig.smooth(y,1.287,1.33))
                *rig.smooth(z,.01,.05))
            p0[:,2]+=.013*mask
            original['NORMAL']=fitted_normals(p0,faces,original['NORMAL']).astype(np.float32)
        p=np.asarray(o.fit_p)[at]
        male={**original,'POSITION':p.astype(np.float32),'NORMAL':fitted_normals(p,faces,original['NORMAL']).astype(np.float32)}
        fd={k:{'POSITION':v['POSITION'][at]} for k,v in morph.items() if np.max(abs(v['POSITION'][at]))>4e-5}
        md={k:{'POSITION':np.asarray(v)[at]} for k,v in o.fit_d.items() if np.max(abs(np.asarray(v)[at]))>4e-5}
        fits=[(FEMALE,original,fd)]
        if slot!='bottom' and not female_fit_only: fits.append((MALE,male,md))
        for out,attr,shapes in fits:
            emit(out,slot,[(slot,attr,faces,shapes)],atlas=True)
            finish_material(out,slot,'../dress_uniform_shared/'+ATLAS)
        if slot=='bottom':
            male_trousers(m)
        else:
            verify(mesh(read(FEMALE,slot)),mesh(read(MALE,slot)),slot)
        print(slot,len(faces),'triangles',len(fd),len(md),'fit morphs')

if __name__=='__main__':
    main()
