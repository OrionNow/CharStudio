"""Build reference-guided low-poly Casual and Maid wardrobes for CharStudio 1.1.5."""
import json
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw
import garments as g
import transplant_head as gl

ASSETS=Path(__file__).resolve().parent.parent/'assets'
RAW=np.asarray(g.body.vertices)
BODY=np.asarray(g.neutral)
TRI=np.asarray(g.triangles)
ROWS=648-RAW[:,1]
KEYS=g.keys
DELTA={k:np.array([g.m.target_delta(tuple(p),k,False) for p in RAW]) for k in KEYS}
# Map source corners to exact live 1.1.5 attributes; its exported
# bust depth differs from make_body's historical design defaults.
from scipy.spatial import cKDTree
_,_A,_,_M=gl.mesh(gl.read(ASSETS,'female_body'),0)
_d,_nearest=cKDTree(_A['POSITION']).query(BODY)
for _k in KEYS:
    if _k in _M:
        _m=_d<.0006
        DELTA[_k][_m]=_M[_k]['POSITION'][_nearest[_m]]
IDLE_GROUP=('IdleArms','IdleWide','IdleBreath','IdleThickness','WideThickness')

def ramp(a,b,v):
    t=np.clip((v-a)/(b-a),0,1)
    return t*t*(3-2*t)

COL={
'pink':'#e77db1','pink_dark':'#ba5688','pink_light':'#ffbcdb','pink_thread':'#9c4c75',
'black':'#272930','black_hl':'#3a3b47','black2':'#171920','white':'#f5f2ec',
'sock':'#efe5e7','sock_hl':'#fbf3f5','sock_sh':'#d0c3c8',
'stripe':'#70b6e4','stripe_light':'#e9f4fa','stripe_sh':'#4781ac',
'dress':'#28242e','dress_sh':'#1b1720','dress_hl':'#373140',
'apron':'#ead2db','apron_hl':'#f8e5ea','apron_sh':'#c4a7b5','metal':'#83717f',
}

# Eight 64×128 panels: torso/leg front and back, sleeves or toe two ways,
# lower skirt front/back, pleats/hood trim, and flat palette swatches.
PANELS=((0,0),(64,0),(128,0),(192,0),(0,128),(64,128),(128,128),(192,128))
def panel_uv(panel,u,v):
    x,y=PANELS[panel]
    return (x+2+float(np.clip(u,0,1))*59)/256,(y+2+float(np.clip(v,0,1))*123)/256
