"""Construct the three Parade Officer pieces without modifying the shared rig."""
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
from transplant_head import read,mesh,emit,norm
from fit_wip_headgear import front_depth
from w115_charcoal import Body,Builder,tile_uv,clip,fan,flat,smooth,SWATCH
PREFIX='w115_classic_parade_'
P={
 'suit':'#e1d9d2','dark':'#303444','seam':'#aba5aa','trim':'#bc9257',
 'plate':'#f1e5dc','highlight':'#f8ede2','bevel':'#c8bcb7','edge':'#827c87',
 'strap':'#302d35','steel':'#bfb3a7','cloth':'#343a50','sole':'#403b41',
 'pouch':'#b45241','pouchlight':'#e8bb77'
}

def paint(key,out):
    img=Image.new('RGB',(512,512),P['suit']);d=ImageDraw.Draw(img)
    for j,c in enumerate(SWATCH):
        x=384+(j%4)*28;y=384+(j//4)*28
        d.rectangle((x,y,x+27,y+27),fill=P[c])
    def tile(i):
        x,y=(i%4)*128,(i//4)*128
        def p(coords,c):d.polygon([(x+a,y+b) for a,b in coords],fill=P.get(c,c))
        def l(coords,c,w=1):d.line([(x+a,y+b) for a,b in coords],fill=P.get(c,c),width=w,joint='curve')
        def r(a,b,c,e,k):p([(a,b),(c,b),(c,e),(a,e)],k)
        return p,l,r
    for i in range(15):
        p,l,r=tile(i)
        if key=='tunic':
            if i in (0,1):
                # Navy yoke, angular cream princess panels and gold center.
                r(0,0,127,127,'dark')
                if i==0:
                    p([(28,31),(52,42),(62,36),(65,36),(76,42),(99,33),(108,52),
                       (86,94),(91,127),(36,127),(41,94),(18,53)],'suit')
                    p([(28,35),(39,41),(29,55),(42,92),(37,111),(46,126),
                       (34,126),(36,91),(16,53)],'bevel')
                    p([(100,35),(90,43),(99,55),(85,94),(92,110),(81,125),
                       (94,126),(91,92),(111,53)],'bevel')
                    l([(29,33),(45,38),(56,40)],'trim',2);l([(72,39),(88,34),(101,32)],'trim',2)
                    r(60,2,66,127,'trim');l([(63,4),(63,127)],'pouchlight',2)
                    # Compact campaign ribbons on chest, no lettering.
                    r(72,26,92,31,'trim');r(72,34,92,38,'pouch')
                    r(78,34,83,38,'plate');r(92,26,96,31,'bevel')
                    r(53,8,56,17,'pouch');r(71,8,74,17,'pouch')
                else:
                    p([(22,34),(36,31),(63,45),(92,31),(104,34),(100,57),
                        (93,81),(98,126),(30,126),(35,82),(29,57)],'suit')
                    l([(24,33),(63,47),(103,33)],'trim',2)
                    l([(63,47),(63,122)],'seam',2)
                    l([(34,62),(44,89),(40,121)],'bevel',2)
                    l([(95,63),(83,90),(88,121)],'bevel',2)
            elif i in (2,3):
                r(0,0,127,127,'suit');r(0,0,127,42,'dark');r(0,41,127,46,'trim')
                r(0,106,127,127,'dark');r(0,101,127,106,'trim')
                p([(4,48),(19,53),(27,65),(23,74),(29,97),(10,102),(2,101)],'bevel')
                l([(87,49),(90,66),(85,88),(91,98)],'bevel',2)
                l([(24,73),(56,68),(79,73),(106,71)],'seam')
                l([(21,96),(49,96),(78,98),(104,96)],'highlight')
                r(72,113,75,118,'pouchlight')
            elif i==4:
                r(0,0,127,127,'suit')
                p([(0,53),(42,75),(35,118),(0,121)],'dark')
                p([(127,53),(85,75),(92,118),(127,121)],'dark')
                l([(0,53),(42,75)],'trim',4);l([(127,53),(85,75)],'trim',4)
                l([(41,19),(31,37),(28,54)],'seam',2);l([(87,19),(95,37),(100,54)],'seam',2)
                l([(63,0),(63,95)],'trim',3)
                r(0,119,127,127,'trim');l([(0,121),(126,121)],'pouchlight',2)
            elif i==5:
                r(0,0,127,127,'suit')
                p([(0,70),(36,85),(39,118),(0,123)],'dark')
                p([(127,70),(91,85),(88,118),(127,123)],'dark')
                l([(63,0),(63,120)],'bevel',2)
                l([(41,29),(34,47),(31,79)],'seam',2);l([(87,29),(95,47),(98,79)],'seam',2)
                r(0,119,127,127,'trim')
            elif i==6:
                r(0,0,127,127,'strap');l([(0,13),(126,13)],'edge',3);l([(0,113),(126,113)],'edge',3)
                for x in (22,107):r(x-3,9,x+3,118,'trim')
            elif i==7:
                r(0,0,127,127,'steel');r(8,8,119,119,'edge');r(15,15,111,111,'bevel');r(24,24,103,103,'seam')
                l([(9,112),(9,9),(112,9)],'highlight',6)
            elif i==8:
                r(0,0,127,127,'trim');r(14,12,113,113,'pouchlight')
                l([(17,10),(16,114),(110,114)],'edge',3)
                for y in (32,62,92):l([(15,y),(110,y)],'trim',4)
            elif i==9:
                r(0,0,127,127,'trim');l([(0,20),(127,20)],'pouchlight',4)
        elif key=='boots':
            if i in (0,1):
                r(0,0,127,127,'suit')
                r(0,2,127,13,'bevel');l([(0,10),(127,10)],'plate',2)
                for x in (40,90):
                    l([(x-11,13),(x-9,45),(x-7,72),(x-13,102)],'bevel',2)
                    l([(x+11,13),(x+9,47),(x+8,72),(x+12,100)],'highlight',2)
                    if i==0:l([(x,17),(x-1,56),(x,83),(x-8,96),(x+7,105)],'seam',2)
                    else:l([(x,19),(x-1,54),(x+1,72),(x,97)],'seam',1)
                    l([(x-11,101),(x-1,96),(x+11,101)],'bevel',2)
                r(0,116,127,127,'sole');l([(0,115),(127,115)],'bevel',2)
        elif key=='cap':
            if i==0:
                r(0,0,127,127,'suit');p([(0,127),(0,77),(59,55),(127,85),(127,127)],'bevel')
                l([(5,89),(30,61),(57,44),(79,48),(115,78)],'plate',2)
            elif i==1:
                r(0,0,127,127,'dark');l([(0,80),(63,73),(127,80)],'cloth',4)
            elif i==2:
                r(0,0,127,127,'trim');l([(0,25),(127,25)],'pouchlight',3)
    img.save(out/(PREFIX+key+'.png'),optimize=True)

class Parade(Builder):
    def __init__(self,body,key):
        super().__init__(body,key)
        self.name=PREFIX+key
    def conform(self,cuts,pad,zone):
        b=self.b
        for f in b.t:
            w=np.eye(3)
            for cut in cuts:
                w=clip(w,np.asarray(cut)[f])
                if len(w)<3:break
            if len(w)<3:continue
            w=np.array(w);s=w@b.p[f]
            local=w@pad[f]
            q=w@(b.p+b.normal*pad[:,None])[f]
            back=float(s[:,2].mean())<.004
            if zone=='belt':
                u=.5+s[:,0]/.285;v=(1.071-s[:,1])/.050;i=6
            elif zone=='boots':
                u=.5+s[:,0]/.274;v=(.314-s[:,1])/.321;i=int(back)
            elif b.raw[f].mean()>62:
                u=.5+(s[:,2]-.010)*7.8;v=(w@b.raw[f]-58)/172;i=2+int(back)
            else:
                u=.5+s[:,0]/.365;v=(1.410-s[:,1])/.377;i=int(back)
            self.append(q,tile_uv(i,u,v),fan(len(w)),np.tile(f,(len(w),1)),w,local)

    def overlay(self,p,uv,faces,reg):
        q=np.asarray(p);b=self.b
        if reg=='skirt':k=(b.y>.66)&(b.y<1.13)&(abs(b.x)<.23)
        elif reg=='belt':k=(b.y>.99)&(b.y<1.15)&(b.raw<55)
        elif reg=='boot':k=(b.y<.20)&(abs(b.x)<.23)
        else:k=(b.y>1.28)&(b.y<1.4)&(b.raw>41)&(b.raw<100)
        _,ids=cKDTree(b.p[k]).query(q,k=3)
        ids=np.flatnonzero(k)[ids]
        d=np.linalg.norm(b.p[ids]-q[:,None,:],axis=-1)
        w=1/np.maximum(d,.004)**2;w/=w.sum(-1)[:,None]
        self.append(q,uv,faces,ids,w,np.zeros(len(q)))

    def wrap(self,rings,K,region,paint_fn,interval=(-np.pi,np.pi)):
        tt=np.linspace(*interval,K+1);sn=np.sin(tt);cs=np.cos(tt)
        p=[];uv=[];t=[]
        for j,(xc,y,zc,rx,rz) in enumerate(rings):
            # Slight vertical center-front opening at bottom of split coat.
            lift=.068*np.maximum(cs,0)**37*(j/(len(rings)-1))**4 if region=='skirt' else 0*cs
            p.extend(np.c_[xc+rx*sn,y+lift,zc+rz*cs])
            uv.extend(paint_fn(j,tt))
        for j in range(len(rings)-1):
            for k in range(K):
                a=j*(K+1)+k;t.extend(((a,a+K+1,a+1),(a+1,a+K+1,a+K+2)))
        self.overlay(np.asarray(p),np.asarray(uv),t,region)

    def tails(self):
        # Project ellipse by front/back panels with independent UV vertices at sides.
        rings=[(0,1.033,.019,.134,.103),(0,.997,.021,.157,.108),(0,.915,.020,.199,.132),
               (0,.821,.022,.222,.145),(0,.782,.020,.229,.150)]
        for i,I in enumerate(((-np.pi/2,np.pi/2),(np.pi/2,np.pi*1.5))):
            def paint(j,tt):
                h=np.full(len(tt),j/(len(rings)-1));x=(np.sin(tt)*(.5 if i==0 else -.5))+.5
                return tile_uv(4+i,x,h)
            self.wrap(rings,12,'skirt',paint,I)
        # Rounded white coat front reaches underside around the slot.
        b=self.b
        self.conform((b.y-1.018,1.071-b.y,59-b.raw),.028+0*b.y,'belt')
        x=[-.040,.040,.040,-.040];y=[1.067,1.067,1.024,1.024]
        q=np.c_[x,y,[.138,.138,.145,.145]]
        self.overlay(q,tile_uv(7,np.array([0,1,1,0]),np.array([0,0,1,1])),
                     [(0,2,1),(0,3,2)],'belt')
        # The gold epaulettes are small solid shoulder bars, not armor shells.
        for s in (-1,1):
            q=np.array([(s*.083,1.384,-.030),(s*.161,1.365,-.028),
                         (s*.178,1.351,.038),(s*.093,1.372,.043),
                         (s*.084,1.394,-.026),(s*.161,1.375,-.024),
                         (s*.176,1.362,.035),(s*.094,1.383,.040)])
            uv=tile_uv(8,np.array([0,1,1,0]*2),np.array([0,0,1,1]*2))
            self.overlay(q,uv,[(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),
                                (3,0,4),(3,4,7),(4,5,6),(4,6,7)],'shoulder')

    def soles(self):
        for s in (-1,1):
            rings=[(s*.085,.021,.031,.052,.124),(s*.085,.011,.031,.051,.124),
                   (s*.085,.003,.031,.049,.121)]
            self.wrap(rings,14,'boot',lambda j,t:flat('bevel' if j==0 else 'sole',len(t)))

def cap(assets):
    _,a,t,m=mesh(read(assets,'female_cap'))
    p=a['POSITION'].copy(); uv=a['TEXCOORD_0']
    x,y,z=p.T
    # Thin additional ease along the visor band only, eliminating
    # light hair pokethrough without changing the reused cap silhouette.
    band=smooth(y,1.586,1.601)*(1-smooth(y,1.618,1.640))
    p[:,2]+=.012*band*smooth(z,.019,.100)
    p[:,0]*=1+.044*band
    a['POSITION']=p
    cut=np.floor(uv[:,1]).astype(int)
    new=np.empty_like(uv)
    for i in range(3):
        k=cut==i
        u=.5+p[k,0]/.295
        v=(1.705-p[k,1])/.102 if i==1 else (.5+p[k,2]/.38 if i==0 else (1.646-p[k,1])/.045)
        new[k]=tile_uv({0:1,1:0,2:2}[i],u,v)
    a['TEXCOORD_0']=new
    # Existing tunic cap mount is re-used. Separate narrow chevrons are
    # mapped onto its center from actual fitted surface projection.
    # Do not place a floating flat plate in front of the bent band.
    crest=[]; tris=[]; uv=[]
    for y,half,h in [(1.638,.040,.016),(1.633,.029,.011)]:
        q=np.array([[-half,y+h],[-half*.87,y+h+.005],[0,y+.004],
                    [half*.87,y+h+.005],[half,y+h],[0,y-.003]])
        z=front_depth(q,p,t)
        z=np.where(np.isfinite(z),z,.132)
        pts=np.c_[q,z+.0025]
        off=len(crest);crest.extend(pts)
        uv.extend(flat('pouchlight',len(q)))
        tris.extend(np.array([(0,2,1),(0,5,2),(2,5,3),(5,4,3)])+off)
    count=len(a['POSITION'])
    a['POSITION']=np.vstack((p,np.asarray(crest)))
    a['TEXCOORD_0']=np.vstack((new,np.asarray(uv)))
    a['NORMAL']=np.vstack((a['NORMAL'],np.tile([0.,.04,.999],(len(crest),1))))
    a['COLOR_0']=np.vstack((a['COLOR_0'],np.ones((len(crest),a['COLOR_0'].shape[1]))))
    t=np.vstack((t,np.asarray(tris)+count))
    for key,v in m.items():
        for tag,old in v.items():
            data=old[:count]
            attach=np.tile(np.median(data,axis=0),(len(crest),1))
            v[tag]=np.vstack((data,attach))
    return PREFIX+'cap',a,t,m

def make(assets,out):
    out.mkdir(parents=True,exist_ok=True)
    B=Body(mesh(read(assets,'female_body')))
    x,y,z,r=B.x,B.y,B.z,B.raw
    for style in ('tunic','boots','cap'):
        if style=='cap':m=cap(assets)
        else:
            obj=Parade(B,style)
            if style=='tunic':
                arm=smooth(r,47,95)
                pa=.012+.010*arm+.006*smooth(r,197,226)
                pa+=.009*smooth(r,24,37)*(1-smooth(r,72,120))*smooth(y,1.171,1.235)*(1-smooth(y,1.259,1.305))
                obj.conform((np.maximum(y-1.028,(arm-.60)*.24),1.415-y,233-r),pa,'tunic')
                obj.tails()
            else:
                pa=.011+.013*(1-smooth(y,.015,.060))+.010*smooth(y,.275,.310)
                obj.conform((.315-y,.205-abs(x)),pa,'boots')
                obj.soles()
            m=obj.finish()
        emit(out,m[0],[m],atlas=True)
        f=out/(m[0]+'.gltf');doc=json.loads(f.read_text())
        doc['images']=[{'uri':m[0]+'.png'}]
        doc['textures']=[{'source':0,'sampler':0}]
        doc['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
        doc['materials'][0]['name']='Parade Officer '+style
        doc['materials'][0]['doubleSided']=True
        f.write_text(json.dumps(doc,separators=(',',':'))+'\n')
        paint(style,out)
        print(m[0],len(m[2]),len(m[3]))
if __name__=='__main__':
    a=Path(sys.argv[1]);make(a,Path(sys.argv[2]) if len(sys.argv)>2 else a)
