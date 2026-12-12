"""Beret Officer: four-view breakpoints sculpted on one PSX garment master."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
from transplant_head import emit, read, mesh
import w115_charcoal as rig
import cloaked_operator_female as base
from cloaked_operator_refit import Anchored, surface_pairs, fitted_normals, verify

ASSETS=Path(__file__).resolve().parents[1]/'assets'
SHARED=ASSETS/'beret_officer_shared'
PAL=dict(tunic=(58,53,61), dark=(43,39,47), seam=(52,46,55), edge=(44,39,47),
         light=(75,67,77), highlight=(92,79,87), red=(104,53,65), redlight=(132,70,81),
         redshade=(83,44,55), pant=(61,56,64), cloak=(65,56,64), gray=(133,103,109),
         hat=(47,43,49), hatshine=(62,53,59), clip=(101,95,104))
def paint():
    im=Image.new('RGB',(512,512));d=ImageDraw.Draw(im)
    rng=np.random.default_rng(18)
    def tile(i,material):
        x=i%4*128;y=i//4*128
        c=np.array(PAL[material])
        for a in range(0,128,8):
            for b in range(0,128,8):
                p=tuple(map(int,c+rng.integers(-3,4)))
                d.rectangle((x+a,y+b,x+a+7,y+b+7),fill=p)
        def poly(pts,k):
            d.polygon([(x+a,y+b) for a,b in pts],fill=PAL[k])
        def line(pts,k,w=1):
            d.line([(x+a,y+b) for a,b in pts],fill=PAL[k],width=w)
        return poly,line
    for i in (0,1):
        p,l=tile(i,'tunic')
        for s in (1,-1):
            def m(pts): return [(64+s*x,y) for x,y in pts]
            p(m([(56,9),(62,25),(59,68),(49,120),(30,127),(35,98),(39,68)]),'seam')
            p(m([(39,8),(52,19),(45,58),(37,82),(36,95),(31,60)]),'light')
            p(m([(38,81),(36,103),(28,127),(24,127),(30,103)]),'dark')
            l(m([(20,41),(15,68),(22,94),(28,127)]),'red',4)
            l(m([(18,41),(13,68),(20,94),(26,127)]),'redlight')
        if i==0:l([(64,4),(63,53),(64,81)],'dark',2)
        l([(0,125),(127,125)],'edge',4)
    for i in (2,3,6,7):
        p,l=tile(i,'tunic')
        for k in range(3):
            y=29*k+31
            p([(0,y+7),(35,y-6),(78,y-5),(126,y+5),(125,y+11),(78,y+2),(32,y+5)],'seam')
        l([(7,0),(18,100),(11,126)],'light',2)
        if i>=6:
            for y in (15,101):l([(0,y),(80,y+3),(127,y)],'light',5)
    for i in (4,5):
        p,l=tile(i,'pant')
        p([(0,0),(29,0),(42,36),(35,58),(37,88),(22,127),(0,127)],'seam')
        p([(114,0),(127,0),(127,127),(102,127),(95,93),(102,66),(100,37)],'dark')
        p([(21,73),(53,68),(68,77),(61,80),(43,77),(0,86)],'light')
        l([(83,0),(79,33),(82,49),(80,73),(79,94),(82,127)],'red',6)
        l([(82,0),(78,33),(81,49),(79,73),(78,94),(81,127)],'redlight',2)
        l([(103,0),(98,31),(100,51),(101,86),(99,112)],'edge',2)
    for i in (8,9):
        p,l=tile(i,'cloak')
        for x,w in ((4,30),(53,20),(98,21)):
            p([(x,0),(x+w,1),(x+int(w*.7),43),(x+w+2,105),(x+13,119),(x+4,58)],'seam')
            l([(x+6,0),(x+8,45),(x+13,117)],'light',2)
        l([(0,113),(127,113)],'red',9)
        l([(0,110),(127,110)],'redlight',2)
        l([(0,119),(127,119)],'redshade',3)
        l([(0,125),(127,125)],'dark',5)
        if i==8:
            p([(101,32),(107,33),(106,39),(114,40),(113,45),(105,44),(104,52),(99,51),(100,43),(92,42),(93,37),(100,38)],'gray')
            l([(101,32),(107,33)],'redlight',1)
    p,l=tile(10,'hat')
    p([(0,15),(36,22),(74,14),(127,30),(127,58),(93,49),(27,58),(0,44)],'hatshine')
    p([(0,93),(48,66),(88,69),(126,83),(127,100),(88,98),(34,112),(0,118)],'seam')
    p,l=tile(11,'hat')
    l([(0,55),(127,55)],'red',17)
    l([(0,49),(127,49)],'redlight',2)
    l([(0,66),(127,66)],'redshade',4)
    for x in (31,37):
        l([(x,31),(x+7,26),(x+13,31),(x+11,40),(x+6,51),(x,42),(x,31)],'redlight',2)
    p,l=tile(12,'edge')
    p([(7,21),(28,7),(98,7),(120,23),(111,92),(83,112),(47,111),(16,94)],'light')
    p([(7,21),(31,39),(98,36),(120,23),(98,8),(28,8)],'highlight')
    p([(32,41),(94,38),(98,71),(83,87),(49,87),(28,73)],'tunic')
    l([(31,39),(29,74),(49,87),(83,87),(98,71),(98,36)],'edge',3)
    l([(40,92),(85,92)],'red',3)
    p,l=tile(13,'dark')
    p([(9,9),(119,8),(112,47),(100,55),(28,55),(9,45)],'light')
    l([(10,44),(28,54),(101,55),(111,47)],'edge',3)
    l([(9,8),(118,8)],'highlight',2)
    l([(19,71),(19,112),(108,112)],'seam',3)
    p,l=tile(14,'tunic')
    l([(0,27),(127,35)],'red',4)
    l([(0,32),(127,40)],'light',2)
    l([(0,109),(127,109)],'dark',4)
    p,l=tile(15,'seam')
    for j,k in enumerate(rig.SWATCH):
        x=384+(j%4)*28;y=384+(j//4)*28
        alias={'pouch':'edge','pouchlight':'light','steel':'clip','strap':'edge','cloth':'tunic','bevel':'light','plate':'light','sole':'dark','trim':'highlight','suit':'tunic'}
        d.rectangle((x,y,x+27,y+27),fill=PAL.get(alias.get(k,k),PAL['seam']))
    im.save(SHARED/'officer_atlas.png',optimize=True)

def sheet(o,root,hem,tile,normal,zone='cloak'):
    root,hem=map(np.asarray,(root,hem))
    ratios=[0,.27,.63,.85,1]
    rows=[]
    for t in ratios:
        row=root*(1-t)+hem*t
        row[:,2]+=normal[2]*.025*np.sin(np.pi*t)
        row[:,0]+=np.sign(row[:,0])*.011*np.sin(np.pi*t)
        rows.append(row)
    rows=np.asarray(rows)
    w=len(root)
    tris=[]
    for i in range(len(rows)-1):
        for j in range(w-1):
            a=i*w+j;b=a+w
            tris.extend([(a,b,a+1),(a+1,b,b+1)])
    uv=rig.tile_uv(tile,np.tile(np.linspace(0,1,w),len(rows)),np.repeat([0,.25,.60,.84,1],w))
    o.patch(rows.reshape(-1,3),tris,uv,zone,normal)

def cloak(o):
    # Orthographic anchors, ordered wearer-right to wearer-left (+Z is front).
    # Rear reaches the hips. Front has the reference's climbing oxblood slash.
    left=(-.177,1.351,.036); right=(.174,1.354,.033)
    lr=(-.257,1.074,-.018); rr=(.221,1.195,.036)
    front=[left,(-.136,1.372,.080),(-.085,1.390,.103),(-.030,1.399,.103),
           (.028,1.401,.101),(.080,1.386,.099),(.129,1.370,.083),right]
    front_hem=[lr,(-.226,1.130,.119),(-.180,1.182,.174),(-.115,1.225,.210),
               (-.048,1.280,.201),(.025,1.324,.167),(.140,1.301,.114),rr]
    back=[left,(-.132,1.379,-.040),(-.089,1.408,-.073),(-.034,1.429,-.075),
          (.029,1.433,-.077),(.092,1.414,-.073),(.139,1.376,-.043),right]
    back_hem=[lr,(-.216,1.012,-.092),(-.164,.951,-.125),(-.091,.967,-.143),(-.017,.999,-.137),
              (.069,1.045,-.115),(.163,1.117,-.083),rr]
    sheet(o,front,front_hem,8,(0,0,1))
    sheet(o,back,back_hem,9,(0,0,-1))

def top(o):
    b=o.b;r=b.raw; y=b.y; x=b.x; z=b.z; S=rig.smooth
    arms=S(r,44,73)
    folds=S(r,87,102)*(1-S(r,111,122))
    pad=.017+.004*arms+.005*folds+.007*(1-S(y,.98,1.05))
    base.cloth_shell(o,(np.maximum(y-1.017,(arms-.47)*.42),1.419-y,199-r),pad,0,arm_mapped=True)
    base.cloth_shell(o,(r-178,199-r,abs(x)-.187),.032,6,plate_wrap=(178,199))
    base.ring_piece(o,[(1.389,.020,.071,.078),(1.421,.016,.064,.070),
                        (1.452,.013,.058,.059)],12,14,'torso',False)
    # Flared tunic shell, with a small open split at the front. Explicit cross
    # section catches the side/back outline instead of wrapping flat cards.
    angles=np.radians(np.array([8,30,54,78,103,128,155,180,205,232,256,282,306,330,352]))
    rows=[]
    for y,zc,rx,rz in [(1.038,.031,.123,.098),(.990,.030,.151,.111),(.925,.028,.167,.117),(.818,.023,.181,.129)]:
        row=[(rx*np.sin(a),y+(.018*max(0,np.cos(a)) if y<.90 else 0),zc+rz*np.cos(a)) for a in angles]
        rows.append(row)
    rows=np.asarray(rows)
    for inds, tile, normal in ((range(5),0,(1,0,1)),(range(4,11),1,(0,0,-1)),(range(10,15),0,(-1,0,1))):
        inds=np.array(list(inds))
        p=rows[:,inds].reshape(-1,3)
        tri=[];w=len(inds)
        for a in range(3):
            for c in range(w-1):
                i=a*w+c;j=i+w
                tri.extend([(i,j,i+1),(i+1,j,j+1)])
        uv=rig.tile_uv(tile,.5+p[:,0]/.41,np.repeat([.63,.75,.88,1.],w))
        # Use angular outward normals individually around the side corners.
        f=np.asarray(tri)
        guess=p[f].mean(axis=1);guess[:,1]=0;guess[:,2]-=.026
        n=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
        f[(guess*n).sum(1)<0]=f[(guess*n).sum(1)<0,::-1]
        o.patch(p,f,uv,'hip')

def bottom(o):
    b=o.b;y=b.y
    calves=rig.smooth(y,.27,.38)*(1-rig.smooth(y,.47,.52))
    kneefold=rig.smooth(y,.455,.50)*(1-rig.smooth(y,.54,.56))
    dist=np.asarray([y-.210,1.041-y,.202-abs(b.x)])
    off=.012+.005*calves+.005*kneefold
    padded=b.p+b.normal*off[:,None]
    # UVs measured around each shin's actual sectional center, not flattened
    # against world X (which doubled the piping in profile).
    ys=np.arange(.20,1.10,.035)
    centers=[]
    for h in ys:
        section=b.p[(np.abs(y-h)<.044)&(b.x>.015)&(b.x<.218)]
        if len(section)==0:
            centers.append(centers[-1] if centers else (.092,.027))
        else:
            centers.append(((section[:,0].min()+section[:,0].max())*.5,
                            (section[:,2].min()+section[:,2].max())*.5))
    centers=np.asarray(centers)
    for f in b.t:
        if np.any(np.all(dist[:,f]<-1e-7,axis=1)):continue
        w=np.eye(3)
        for cut in dist[:,f]:
            w=rig.clip(w,cut)
            if len(w)<3:break
        if len(w)<3:continue
        w=np.asarray(w)
        pp=w@b.p[f]
        cx=np.interp(pp[:,1],ys,centers[:,0])
        cz=np.interp(pp[:,1],ys,centers[:,1])
        dx=np.abs(pp[:,0])-cx
        dz=pp[:,2]-cz
        back=bool(dz.mean()<0)
        atan=np.arctan2(dx,-dz if back else dz)
        u=np.clip(.5+atan/np.pi,0,1)
        v=np.clip((1.041-pp[:,1])/.831,0,1)
        o.append(w@padded[f],rig.tile_uv(4+back,u,v),rig.fan(len(pp)),np.tile(f,(len(w),1)),w,w@off[f])

def chest(o):
    # Raised center strike plate is one compact hexagonal block, not a vest.
    poly=[(-.078,1.293),(-.057,1.323),(.060,1.323),(.079,1.288),(.065,1.213),
          (.036,1.185),(-.033,1.185),(-.066,1.214)]
    o.panel(poly,'torso',12,gap=.026,rise=.012,wall=.009,bevel=.83,soft=.0014,breastplate=False)

def legs(o):
    b=o.b;x,y=b.x,b.y
    for yy in (.834,.764):
        base.cloth_shell(o,(y-yy+.020,yy+.020-y,-x-.025,.238+x),.032,13)
    o.panel(rig.octagon(-.147,.781,.077,.163,.15,lean=-.008),'legs',13,
            gap=.041,rise=.027,wall=.012,bevel=.85,soft=.001,guard=True)

def make_topology(points):
    m=len(points)
    return [(0,k,k+1) for k in range(1,m-1)]

def beret_master():
    angles=np.linspace(-np.pi,np.pi,15)
    ps=[];us=[];tops=[]
    def add(p,uv,faces,center):
        start=len(ps);p=np.asarray(p)
        f=np.array(faces)
        n=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
        facing=center(p[f].mean(1))
        f[(n*facing).sum(1)<0]=f[(n*facing).sum(1)<0,::-1]
        ps.extend(p);us.extend(uv);tops.extend(f+start)
    # Head hugs the narrow band; broad soft crown falls toward the wearer's right.
    rings=[]
    for center_x,y,center_z,rx,rz,tilt in [
        (0.,1.645,.015,.111,.132,.095),(-.007,1.661,.011,.121,.135,.132),
        (-.024,1.673,.002,.132,.132,.174),(-.035,1.692,-.010,.117,.123,.189),
        (-.029,1.710,-.021,.088,.086,.199),(-.015,1.720,-.027,.059,.067,.198)]:
        rings.append(np.array([(center_x+rx*np.sin(a),y+tilt*rx*np.sin(a)-.016*np.cos(a),center_z+rz*np.cos(a)) for a in angles]))
    for lo in range(len(rings)-1):
        p=np.r_[rings[lo],rings[lo+1]]
        w=len(angles)
        faces=[]
        for a in range(w-1):faces.extend([(a,a+w,a+1),(a+1,a+w,a+w+1)])
        tile=11 if lo==0 else 10
        v=(.68,.30) if lo==0 else (1-.19*(lo-1),1-.19*lo)
        add(p,rig.tile_uv(tile,np.tile(np.linspace(0,1,w),2),np.repeat(v,w)),faces,
            lambda c: np.c_[c[:,0]+.016,np.full(len(c),.04 if lo>1 else 0),c[:,2]+.01])
    p=rings[-1][:-1]
    add(p,rig.tile_uv(10,.5+p[:,0]*5,.53+p[:,2]*5),make_topology(p),lambda c:np.tile((0,1,0),(len(c),1)))
    p=rings[0][:-1]
    add(p,rig.tile_uv(10,.5+p[:,0]*4,.53+p[:,2]*4),make_topology(p),lambda c:np.tile((0,-1,0),(len(c),1)))
    p=np.asarray(ps);tri=np.asarray(tops)
    return p,np.asarray(us),tri

def save(out,slot,attr,tri,targets):
    emit(out,slot,[(slot,attr,tri,targets)],True)
    path=out/(slot+'.gltf')
    d=json.loads(path.read_text())
    d['asset']['generator']='CharStudio Beret Officer silhouette-fitted shared master'
    d['images'][0]['uri']='../beret_officer_shared/officer_atlas.png'
    d['textures'][0]['sampler']=0
    d['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
    d['materials'][0]['name']='Beret Officer: charcoal wool and oxblood'
    d['materials'][0]['doubleSided']=slot in ('cloak','top')
    path.write_text(json.dumps(d,separators=(',',':'))+'\n')

class OfficerFit(Anchored):
    def patch(self,xyz,tri,tex,zone='torso',normal_hint=None):
        start=len(self.p)
        super().patch(xyz,tri,tex,zone,normal_hint)
        if self.name=='cloak':
            xyz=np.asarray(xyz)
            taper=np.clip((xyz[:,1]-1.19)/.18,0.,1.)
            clear=np.clip((np.abs(xyz[:,0])-.12)/.11,0.,1.)
            for k in self.d:
                if k.startswith(('IdleArms','IdleWide','IdleThickness','WideThickness','ChestDown','ChestUp')):
                    self.d[k][start:]=np.zeros((len(xyz),3))
                elif k.startswith('ShoulderWidth'):
                    q=np.asarray(self.d[k][start:]);q[:,0]+=np.sign(xyz[:,0])*clear*taper*(.012 if k.endswith('Plus') else -.008)
                    self.d[k][start:]=q.tolist()
            for k in self.fit_d:
                if k.startswith(('IdleArms','IdleWide','IdleThickness','WideThickness')):
                    self.fit_d[k][start:]=np.zeros((len(xyz),3))

def outputs():
    SHARED.mkdir(exist_ok=True)
    paint()
    f=rig.Body(mesh(read(ASSETS,'female_body')));m=rig.Body(mesh(read(ASSETS,'male_body')))
    pair=surface_pairs(f,m)
    dirs=[ASSETS/('beret_officer_'+s) for s in ('female','male')]
    for out in dirs:out.mkdir(exist_ok=True)
    for slot,make in dict(cloak=cloak,top=top,bottom=bottom,chest_armor=chest,legs=legs).items():
        o=OfficerFit(f,m,pair,slot);make(o)
        _,a,tri,sh=o.finish()
        cols=np.column_stack([*a.values(),*(d['POSITION'] for d in sh.values())])
        _,at,inv=np.unique(np.round(cols,6),axis=0,return_index=True,return_inverse=True)
        # Drop empty/unindexed degenerate remnants, preserve paired face order.
        used=np.unique(tri)
        keep=np.isin(at,used)|np.isin(np.arange(len(at)),inv[used])
        ix=np.flatnonzero(keep)
        remap=np.cumsum(keep)-1
        faces=remap[inv[tri]]
        at=at[ix]
        a={k:v[at].astype(np.float32) for k,v in a.items()}
        pp=np.asarray(o.fit_p)[at]
        fit={**a,'POSITION':pp.astype(np.float32),'NORMAL':fitted_normals(pp,faces,a['NORMAL']).astype(np.float32)}
        for out,attrs,ds in zip(dirs,[a,fit],({k:v['POSITION'] for k,v in sh.items()},o.fit_d)):
            targets={k:dict(POSITION=d) for k,v in ds.items() if np.max(np.abs(d:=np.asarray(v)[at]))>4e-5}
            save(out,slot,attrs,faces,targets)
        verify(mesh(read(dirs[0],slot)),mesh(read(dirs[1],slot)),slot)
        print(slot,len(at),len(faces))
    p,uv,tri=beret_master()
    for out,body,factor,dy in ((dirs[0],f,(1,1,1),0),(dirs[1],m,(1.019,1,1.032),.013)):
        pos=p*np.asarray(factor)+[0,dy,0]
        n=fitted_normals(pos,tri,np.zeros_like(pos))
        head=body.y>1.516
        targets={k:dict(POSITION=np.tile(np.median(d['POSITION'][head],axis=0),(len(p),1)))
                 for k,d in body.s.items() if k.startswith('Height')}
        save(out,'hat',dict(POSITION=pos,NORMAL=n,TEXCOORD_0=uv),tri,targets)
    verify(mesh(read(dirs[0],'hat')),mesh(read(dirs[1],'hat')),'hat')
    print('hat',len(p),len(tri))

if __name__=='__main__':outputs()