SWATCH=['pink','pink_dark','pink_light','black','black_hl','black2','white','apron','apron_sh','dress','dress_sh','dress_hl','metal','sock','stripe','stripe_light']
def solid(c):
    j=SWATCH.index(c)
    return (192+8+16*(j%4))/256,(128+16+32*(j//4))/256

def texture(stem):
    style=stem.split('_')[-1]
    if style in ('shorts','sneakers','shoes'): base='black'
    elif style in ('socks','stockings'):base='sock'
    elif style in ('bra','panties'):base='stripe'
    elif style=='hoodie':base='pink'
    else:base='dress'
    im=Image.new('RGB',(256,256),COL[base])
    D=ImageDraw.Draw(im)
    for j,key in enumerate(SWATCH):
        x,y=192+16*(j%4),128+32*(j//4)
        D.rectangle([x,y,x+15,y+31],fill=COL[key])
    def chart(n):
        offx,offy=PANELS[n]
        def poly(pts,c):D.polygon([(offx+x,offy+y) for x,y in pts],fill=COL.get(c,c))
        def line(pts,c,w=1):D.line([(offx+x,offy+y) for x,y in pts],fill=COL.get(c,c),width=w)
        def rect(a,b,c,d,k):poly([(a,b),(c,b),(c,d),(a,d)],k)
        def circle(x,y,r,c):D.ellipse([offx+x-r,offy+y-r,offx+x+r,offy+y+r],fill=COL.get(c,c))
        return poly,line,rect,circle
    if style=='hoodie':
        for k in (0,1):
            poly,line,rect,dot=chart(k)
            poly([(0,21),(16,30),(19,58),(15,82),(22,102),(0,111)],'pink_dark')
            poly([(64,21),(48,30),(45,58),(49,82),(42,102),(64,111)],'pink_dark')
            rect(0,109,63,127,'pink_dark')
            rect(0,109,63,113,'pink')
            for x in range(1,64,3):line([(x,114),(x,127)],'#a9517b')
            line([(4,102),(18,98),(27,100)],'#e988b8')
            line([(43,100),(53,98),(62,101)],'#e988b8')
            if k==0:
                poly([(20,83),(43,83),(49,98),(46,105),(17,105),(14,98)],'#d969a5')
                line([(20,83),(43,83),(49,98),(46,104),(17,104),(14,98),(20,83)],'pink_dark')
                line([(21,86),(43,86)],'pink_light')
                line([(23,21),(24,30),(22,37)],'pink_light')
                line([(40,21),(40,30),(42,37)],'pink_light')
                # Small collegiate crest and white/salmon bars, not text.
                for y in (39,42,45):line([(18,y),(46,y)],'white')
                poly([(20,53),(44,53),(41,58),(35,58),(31,64),(27,58),(23,58)],'white')
                line([(25,57),(29,57),(31,60),(33,57),(39,57)],'pink_light')
            else:
                line([(17,20),(22,35),(31,41),(42,35),(47,20)],'pink_dark',2)
        for k in (2,3):
            poly,line,rect,dot=chart(k);rect(0,104,63,127,'pink_dark')
            for x in range(0,64,3):line([(x,105),(x,127)],'#9d4a76')
            line([(1,17),(15,30),(34,34)],'#e688b5')
            line([(32,62),(48,67),(62,64)],'pink_dark')
    if style in ('shorts','bra','panties','socks','stockings'):
        for k in range(4):
            poly,line,rect,dot=chart(k)
            if style in ('bra','panties'):
                for y in range(0,128,13):rect(0,y,63,y+6,'stripe_light')
                rect(0,0,63,5,'stripe_sh');rect(0,119,63,127,'stripe_sh')
                line([(0,113),(21,118),(44,118),(64,113)],'stripe_light')
            elif style=='shorts':
                rect(0,0,63,12,'black2');rect(0,111,63,127,'black2')
                for x in (14,49):line([(x,14),(x+(-4 if x<20 else 4),28),(x,36)],'black_hl',2)
                line([(31,18),(31,67),(27,84)],'black2',2)
                line([(0,109),(63,109)],'black_hl')
            else:
                rect(0,0,63,12,'sock_sh')
                for x in range(1,63,3):line([(x,0),(x,11)],'sock_hl')
                poly([(0,15),(8,19),(5,102),(11,127),(0,127)],'sock_sh')
                poly([(63,15),(55,19),(58,102),(52,127),(63,127)],'sock_sh')
    if style in ('sneakers','shoes'):
        for k in range(4):
            poly,line,rect,dot=chart(k)
            if style=='sneakers':
                rect(0,88,63,127,'white')
                rect(0,113,63,127,'#c7c2c1')
                line([(2,83),(60,83)],'black_hl',2)
                if k in (0,2):
                    for y in (43,50,57,64):line([(20,y+2),(43,y)],'white',2)
                    poly([(17,72),(44,72),(48,88),(14,88)],'white')
                else:
                    line([(8,63),(20,61),(32,57),(47,54)],'white',2)
            else:
                rect(0,89,63,127,'black2');rect(0,84,63,88,'black_hl')
                if k in (0,2):
                    rect(14,29,49,56,'sock')
                    rect(12,34,52,40,'black')
                    rect(12,50,52,55,'black')
                    rect(47,34,51,39,'metal')
                    line([(16,71),(43,71)],'black_hl',2)
    if style=='dress':
        for k in (0,1,2,3,4,5):
            poly,line,rect,dot=chart(k)
            if k==0:
                poly([(13,21),(51,21),(46,93),(18,93)],'apron')
                line([(14,22),(50,22),(46,91),(18,91),(14,22)],'apron_sh')
                for x in (23,41):
                    for y in (32,49,66,83):dot(x,y,2,'metal')
                rect(0,100,63,113,'black2')
                rect(28,99,35,114,'metal')
                rect(29,101,34,112,'dress_hl')
            elif k==1:
                line([(19,22),(48,94)],'apron_sh',4)
                line([(45,22),(16,94)],'apron',4)
                rect(0,100,63,113,'black2')
            elif k in (2,3):
                rect(0,108,63,127,'apron')
                line([(1,110),(62,110)],'apron_sh')
                line([(0,42),(19,44),(45,55),(62,48)],'dress_hl',2)
            elif k==4:
                rect(12,0,52,127,'apron')
                line([(17,2),(17,119),(48,119),(48,3)],'apron_sh')
                for x in (23,40):
                    for y in (42,63,88):dot(x,y,2,'metal')
            else:
                poly([(17,1),(21,1),(24,39),(20,49),(18,35)],'dress_hl')
                poly([(45,0),(47,12),(50,49),(45,56),(44,32)],'dress_hl')
    return im

def inner(a,b,x):
    return (x-a)/(b-a)

def smooth_normals(pos,t):
    a=pos[t]
    f=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
    _,ix=np.unique(pos.round(6),axis=0,return_inverse=True)
    sums=np.zeros((ix.max()+1,3))
    for j in t.T:np.add.at(sums,ix[j],f)
    return gl.norm(sums[ix])

BN=smooth_normals(BODY,TRI)

class Garment:
    def __init__(self):self.p=[];self.uv=[];self.faces=[];self.ds=[]
    def patch(self,points,uv,faces,ds):
        uv=np.asarray(uv);faces=np.asarray(faces)
        if len(uv) and np.all((uv[:,0]>=.752)&(uv[:,1]>=.5)):
            # A palette entry is a face material. Never interpolate UV
            # through neighboring swatches of the packed material palette.
            nf=np.arange(len(faces)*3).reshape(-1,3)
            for dest,src in zip(nf,faces):
                for corner in src:self.p.append(points[corner]);self.ds.append(ds[corner])
                self.uv.extend([uv[src[1]]]*3)
            self.faces.extend(nf+len(self.p)-len(faces)*3)
            return
        off=len(self.p)
        self.p.extend(points);self.uv.extend(uv);self.faces.extend(np.array(faces)+off)
        self.ds.extend(ds)
    def emit(self,stem):
        p=np.array(self.p);t=np.array(self.faces)
        a=p[t];keep=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)>1e-9
        t=t[keep];used=np.unique(t)
        remap=np.zeros(len(p),int);remap[used]=np.arange(len(used));t=remap[t]
        p=p[used];uv=np.array(self.uv)[used];ds=np.array(self.ds)[used]
        n=smooth_normals(p,t)
        shape={}
        for i,k in enumerate(KEYS):
            d=ds[:,i]
            if np.max(abs(d))>1e-7:shape[k]={'POSITION':d,'NORMAL':smooth_normals(p+d,t)-n}
        gl.emit(ASSETS,stem,[(stem,{'POSITION':p,'NORMAL':n,'TEXCOORD_0':uv},t,shape)],atlas=True)
        f=ASSETS/f'{stem}.gltf'; doc=json.loads(f.read_text())
        doc['images'][0]['uri']=stem+'.png'
        doc['samplers']=[dict(magFilter=9728,minFilter=9728,wrapS=33071,wrapT=33071)]
        doc['textures'][0]['sampler']=0
        doc['materials'][0]['name']=stem
        doc['materials'][0]['doubleSided']=True
        f.write_text(json.dumps(doc,separators=(',',':'))+'\n')
        texture(stem).save(ASSETS/f'{stem}.png')
        print(stem,len(t),len(shape))

def rules(style,p):
    x,h,z=p;r=648-h;ax=abs(x)
    if style in ('hoodie','dress'):
        neckline=(164 if style=='hoodie' else 155)+8*(1-ramp(8,29,ax))*ramp(0,13,z)
        low=(311 if style=='hoodie' else 295) if ax<69 else 440
        return [r-neckline,low-r,234-ax]
    if style=='shorts':
        return [r-302,374-r-9*(1-ramp(8,22,ax))]
    if style=='panties':
        return [r-303,354-r+8*(1-ramp(14,48,ax))]
    if style=='bra':
        high=190-37*ramp(16,32,ax)*(1-ramp(37,53,ax)) if z>4 else 203-49*ramp(16,32,ax)*(1-ramp(38,53,ax))
        return [r-max(178,high),250-r,50-ax]
    if style=='socks':return [r-600]
    if style=='stockings':return [r-397]
    if style=='sneakers':return [r-617]
    if style=='shoes':return [r-629]
    raise ValueError(style)

def pads(style,x,r,z):
    ax=abs(x)
    if style=='hoodie':
        return .014+.006*ramp(85,212,ax)+.006*ramp(265,308,r)
    if style=='dress':return .011+.012*ramp(75,107,ax)*(1-ramp(112,151,ax))+.006*ramp(201,234,ax)
    if style=='shorts':return .012+.004*ramp(342,375,r)
    if style=='panties':return .005
    if style=='bra':return .0035
    if style in ('socks','stockings'):return .005
    return .018

def shell_uv(style,q,front,sleeve=False):
    x,h,z=q;r=648-h
    if style in ('hoodie','dress'):
        if sleeve:return panel_uv(2+int(not front),inner(-20,26,z),inner(65,234,abs(x)))
        return panel_uv(int(not front),inner(-56,56,x),inner(155 if style=='dress' else 163,295 if style=='dress' else 311,r))
    if style in ('bra','shorts','panties','stockings','socks'):
        lo,hi,xw={'bra':(155,250,55),'shorts':(302,374,64),'panties':(303,373,64),'stockings':(397,648,57),'socks':(600,648,49)}[style]
        x=x if style!='stockings' else abs(x)-26
        return panel_uv(int(not front),inner(-xw,xw,x),inner(lo,hi,r))
    # Toe-heavy panel followed by ankle/collar along the shoe height.
    return panel_uv(int(not front),inner(-12,12,abs(x)-28),inner(617 if style=='sneakers' else 629,648,r))

def clipped_shell(mesh,style):
    # Corner provenance is cached per clipped poly; interpolate exact source
    # transforms then apply garment ease normal to the deforming skin.
    basepad=np.array([pads(style,x,648-h,z) for x,h,z in RAW])
    ease=np.zeros_like(BODY)
    if style in ('hoodie','dress'):
        ax=abs(RAW[:,0]);r=ROWS
        amount=ramp(19,33,ax)*(1-ramp(79,115,ax))*ramp(165,186,r)*(1-ramp(221,242,r))
        z=RAW[:,2]
        # Keep rear and front panels clear at concave arm roots as
        # weighted triangle normals point across the underarm crease.
        ease[:,2]=.026*amount*np.clip(z/7,-1,1)
        ease[:,0]=.009*amount*np.sign(RAW[:,0])*ramp(30,50,ax)
        # Heavy cloth softens the separate breast apex shapes.
        if style=='hoodie':ease[:,2]+=.017*(1-ramp(7,34,ax))*ramp(145,183,r)*(1-ramp(230,263,r))*ramp(7,20,z)
    p0=BODY+BN*basepad[:,None]+ease
    shell=[]
    for k in KEYS:
        pos=BODY+DELTA[k]
        # Seam normals are recomputed for armpit and high bust shapes.
        shell.append(pos+smooth_normals(pos,TRI)*basepad[:,None]+ease-p0)
    shell=np.stack(shell,axis=1)
    for ids in TRI:
        q=RAW[ids]; rows=648-q[:,1]
        # Do not collect fingers/soles outside this garment's local cut.
        per=np.array([rules(style,r) for r in q])
        poly=[(1.,0.,0.),(0.,1.,0.),(0.,0.,1.)]
        for j in range(per.shape[1]): poly=g.clip(poly,lambda w:float(np.dot(w,per[:,j])))
        if len(poly)<3:continue
        mix=np.array(poly);pts=mix@p0[ids]
        # Side test is raw anatomical depth (positive forward).
        front=bool(q[:,2].mean()>=1)
        sleeve=bool(abs(q[:,0]).mean()>65)
        uv=[shell_uv(style,v,front,sleeve) for v in mix@q]
        mesh.patch(pts,uv,[(0,j,j+1) for j in range(1,len(pts)-1)],np.einsum('ij,jkl->ikl',mix,shell[ids]))

def sync(points,region):
    points=np.asarray(points)
    out=np.zeros((len(points),len(KEYS),3))
    if region=='head':
        data=gl.read(ASSETS,'female_body')
        _,attr,_,m=gl.mesh(data,0)
        p=attr['POSITION']
        for i,q in enumerate(points):
            idx=np.argmin(np.linalg.norm(p-q,axis=1))
            for j,k in enumerate(KEYS):
                if k.startswith('Height') and k in m:out[i,j]=m[k]['POSITION'][idx]
        return out
    for i,q in enumerate(points):
        if region=='shoe':
            k=(BODY[:,0]*q[0]>0)&(ROWS>614)
            sample=q.copy()
        elif region=='hood':
            k=(abs(RAW[:,0])<58)&(ROWS>162)&(ROWS<245)&(BODY[:,2]<.006)
            sample=q.copy()
        elif region=='shoulder':
            k=(ROWS>151)&(ROWS<202)&(abs(RAW[:,0])>20)&(abs(RAW[:,0])<86)
            sample=q.copy()
        else:
            k=(ROWS>=282)&(ROWS<=475)
            sample=q.copy()
        ii=np.flatnonzero(k)
        dist=np.linalg.norm(BODY[ii]-sample,axis=1)
        ids=ii[np.argsort(dist)[:5]]
        dist=np.linalg.norm(BODY[ids]-sample,axis=1)
        w=1/np.maximum(dist,.004)**3;w/=sum(w)
        for j,key in enumerate(KEYS):
            if key in ('IdleArms','ArmThicknessPlus','ArmThicknessMinus','IdleThicknessPlus','IdleThicknessMinus','WideThicknessPlus','WideThicknessMinus'):
                if region not in ('shoe','shoulder'):continue
            d=w@DELTA[key][ids]
            if region=='skirt':
                if key.startswith(('Hips','Thighs','Butt')):
                    # At positive extremes never fit narrower than the widest
                    # sampled direction, so knees cannot breach the A-line.
                    allowed=DELTA[key][ids]
                    for axis in (0,2):
                        side=1 if q[axis]>0 else -1
                        if str(key).endswith('Plus'):d[axis]=max(0,(allowed[:,axis]*side).max())*side
                    d[0]*=1.15;d[2]*=1.15
                if key in ('IdleWide','IdleArms'):d[0]*=.55
            out[i,j]=d
    return out

def loft(mesh,rings,count,uv_fn,region,offset=0):
    # y descending. +z front with increasing angle across +x.
    pts=[];uv=[]
    for i,r in enumerate(rings):
        xx,y,zz,rx,rz=r[:5];wave=r[5] if len(r)>5 else 0
        for j in range(count+1):
            theta=2*np.pi*j/count
            k=1+wave*(1 if j%2==0 else -1)
            yoff=offset if i==len(rings)-1 and j%2 else 0
            pts.append((xx+rx*np.sin(theta)*k,y+yoff,zz+rz*np.cos(theta)*k))
            uv.append(uv_fn(i,j,count))
    faces=[]
    for i in range(len(rings)-1):
        for j in range(count):
            a=i*(count+1)+j;b=a+count+1
            faces.extend(((a,b,a+1),(a+1,b,b+1)))
    mesh.patch(pts,uv,faces,sync(pts,region))

def maid_skirt(mesh):
    # Hip seam sits slightly under the bodice; separate apron's sharper
    # front trim means there is real scalloped shape at the skirt hem.
    rings=[(0,1.032,.018,.119,.103,.01),(0,.986,.014,.152,.118,.01),(0,.897,.011,.207,.151,.018),
           (0,.776,.012,.236,.168,.028),(0,.666,.019,.256,.172,.033)]
    def uv(i,j,n):
        theta=2*np.pi*(j/n)
        return panel_uv(5,(.5+.49*np.sin(theta)),i/(len(rings)-1))
    loft(mesh,rings,20,uv,'skirt')
    loft(mesh,[(0,.676,.018,.253,.166,.025),(0,.639,.018,.253,.171,.025)],
         20,lambda i,j,n:solid('apron' if j%2 else 'apron_sh'),'skirt',offset=-.02)
    # The apron narrows at the belt then widens over the front of the dress.
    rows=[(1.025,.047,.091),(.991,.057,.112),(.900,.077,.142),(.795,.099,.159),(.705,.123,.167),(.690,.128,.166)]
    pts=[];uv=[]
    for i,(y,w,z) in enumerate(rows):
        for j in range(9):
            nx=(j-4)/4
            yy=y+(.023*(j%2) if i==len(rows)-1 else 0)
            pts.append((nx*w,yy,z+.036-.025*nx**2))
            uv.append(panel_uv(4,.5+.485*nx,i/(len(rows)-1)))
    # Material apron chart reserves mid 36 pixels for pale apron. Fill
    # entire physical apron with that panel and keep a dark edge border.
    uv=[panel_uv(4,.25+.50*(j%9)/8,(j//9)/5) for j in range(len(pts))]
    t=[]
    for i in range(len(rows)-1):
        for j in range(8):
            a=i*9+j;t.extend(((a,a+9,a+1),(a+1,a+9,a+10)))
    mesh.patch(pts,uv,t,sync(pts,'skirt'))

def hood(mesh):
    # Folded hood drapes over upper back: broad padded edges on the
    # shoulders, neck opening left free, and rear tip below collar.
    pts=[];uv=[];t=[]
    for row in range(4):
        for j in range(13):
            u=j/12;ang=(u-.5)*np.pi
            if row==0:x=.085*np.sin(ang); y=1.412-.041*abs(np.sin(ang)); z=-.063*np.cos(ang)+.008
            elif row==1:x=.104*np.sin(ang); y=1.358+.019*abs(np.sin(ang)); z=-.100*np.cos(ang)-.008
            elif row==2:x=.092*np.sin(ang); y=1.293+.069*abs(np.sin(ang)); z=-.125*np.cos(ang)-.005
            else:x=.076*np.sin(ang); y=1.280+.081*abs(np.sin(ang)); z=-.096*np.cos(ang)-.006
            pts.append((x,y,z));uv.append(solid(('pink_dark','pink_light','pink','pink_dark')[row]))
    for i in range(3):
        for j in range(12):
            a=i*13+j;t.extend(((a,a+1,a+13),(a+1,a+14,a+13)))
    mesh.patch(pts,uv,t,sync(pts,'hood'))

def maid_ruffles(mesh):
    # Pleated pale shoulder bands, anchored to torso away from elbows.
    for sign in (-1,1):
        pts=[];t=[];uv=[]
        for i in range(2):
            for j in range(9):
                u=j/8; ang=(u-.5)*np.pi*1.27
                x=sign*(.126+(.029+.007*(j%2))*i+.031*np.cos(ang))
                y=1.363+.029*np.sin(ang)-.013*i
                z=.031+.054*np.sin(ang)
                pts.append((x,y,z));uv.append(solid('apron' if j%2 else 'apron_sh'))
        for j in range(8):t.extend(((j,j+1,j+9),(j+1,j+10,j+9)))
        mesh.patch(pts,uv,t,np.zeros((len(pts),len(KEYS),3))+sync(pts,'shoulder'))

def headband(mesh):
    # A raised fluted maid ribbon (not a cap). Tilt behind the forehead
    # to clear the brow and retain face visibility with all hair models.
    pts=[];uv=[];t=[]
    for i in range(3):
        for j in range(19):
            ang=np.deg2rad((j-9)*10)
            x=(.088+.012*i+.005*(j%2)*(i==2))*np.sin(ang)
            y=1.590+(.109+.012*i+.008*(j%2)*(i==2))*np.cos(ang)
            z=.072-.004*i+.011*np.cos(ang)
            pts.append((x,y,z));uv.append(solid('dress_hl' if i==0 else ('apron' if j%2 else 'apron_sh')))
    for i in range(2):
        for j in range(18):
            a=i*19+j;t.extend(((a,a+19,a+1),(a+1,a+19,a+20)))
    mesh.patch(pts,uv,t,sync(pts,'head'))

def shoe_soling(mesh,style):
    # Elliptical heel-to-toe shaped outsole, mirrored and independent.
    # Existing foot shell forms upper; outsole supplies real platform.
    for s in (-1,1):
        rings=[(s*.087,.029,.034,.046,.126),(s*.087,.018,.034,.048,.128),
               (s*.087,.004,.034,.047,.127)]
        if style=='shoes':rings=[(s*.087,.033,.036,.044,.116),(s*.087,.024,.036,.046,.119),(s*.087,.006,.036,.046,.117)]
        loft(mesh,rings,12,lambda i,j,n:solid(('black_hl' if i==0 else 'black2') if style=='shoes' else ('white' if i<2 else 'sock')),'shoe')

def main():
    import sys
    selected=set(sys.argv[1:])
    for group,items in {'casual':('hoodie','shorts','socks','sneakers','bra','panties'),
                        'maid':('dress','stockings','shoes','headband')}.items():
        for style in items:
            if selected and style not in selected:continue
            mesh=Garment()
            if style!='headband':clipped_shell(mesh,style)
            if style=='hoodie':hood(mesh)
            if style=='dress':maid_skirt(mesh);maid_ruffles(mesh)
            if style in ('sneakers','shoes'):shoe_soling(mesh,style)
            if style=='headband':headband(mesh)
            mesh.emit(f'w115_{group}_{style}')
if __name__=='__main__':main()
