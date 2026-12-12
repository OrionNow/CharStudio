"""Build the female cloaked operator prototype from the live CharStudio body.

Nine independent cosmetic meshes share the operator atlas. Garment panels inherit
fitting morphs from the current body mesh rather than a baked standard stature.
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
import w115_charcoal as rig
from transplant_head import read,mesh,emit

ASSETS=Path(__file__).resolve().parents[1]/'assets'
OUT=ASSETS/'cloaked_operator_female'
PALETTE=dict(suit=(53,49,57),dark=(36,33,41),seam=(37,33,42),trim=(85,77,86),
             plate=(77,72,82),highlight=(126,115,122),bevel=(93,82,94),
             edge=(45,39,46),strap=(44,39,48),steel=(123,106,108),
             cloth=(91,84,97),sole=(33,29,34),pouch=(54,47,56),
             pouchlight=(82,72,79))
rig.PALETTE.update(PALETTE)
COL={**PALETTE,"slate":(83,76,87),"slatelo":(71,64,75),"slatehi":(98,89,101),
     "burgundy":(119,61,72),"visordark":(86,41,53),"visormid":(139,65,79),
     "visorhi":(181,91,102),"cuff":(104,93,103),"dust":(121,103,107),
     "cloak":(58,51,60),"cloak_dark":(42,37,46),"cloak_light":(73,65,74)}
TILES=16
def atlas(out):
    im=Image.new('RGB',(512,512),COL['suit']);d=ImageDraw.Draw(im)
    rng=np.random.default_rng(854)
    def tile(i,color):
        x=i%4*128;y=i//4*128
        for j in range(16):
            for k in range(16):
                c=np.maximum(0,np.array(COL[color])+(3 if (j+k)%2 else -2)+int(rng.integers(-2,3)))
                d.rectangle((x+8*k,y+8*j,x+8*k+7,y+8*j+7),fill=tuple(map(int,c)))
        def poly(p,col):
            d.polygon([(x+a,y+b) for a,b in p],fill=COL[col])
        def line(p,col,px=2):
            d.line([(x+a,y+b) for a,b in p],fill=COL[col],width=px,joint='curve')
        def box(a,b,c,e,col):
            d.rectangle((x+a,y+b,x+c,y+e),fill=COL[col])
        def dot(a,b,rr,col):
            d.ellipse((x+a-rr,y+b-rr,x+a+rr,y+b+rr),fill=COL[col])
        return poly,line,box,dot
    for i in range(4):
        p,l,r,o=tile(i,'suit')
        if i<2:
            p([(0,43),(17,39),(26,83),(23,127),(0,127)],'dark')
            p([(127,44),(113,43),(100,82),(104,127),(127,127)],'dark')
            l([(17,22),(40,30),(64,35),(83,29),(107,22)],'seam',2)
            l([(15,24),(39,32),(64,37),(83,31),(107,24)],'trim',1)
            l([(43,8),(54,24),(64,27),(74,23),(84,9)],'trim',2)
            l([(63,19),(64,89),(65,126)],'edge',2)
            if i==0:
                r(60,22,68,30,'plate');r(53,72,74,88,'dark')
                l([(53,72),(74,72)],'trim',1)
            else:
                l([(15,75),(40,81),(60,77),(96,81),(113,74)],'dark',1)
        else:
            p([(0,15),(37,26),(94,21),(127,29),(127,36),(68,42),(0,30)],'dark')
            p([(0,54),(28,62),(64,53),(103,59),(127,57),(127,64),(92,73),(0,62)],'trim')
            p([(0,89),(42,82),(77,91),(110,77),(127,81),(127,91),(49,98),(0,94)],'dark')
            for x in (14,111):l([(x,0),(x+4,57),(x/2+22,101)],'edge',1)
    for i in (4,5):
        p,l,r,o=tile(i,'slate')
        l([(60,3),(63,36),(64,54),(59,63)],'slatelo',2)
        l([(64,7),(67,35),(67,52)],'slatehi',1)
        for right in (False,True):
            mir=lambda p:[(127-x,y) if right else (x,y) for x,y in p]
            p(mir([(0,11),(13,20),(20,49),(11,75),(0,82)]),'slatelo')
            p(mir([(2,77),(22,71),(44,77),(33,82),(10,86)]),'slatelo')
            p(mir([(5,96),(17,89),(31,98),(47,100),(29,102),(10,102)]),'slatehi')
            p(mir([(2,116),(23,106),(40,112),(31,117),(15,123)]),'slatelo')
            l(mir([(7,14),(13,34),(16,52),(11,73)]),'burgundy',3)
            l(mir([(26,43),(43,50),(43,62),(27,58),(26,43)]),'slatelo',2)
            l(mir([(26,43),(43,49)]),'slatehi',1)
    p,l,r,o=tile(6,'cuff')
    p([(0,78),(35,58),(81,69),(127,61),(127,87),(68,94),(0,99)],'cloth')
    l([(0,45),(42,38),(81,53),(127,46)],'trim',3)
    l([(0,103),(32,97),(84,101),(127,94)],'slatelo',4)
    for i in (7,8):
        p,l,r,o=tile(i,'edge')
        for y in (18,43,72,96):
            r(0,y,127,y+7,'strap');l([(0,y),(127,y)],'bevel',2)
            if i==7:
                r(51,y,72,y+7,'steel');r(54,y+1,68,y+6,'dark')
                l([(48,y+1),(48,y+5)],'burgundy',2)
        r(0,117,127,127,'sole')
        l([(0,117),(127,117)],'plate',2)
    p,l,r,o=tile(9,'edge')
    p([(5,13),(118,13),(126,32),(119,97),(109,114),(20,116),(6,101)],'plate')
    p([(5,13),(116,13),(125,32),(16,30)],'bevel')
    for y in (42,58,73,92):l([(12,y),(111,y-1)],'dark',3)
    for x in (20,38,88,108):
        l([(x,33),(x,98)],'trim',1)
    for x in (16,113):
        for y in (22,102):o(x,y,2,'steel')
    p,l,r,o=tile(10,'pouch')
    p([(7,11),(119,10),(118,42),(98,54),(24,51),(8,40)],'pouchlight')
    l([(8,41),(28,53),(98,55),(118,42)],'edge',3)
    for x in (19,105):
        l([(x,55),(x,115)],'trim',1)
        o(x,37,3,'steel');o(x,111,2,'dust')
    r(57,30,69,47,'strap');r(59,35,67,42,'steel')
    p,l,r,o=tile(11,'edge')
    p([(13,16),(104,11),(118,30),(109,111),(81,123),(36,123),(17,109),(7,34)],'plate')
    p([(16,16),(104,11),(118,30),(102,36),(22,39),(7,34)],'bevel')
    l([(25,42),(35,103),(91,103),(103,43)],'edge',3)
    for x in (27,103):o(x,43,2,'steel')
    p,l,r,o=tile(12,'cloak')
    p([(0,22),(43,33),(88,14),(127,22),(127,31),(91,30),(42,58),(0,33)],'cloak_dark')
    p([(0,67),(40,84),(81,44),(127,44),(127,52),(80,55),(40,96),(0,82)],'cloak_light')
    r(0,104,127,121,'burgundy');l([(0,105),(127,105)],'cloth',2)
    r(0,122,127,127,'cloak_dark');l([(0,36),(32,45),(46,40)],'trim',1)
    p,l,r,o=tile(13,'cloak')
    p([(0,15),(33,23),(67,14),(99,25),(127,15),(127,28),(96,35),(67,27),(31,34),(0,26)],'cloak_dark')
    p([(0,69),(38,78),(65,69),(100,79),(127,70),(127,80),(99,90),(66,80),(39,89),(0,81)],'cloak_dark')
    l([(1,66),(38,76),(65,67),(100,77),(126,68)],'cloak_light',3)
    p,l,r,o=tile(14,'strap')
    r(2,4,126,26,'edge');l([(1,6),(126,6)],'plate',2)
    for x in (15,42,70,102):
        p([(x,50),(x+16,48),(x+18,82),(x+2,87)],'plate')
        l([(x,51),(x+16,49)],'bevel',1)
    for j,k in enumerate(rig.SWATCH):
        x=384+(j%4)*28;y=384+(j//4)*28
        d.rectangle((x,y,x+27,y+27),fill=COL[k])
    # Additional controlled material chips in the unused strip below the atlas pads.
    for k,name in enumerate(('visordark','visormid','visorhi','burgundy','cloak','cloak_dark','cloak_light','slate','cuff','dust')):
        x=384+12*k
        d.rectangle((x,496,x+10,509),fill=COL[name])
    # Sewn shoulder badge, on its own tiny chart outside clothing swatches.
    d.rectangle((501,384,511,398),fill=COL['visordark'])
    d.rectangle((502,385,510,397),fill=COL['burgundy'])
    d.line((504,389,508,394),fill=COL['dust'])
    d.line((508,389,504,394),fill=COL['dust'])
    im.save(out/'operator_atlas.png',optimize=True)

CHIPS=('visordark','visormid','visorhi','burgundy','cloak','cloak_dark','cloak_light','slate','cuff','dust')
def swatch(name,n):
    if name in CHIPS:
        return np.tile(((389+12*CHIPS.index(name))/512,502/512),(n,1))
    return rig.flat(name,n)

def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)

class Builder(rig.Builder):
    def __init__(self,b,name):
        super().__init__(b,name);self.name=name
        self.zone_trees={}
    def patch(self,xyz,tri,tex,zone='torso',normal_hint=None):
        p=np.array(xyz,dtype=float)
        f=np.asarray(tri,dtype=np.int64)
        if normal_hint is not None:
            n=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
            missing=n@np.array(normal_hint)<0
            f[missing]=f[missing][:,[0,2,1]]
        if isinstance(tex,str):tex=swatch(tex,len(p))
        u=np.asarray(tex,dtype=float)
        n=len(self.p)
        self.p.extend(p); self.u.extend(u); self.tri.extend((f+n).tolist())
        if zone=='head':
            # All helmet pieces follow the rigid head height channels, never a chin profile.
            mask=self.b.y>1.51
            for k,data in self.b.s.items():
                v=np.median(data['POSITION'][mask],axis=0) if k.startswith('Height') else np.zeros(3)
                self.d[k].extend(np.tile(v,(len(p),1)))
            return
        # Transfer deformation from nearby body vertices in the same anatomic zone.
        if zone not in self.zone_trees:
            b=self.b
            maps={'torso':(abs(b.x)<.152)&(b.y>1.02)&(b.y<1.43),
                  'hip':(abs(b.x)<.22)&(b.y>.835)&(b.y<1.09),
                  'legs':(abs(b.x)<.22)&(b.y>.22)&(b.y<.94),
                  'feet':(abs(b.x)<.23)&(b.y<.30),
                  'arms':(abs(b.x)>.15)&(b.y>.81)&(b.y<1.38),
                  'cloak':(abs(b.x)<.145)&(b.y>1.1)&(b.y<1.44)}
            unique=np.flatnonzero(maps[zone])
            _,idx=np.unique(b.p[unique].round(6),return_index=True,axis=0)
            unique=unique[idx]
            self.zone_trees[zone]=(unique,cKDTree(b.p[unique]))
        ids,tree=self.zone_trees[zone]
        dist,i=tree.query(p,k=min(5,len(ids)))
        w=1/np.maximum(dist,.007)**3
        w/=w.sum(axis=1,keepdims=True)
        for k,data in self.b.s.items():
            v=np.einsum('nk,nkc->nc',w,data['POSITION'][ids[i]])
            if zone=='cloak' and k.startswith(('ChestUp','ChestDown','Bust')):
                # Do not bend the rigid seam with breast motion; keep a light breast-length follow.
                v*=.53
            self.d[k].extend(v)
    def finish_small(self):
        name,a,tri,morph=self.finish()
        # Keep PSX normals at the neutral facets; only position morphs are needed
        # for silhouette fidelity, which also avoids duplicating many streams.
        for k in list(morph):
            del morph[k]['NORMAL']
        # UV seams and hard edges intentionally kept split; weld only exact matches.
        cols=np.column_stack([*a.values(),*(d['POSITION'] for d in morph.values())])
        _, at, dedup=np.unique(np.round(cols,6),axis=0,return_index=True,return_inverse=True)
        a={key:v[at].astype(np.float32) for key,v in a.items()}
        morph={k:{'POSITION':d['POSITION'][at].astype(np.float32)} for k,d in morph.items()}
        return name,a,dedup[tri],morph

def strip(o,rows,tile,zone,reverse=False,colors=None):
    p=np.asarray(rows,dtype=float)
    r,c=p.shape[:2]
    w=np.tile(np.linspace(0,1,c),(r,1))
    v=np.tile(np.linspace(0,1,r)[:,None],(1,c))
    uv=rig.tile_uv(tile,w.ravel(),v.ravel())
    tri=[]
    for a in range(r-1):
        for b in range(c-1):
            i=a*c+b;j=i+c
            tri.extend(((i,j,i+1),(i+1,j,j+1)))
    o.patch(p.reshape(-1,3),np.asarray(tri)[:,::-1] if reverse else tri,uv,zone)

def ring_piece(o,rings,steps,tile,zone,cap=True, center_x=0):
    """Perimeter: (height, center depth, x radius, z radius)."""
    th=np.linspace(0,2*np.pi,steps+1)
    rows=np.array([[ (center_x+rx*np.sin(a),y,z+rz*np.cos(a)) for a in th] for y,z,rx,rz in rings])
    strip(o,rows,tile,zone,reverse=True)
    if cap:
        for i,hint in ((0,(0,-1,0)),(-1,(0,1,0))):
            p=rows[i,:-1]
            uv=rig.tile_uv(tile,.5+(p[:,0]-center_x)/(2*rings[i][2]),.5+(p[:,2]-rings[i][1])/(2*rings[i][3]))
            o.patch(p,rig.fan(len(p)),uv,zone,normal_hint=hint)

def torso_panel(o,cx,y,w,h,tile,depth=.035,block=.016, zone='torso',back=False):
    o.panel(rig.octagon(cx,y,w,h,.17),zone,tile,rise=block,wall=.009,
            gap=depth,back=back,bevel=.82,soft=.0018)

def shallow_plate(o,points,face,wall,zone,back=(0,0,1)):
    """Solid profile with a slender inset face; define front normal for winding."""
    pts=np.array(points,dtype=float)
    ctr=pts.mean(axis=0)
    outer=pts-np.array(back)*.011
    n=len(pts)
    for i in range(n):
        j=(i+1)%n
        pp=pts[[i,j]]
        edge_out=unit(np.r_[((pp.mean(axis=0)-ctr)[:2]),0.])
        o.patch(np.r_[outer[[i,j]], pp],[(0,1,2),(1,3,2)],wall,zone,normal_hint=edge_out)
    inset=ctr+(pts-ctr)*.86
    uv=np.asarray(face,dtype=float) if not isinstance(face,str) else face
    o.patch(inset,rig.fan(n),uv,zone,normal_hint=back)
    for i in range(n):
        j=(i+1)%n
        o.patch(np.r_[pts[[i,j]],inset[[i,j]]],[(0,1,2),(1,3,2)],wall,zone,normal_hint=back)

def cap_band(o,y,zc,rx,rz,span,zone,tile,center_x=0):
    ring_piece(o,[(y-span*.5,zc,rx*.97,rz*.97),(y+span*.5,zc,rx,rz)],10,tile,zone,False,center_x)

def cloth_shell(o,dist,pad,tile,arm_mapped=False,plate_wrap=None):
    b=o.b
    dist=np.asarray(dist)
    off=np.broadcast_to(pad,(len(b.p),))
    selection=np.all(dist>=0,axis=0)
    lo=float(b.y[selection].min()) if selection.any() else .83
    hi=float(b.y[selection].max()) if selection.any() else 1.38
    padded=b.p+b.normal*off[:,None]
    for f in b.t:
        if np.any(np.all(dist[:,f]<-1e-7,axis=1)):
            continue
        w=np.eye(3)
        for cut in dist[:,f]:
            w=rig.clip(w,cut)
            if len(w)<3: break
        if len(w)<3: continue
        w=np.asarray(w);rest=w@b.p[f]; q=w@padded[f]
        front=np.mean(rest[:,2])>.010
        if plate_wrap is not None:
            low,high=plate_wrap
            u=.5+(rest[:,2]-.010)*8
            v=(w@b.raw[f]-low)/(high-low)
            chart=tile
        elif arm_mapped and np.mean(b.raw[f])>60:
            u=.5+(rest[:,2]-.010)*8
            v=(w@b.raw[f]-62)/87
            chart=2+int(not front)
        else:
            u=.5+rest[:,0]/.47
            v=(hi-rest[:,1])/max(.08,hi-lo)
            chart=tile if tile in (9,13,14) else tile+int(not front)
        o.append(q,rig.tile_uv(chart,u,v),rig.fan(len(q)),np.tile(f,(len(q),1)),w,w@off[f])

def helmet(o):
    # Closed faceted shell, swept brow, compact black chin. Hair is hidden by the item.
    rings=[
          (1.411,.024,.063,.084),
          (1.450,.028,.089,.119),
          (1.505,.020,.111,.128),
          (1.565,.015,.119,.139),
          (1.627,.015,.111,.123),
          (1.670,.019,.089,.091),
          (1.698,.012,.054,.053)]
    ring_piece(o,rings,12,13,'head')
    # The visor is opaque muted burgundy, broad on its wings and swept down
    # into the jaw channel. The upper grey brow intentionally cuts deep into the V.
    def panel(points,tag):
        a=np.array(points,dtype=float)
        o.patch(a,rig.fan(len(a)),tag,'head',normal_hint=(0,0,1))
    def paired(points,tag):
        for sg in (-1,1):
            panel([(sg*x,y,z) for x,y,z in points],tag)
    panel([(-.104,1.557,.099),(-.083,1.501,.120),(-.044,1.481,.143),(0,1.454,.133),
           (.044,1.481,.143),(.083,1.501,.120),(.104,1.557,.099),(.066,1.545,.150),(0,1.526,.153),(-.066,1.545,.150)],'edge')
    # Panels split at the center ridge so the burgundy stays out in front of the shell.
    paired([(0,1.514,.159),(.060,1.551,.150),(.099,1.567,.108),(.090,1.528,.125),
            (.061,1.503,.143),(.030,1.474,.144),(0,1.466,.143)],'visormid')
    paired([(0,1.514,.161),(.062,1.553,.152),(.100,1.567,.110),(.098,1.558,.117),
            (.058,1.544,.153),(0,1.502,.162)],'visorhi')
    paired([(0,1.506,.163),(.041,1.506,.155),(.030,1.474,.146),(0,1.466,.145)],'visordark')
    panel([(-.081,1.590,.111),(-.047,1.612,.134),(.047,1.612,.134),(.081,1.590,.111),
           (.060,1.550,.154),(0,1.514,.166),(-.060,1.550,.154)],'plate')
    paired([(.043,1.613,.131),(.082,1.590,.113),(.061,1.553,.158),(.032,1.581,.157)],'bevel')
    panel([(-.038,1.471,.137),(0,1.466,.147),(.038,1.471,.137),(.042,1.451,.130),
           (.021,1.439,.111),(-.021,1.439,.111),(-.042,1.451,.130)],'edge')
    paired([(.045,1.496,.143),(.089,1.531,.129),(.105,1.521,.113),
            (.090,1.482,.109),(.042,1.455,.133),(.024,1.466,.148)],'plate')
    paired([(.044,1.499,.143),(.088,1.534,.127),(.104,1.524,.116),(.091,1.516,.130),(.036,1.488,.153)],'bevel')
    panel([(-.047,1.673,.093),(.047,1.673,.093),(.060,1.647,.126),(.042,1.626,.145),
           (-.042,1.626,.145),(-.060,1.647,.126)],'plate')
    panel([(-.033,1.658,.114),(.033,1.658,.114),(.039,1.642,.133),(.025,1.636,.141),
           (-.028,1.636,.141),(-.039,1.641,.132)],'edge')
    panel([(-.024,1.653,.125),(.024,1.653,.125),(.031,1.646,.132),(-.031,1.646,.132)],'bevel')
    panel([(-.051,1.486,.151),(-.035,1.461,.154),(-.038,1.438,.136),(-.023,1.423,.125),
           (.023,1.423,.125),(.038,1.438,.136),(.035,1.461,.154),(.051,1.486,.151),
           (0,1.469,.168)],'edge')
    panel([(-.029,1.460,.158),(.029,1.460,.158),(.026,1.444,.144),(.018,1.434,.133),
           (-.018,1.434,.133),(-.026,1.444,.144)],'plate')
    # Radio/hinge-shaped decorative ear pods on both sides; remain cosmetic.
    for sg in (-1,1):
        phase=np.linspace(0,2*np.pi,8,endpoint=False)+np.pi/8
        cy=1.529;cz=-.002
        def ring(x,ry,rz):
            return np.column_stack((np.full(len(phase),sg*x),cy+ry*np.sin(phase),cz+rz*np.cos(phase)))
        a,b,c=ring(.101,.052,.058),ring(.129,.044,.051),ring(.136,.034,.040)
        for i in range(8):
            j=(i+1)%8
            for v,w,col in ((a,b,'edge'),(b,c,'bevel')):
                p=np.array([v[i],v[j],w[i],w[j]])
                h=np.array([sg,0,(p[:,2].mean()-cz)*4]);o.patch(p,[(0,1,2),(1,3,2)],col,'head',h)
        o.patch(c,rig.fan(8),'plate','head',(sg,0,0))
        o.patch([(sg*.137,1.547,-.036),(sg*.137,1.551,.025),(sg*.137,1.539,.038),(sg*.137,1.531,-.040)],
                [(0,1,2),(0,2,3)],'burgundy','head',(sg,0,0))
    # Raised crown rails follow the tops rather than a separate bulky appendage.
    for sg in (-1,1):
        P=lambda seq:[(sg*x,y,z) for x,y,z in seq]
        for base,cap,col in [
            ([(.051,1.681,-.048),(.079,1.661,-.035),(.099,1.620,-.041),(.087,1.632,-.071)],
             [(.051,1.687,-.053),(.079,1.667,-.04),(.099,1.626,-.046),(.087,1.638,-.076)],'trim'),
            ([(.053,1.679,.065),(.079,1.663,.053),(.096,1.618,.063),(.074,1.631,.086)],
             [(.053,1.686,.071),(.079,1.670,.059),(.096,1.625,.069),(.074,1.638,.092)],'bevel')]:
            o.patch(P(cap),[(0,1,2),(0,2,3)],col,'head',(sg,.8,.15))
            p=np.r_[P(base),P(cap)]
            for i in range(4):
                j=(i+1)%4;o.patch(p[[i,j,4+i,4+j]],[(0,1,2),(1,3,2)],'edge','head')
    # Rear seam plates and trim.
    for sg in (-1,1):
        p=[(sg*.025,1.493,-.113),(sg*.084,1.491,-.095),(sg*.089,1.514,-.101),
           (sg*.068,1.537,-.126),(sg*.022,1.534,-.131)]
        o.patch(p,rig.fan(len(p)),'trim','head',(0,0,-1))

def cape(o):
    # Cowl layers around the upright shirt collar; front zipper stays obscured
    # until the cloak is removed. Main shape falls on the wearer's right.
    ring_piece(o,[(1.365,.020,.104,.126),(1.392,.013,.102,.110),(1.407,.004,.093,.097),
                  (1.440,.006,.073,.073)],12,13,'torso',False)
    # Center points are gently cambered to suggest weight; the red diagonal
    # belongs to the same surface, not another clipping decal mesh.
    front=[
        [(-.172,1.346,.060),(-.125,1.359,.125),(-.065,1.360,.151),(.006,1.371,.159),(.069,1.386,.129),(.107,1.390,.091),(.149,1.359,.054)],
        [(-.214,1.297,.046),(-.173,1.312,.124),(-.109,1.318,.177),(-.050,1.342,.180),(.015,1.363,.162),(.078,1.373,.144),(.145,1.350,.065)],
        [(-.252,1.222,.031),(-.198,1.253,.130),(-.144,1.280,.190),(-.081,1.308,.203),(-.014,1.340,.184),(.064,1.356,.150),(.141,1.340,.083)],
        [(-.268,1.169,.024),(-.217,1.214,.106),(-.157,1.249,.191),(-.098,1.276,.208),(-.012,1.316,.195),(.065,1.339,.156),(.143,1.326,.087)],
        [(-.279,1.145,.012),(-.229,1.183,.088),(-.169,1.222,.178),(-.107,1.257,.199),(-.014,1.296,.188),(.062,1.325,.151),(.143,1.317,.072)] ]
    rear=[
        [(-.172,1.346,.060),(-.130,1.367,-.046),(-.069,1.382,-.099),(.010,1.394,-.114),(.066,1.387,-.084),(.117,1.370,-.043),(.149,1.359,.054)],
        [(-.220,1.286,.019),(-.172,1.301,-.103),(-.102,1.324,-.125),(-.015,1.349,-.127),(.077,1.366,-.095),(.125,1.359,-.041),(.145,1.350,.065)],
        [(-.257,1.234,.002),(-.209,1.241,-.108),(-.164,1.269,-.140),(-.095,1.310,-.142),(-.028,1.338,-.134),(.067,1.367,-.094),(.141,1.340,.083)],
        [(-.273,1.157,-.036),(-.219,1.197,-.141),(-.167,1.232,-.155),(-.112,1.275,-.155),(-.039,1.323,-.141),(.052,1.353,-.094),(.143,1.326,.087)],
        [(-.292,.930,-.079),(-.253,1.066,-.127),(-.187,1.174,-.151),(-.132,1.228,-.148),(-.056,1.280,-.133),(.042,1.335,-.091),(.143,1.317,.072)]]
    def surface(rows,flip=False):
        pp=np.asarray(rows)
        c=pp.shape[1]
        # Insert a hem UV cross-section following the cloth in world units;
        # the stripe stays thin even where the cape falls farther on one side.
        span=pp[-1]-pp[-2]
        pre=pp[-1]-span*np.clip(.022/np.maximum(np.linalg.norm(span,axis=1),1e-6),.08,.8)[:,None]
        pp=np.r_[pp[:-1],pre[None],pp[-1:]]
        vals=[0,.22,.46,.69,.805,1]
        tri=[]
        for i in range(len(pp)-1):
            for j in range(c-1):
                k=i*c+j;l=k+c;tri.extend([(k,l,k+1),(k+1,l,l+1)])
        xyz=pp.reshape(-1,3)
        uv=rig.tile_uv(12,np.tile(np.linspace(0,1,c),len(pp)),np.repeat(vals,c))
        o.patch(xyz,tri,uv,'cloak',normal_hint=(0,0,-1 if flip else 1))
    start=len(o.p)
    surface(front)
    armoured_clearance(o,start,len(o.p))
    surface(rear,True)
    # Join the near edge and cap the left collar so the cloak is never a floating sheet.
    for i in range(4):
        p=[front[i][0],front[i+1][0],rear[i][0],rear[i+1][0]]
        o.patch(p,[(0,1,2),(1,3,2)],'cloak_dark','cloak',normal_hint=(-1,0,0))


def armoured_clearance(o, start, end):
    # Sample the same vest geometry at the cape's chest points. Only lift
    # the front layer where cloth would otherwise sink into the outer vest.
    # Anchor the separate fit to its own body; keep rear/cowl/hem untouched.
    fitted=hasattr(o,'fit_p')
    vest=type(o)(o.b,o.male,o.pairs,'chest_armor') if fitted else Builder(o.b,'chest_armor')
    webbing_plate(vest)
    tri=np.asarray(vest.tri)
    banks=[(o.p,o.d,vest.p,vest.d)]
    if fitted:banks.append((o.fit_p,o.fit_d,vest.fit_p,vest.fit_d))
    shifts=('BustMinus','BustPlus')
    for cloth, morph, shell, shell_morph in banks:
        p=np.asarray(cloth[start:end]).copy()
        target=np.asarray(shell)
        def cover(pos, volume):
            v=volume[tri]
            edge=v[:,1:,:2]-v[:,:1,:2]
            den=edge[:,0,0]*edge[:,1,1]-edge[:,0,1]*edge[:,1,0]
            ok=np.abs(den)>1e-9
            v=v[ok];edge=edge[ok];den=den[ok]
            out=pos[:,2].copy()
            for i,q in enumerate(pos):
                if q[1]<1.205 or abs(q[0])>.16 or q[2]<.07:continue
                x,y=(q[:2]-v[:,0,:2]).T
                u=(x*edge[:,1,1]-y*edge[:,1,0])/den
                w=(y*edge[:,0,0]-x*edge[:,0,1])/den
                good=(u>=-.005)&(w>=-.005)&((u+w)<=1.005)
                if good.any():
                    z=v[:,0,2]+u*(v[:,1,2]-v[:,0,2])+w*(v[:,2,2]-v[:,0,2])
                    taper=min(1,(q[1]-1.205)/.035)
                    out[i]+=np.clip(z[good].max()+.008-q[2],0,.038)*taper
            return out
        base=cover(p,target)
        for name in shifts:
            if name not in morph:continue
            v=np.asarray(morph[name][start:end]).copy()
            grown=target+np.asarray(shell_morph[name])
            v[:,2]=cover(p+v,grown)-base
            morph[name][start:end]=list(v)
        p[:,2]=base
        cloth[start:end]=list(p)

def field_top(o):
    b=o.b;x,y,z,r=b.x,b.y,b.z,b.raw;S=rig.smooth; au=abs(x)
    arm=S(r,48,71)
    sleeves=S(r,65,97)*(1-S(r,121,145))
    # Silhouette is close through torso and bunched at rolled sleeves, as on the turnaround.
    pad=.010+.013*sleeves+.006*S(y,.98,1.03)*(1-S(y,1.06,1.12))
    cloth_shell(o,(np.maximum(y-.981,(arm-.46)*.32),1.412-y,146-r),pad,0,arm_mapped=True)
    # Roll the cuffs instead of carrying the sleeve to the wrist.
    cloth_shell(o,(r-128,150-r,au-.210),.020,tile=6,plate_wrap=(128,150))
    # Taller stand collar has a narrow front notch. Blend with the existing neckline by overlap.
    th=np.linspace(-2.965,2.965,13)
    rs=[(1.388,.012,.063,.072),(1.420,.007,.064,.069),(1.449,.008,.060,.065)]
    rows=np.array([[(rx*np.sin(a),yy- (.013*abs(np.sin(a/2)) if i else 0),zc-rz*np.cos(a)) for a in th] for i,(yy,zc,rx,rz) in enumerate(rs)])
    strip(o,rows,1,'torso',reverse=True)
    # Keep the squared, stitched badge on the sleeve's *side* plane.
    for sg in (-1,1):
        center=b.p[b.t].mean(axis=1)
        faces=b.t[(center[:,0]*sg>.125)&(center[:,0]*sg<.259)&(center[:,1]>1.19)]
        yz=b.p[faces][:,:,[2,1]]
        mats=np.transpose(yz[:,1:]-yz[:,:1],(0,2,1))
        valid=np.abs(np.linalg.det(mats))>1e-9
        yz,faces,mats=yz[valid],faces[valid],np.linalg.inv(mats[valid])
        points=np.array([(-.023,1.239),(.021,1.237),(.022,1.284),(-.021,1.286),(-.001,1.262)])
        src=[];w=[];p=[]
        for q in points:
            a=np.einsum('nij,nj->ni',mats,q-yz[:,0])
            a=np.c_[1-a.sum(axis=1),a]
            depths=sg*np.sum(a*b.p[faces,0],axis=1)
            good=np.flatnonzero(a.min(1)>=-.00001)
            if len(good):
                i=good[np.argmax(depths[good])]
            else:
                a=np.maximum(a,0);a/=a.sum(axis=1,keepdims=True)
                approx=np.einsum('ni,nic->nc',a,yz)
                i=(np.square(approx-q).sum(axis=1)-.00001*depths).argmin()
            anchor=a[i]@b.p[faces[i]]
            # Match the padded shell with a 2–3 mm sewing allowance.
            lifted=.012+.013*rig.smooth(a[i]@b.raw[faces[i]],65,97)
            p.append((anchor[0]+sg*lifted,q[1],q[0]))
            src.append(faces[i]);w.append(a[i])
        p=np.asarray(p);idx=np.array(((0,1,4),(1,2,4),(2,3,4),(3,0,4)))
        if np.cross(p[1]-p[0],p[2]-p[0])[0]*sg<0:idx=idx[:,::-1]
        uv=np.array(((502,397),(510,397),(510,385),(502,385),(506,391)))/512
        o.append(p,uv,idx,np.asarray(src),np.asarray(w),np.zeros(len(p)))

def field_bottom(o):
    b=o.b;x,y,z,r=b.x,b.y,b.z,b.raw;S=rig.smooth;a=abs(x)
    knee=S(y,.435,.48)*(1-S(y,.552,.624))
    calf=S(y,.235,.323)*(1-S(y,.419,.486))
    # Pants end under the armored boot cuff rather than keeping a stock shoe shape.
    cloth_shell(o,(y-.219,1.050-y,.207-a),.012+.016*calf+.007*knee,tile=4)
    # Soft sewn pockets are part of the pants. They sit farther down and
    # flatter than the removable equipment cases.
    for sg in (-1,1):
        torso_panel(o,sg*.141,.794,.073,.128,10,.015,.008,'legs')

def vest_pouch(o,cx):
    # These cases should hang upright, not inherit the convex side profile
    # of the wearer. Use one morph anchor for the whole silhouette.
    points=rig.octagon(cx,1.125,.051,.092,.13)
    uv=rig.tile_uv(10,(points[:,0]-points[:,0].min())/np.ptp(points[:,0]),
                   (points[:,1].max()-points[:,1])/np.ptp(points[:,1]))
    outer=np.c_[points,.158+(points[:,1]-1.11)*.07]
    back=outer.copy();back[:,2]-=.031
    inner=outer.mean(axis=0)+(outer-outer.mean(axis=0))*.89
    inner[:,2]+=.005
    anchor=o.b.anchors([(cx,1.121)],"torso")[0]
    f,w=anchor
    at=len(o.p)
    o.patch(inner,rig.fan(len(inner)),uv,'torso',(0,0,1))
    for i in range(len(points)):
        j=(i+1)%len(points)
        sides=np.array([back[i],back[j],outer[i],outer[j]])
        edge=sides.mean(axis=0)-outer.mean(axis=0);edge[2]=0
        o.patch(sides,[(0,1,2),(1,3,2)],'edge','torso',edge)
        o.patch(np.array([outer[i],outer[j],inner[i],inner[j]]),
                [(0,1,2),(1,3,2)],'pouchlight','torso',(0,0,1))
    for k,data in o.b.s.items():
        d=w@data['POSITION'][f]
        o.d[k][at:]=[d.copy() for _ in o.p[at:]]


def webbing_plate(o):
    b=o.b;a=abs(b.x);y=b.y;z=b.z; S=rig.smooth
    # Body-con matte padded vest shell; visible through front opening and around the flanks.
    cloth_shell(o,(y-1.039,1.357-y,.138-a),.014,tile=9)
    # Webbing curves over each shoulder. Front/back triangles follow garment morphs.
    for sg in (-1,1):
        path=np.array([[sg*.070,1.070,.124],[sg*.086,1.204,.179],[sg*.095,1.295,.138],[sg*.099,1.336,.074],
                       [sg*.095,1.372,.027],[sg*.084,1.340,-.047],[sg*.075,1.252,-.076],[sg*.066,1.094,-.073]])
        width=np.array([.019,.017,.018,.018,.018,.016,.015,.014])
        rows=np.stack((path-np.c_[width,np.zeros(len(width)),np.zeros(len(width))],path+np.c_[width,np.zeros(len(width)),np.zeros(len(width))]),axis=1)
        strip(o,rows,9,'torso')
    for cx in (-.058,0,.058):
        vest_pouch(o,cx)
    # Back plate has a low silhouette and muted ribbon seams.
    torso_panel(o,0,1.198,.171,.195,9,.016,.009,back=True)

def utility_belt(o):
    b=o.b;x,y,z,r=b.x,b.y,b.z,b.raw
    cloth_shell(o,(y-.974,1.043-y,.169-abs(x)),.038,tile=9)
    torso_panel(o,0,1.010,.071,.047,11,.043,.020,'legs')
    for sg in (-1,1):
        torso_panel(o,sg*.113,.978,.062,.085,10,.036,.026,'legs')
        torso_panel(o,sg*.113,.977,.072,.080,10,.031,.019,'legs',True)
        torso_panel(o,sg*.072,1.014,.032,.041,10,.043,.015,'legs')

def leg_kit(o):
    b=o.b;x,y,z,r=b.x,b.y,b.z,b.raw
    S=rig.smooth; a=abs(x)
    # Two short straps per leg; they follow thigh and hip sliders individually.
    for yy in (.830,.759):
        cloth_shell(o,(y-(yy-.013),yy+.015-y,a-.034,.224-a),.015,tile=9)
    for sg in (-1,1):
        torso_panel(o,sg*.154,.801,.060,.139,10,.022,.024,'legs')
        torso_panel(o,sg*.102,.517,.108,.156,11,.019,.020,'legs')
        cloth_shell(o,(y-.474,.55-y,a-.034,.217-a),.015,tile=9)
        torso_panel(o,sg*.091,.829,.030,.033,11,.020,.010,'legs')

def gloves(o):
    b=o.b;x,y,z,r=b.x,b.y,b.z,b.raw
    a=abs(x)
    # The fingers remain uncovered. Use the UV shell on real hand mesh so
    # flexion and Standing Idle remain inherited from the body.
    cloth_shell(o,(r-199,236-r,a-.332),.007,tile=14,plate_wrap=(199,236))
    cloth_shell(o,(r-193,207-r,a-.328),.012,tile=14,plate_wrap=(193,207))

def boots(o):
    b=o.b;x,y,z,r=b.x,b.y,b.z,b.raw;S=rig.smooth
    cuff=S(y,.205,.243)*(1-S(y,.255,.280))
    outsole=(1-S(y,.012,.073))*.018
    cloth_shell(o,(.285-y,.220-abs(x)),.016+.014*cuff+outsole,tile=7)
    for level in (.149,.219):
        cloth_shell(o,(y-(level-.011),level+.016-y,.220-abs(x)),.025,tile=7)
    # Square, layered toe guards and rear heel blocks enlarge only the actual silhouette.
    for sg in (-1,1):
        p=[
           (sg*.052,.026,.132),(sg*.128,.026,.143),(sg*.143,.024,.112),
           (sg*.134,.026,.052),(sg*.053,.026,.047),(sg*.037,.026,.084)]
        q=np.array(p,dtype=float); hi=q.copy(); hi[:,1]+=.020;hi[:,2]-=.004
        o.patch(hi,rig.fan(len(hi)),'plate','feet',(0,1,0))
        for i in range(len(p)):
            j=(i+1)%len(p)
            v=np.array([q[i],q[j],hi[i],hi[j]])
            h=v.mean(axis=0)-np.r_[q[:,0].mean(),v[:,1].mean(),q[:,2].mean()]
            o.patch(v,[(0,1,2),(1,3,2)],'edge','feet',h)

# The helmet has one separate shared master (cloaked_operator_helmet.py).
PARTS={'cloak':cape,'chest_armor':webbing_plate,'top':field_top,
       'bottom':field_bottom,'waist':utility_belt,'legs':leg_kit,'hands':gloves,'shoes':boots}

def main(out=OUT):
    out.mkdir(parents=True,exist_ok=True)
    atlas(out)
    body=rig.Body(mesh(read(ASSETS,'female_body')))
    for slot,build in PARTS.items():
        obj=Builder(body,slot)
        build(obj)
        record=obj.finish_small()
        emit(out,slot,[record],True)
        path=out/(slot+'.gltf')
        d=json.loads(path.read_text())
        d['asset']['generator']='CharStudio cloaked operator female build'
        d['images'][0]['uri']='operator_atlas.png'
        d['textures'][0]['sampler']=0
        d['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
        d['materials'][0]['name']='Cloaked operator: painted slate and burgundy'
        d['materials'][0]['doubleSided']=slot in ('cloak','top','hands')
        path.write_text(json.dumps(d,separators=(',',':'))+'\n')
        print(slot,len(record[1]['POSITION']),len(record[2]),len(record[3]),(out/(slot+'.bin')).stat().st_size)

if __name__=='__main__':
    main()
