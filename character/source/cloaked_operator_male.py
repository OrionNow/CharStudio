"""Build independently fitted male Cloaked Operator costume pieces (stylized game art)."""
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
from transplant_head import mesh, read, emit, norm

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
OUT = ASSETS / 'cloaked_operator_male'
_, body, body_faces, morphs = mesh(read(ASSETS, 'male_body'))
BP = body['POSITION']
# Source atlas and smoothing-group seams duplicate vertices with different normals.
# Average their physical normals before expanding the garment so no slits open.
_, DISTINCT = np.unique(np.rint(BP*1e6).astype(np.int64),axis=0,return_inverse=True)
normal = np.zeros((DISTINCT.max()+1,3))
np.add.at(normal,DISTINCT,body['NORMAL'])
BN = norm(normal[DISTINCT])
KEYS = list(morphs)
D = np.stack([morphs[k]['POSITION'] for k in KEYS], axis=1)
TA = BP[body_faces]
MIDS = TA.mean(axis=1)
TREE = cKDTree(MIDS)
def soft(a,b,t):
    u=np.clip((np.asarray(t)-a)/(b-a),0,1); return u*u*(3-2*u)
def unit(v):
    return np.array(v)/max(np.linalg.norm(v),1e-8)
def look_delta(points, use):
    pts=np.asarray(points)
    if use=='head':
        # Height translates the head rigidly; no animation deforms the hard shell.
        ref=BP[BP[:,1]>1.58]
        ds=np.zeros((len(pts),len(KEYS),3))
        for key in ('HeightPlus','HeightMinus'):
            j=KEYS.index(key); ds[:,j]=np.median(D[BP[:,1]>1.58,j],axis=0)
        return ds
    domain=np.arange(len(body_faces))
    if use=='torso':
        domain=domain[(abs(MIDS[:,0])<.155)&(MIDS[:,1]>.86)&(MIDS[:,1]<1.46)]
    elif use=='legs':
        domain=domain[MIDS[:,1]<.98]
    tree=cKDTree(MIDS[domain]) if len(domain)!=len(MIDS) else TREE
    _,idx=tree.query(pts,k=min(len(domain),22))
    ids=body_faces[domain[idx]]
    a,b,c=BP[ids].transpose(2,0,1,3)
    p=pts[:,None,:]
    ab=b-a;ac=c-a; delta=p-a
    aa=np.sum(ab*ab,axis=-1); bb=np.sum(ab*ac,axis=-1);cc=np.sum(ac*ac,axis=-1)
    ad=np.sum(ab*delta,axis=-1);cd=np.sum(ac*delta,axis=-1)
    denom=np.maximum(aa*cc-bb*bb,1e-14)
    v=(cc*ad-bb*cd)/denom; w=(aa*cd-bb*ad)/denom
    # Barycentric clamp provides a smooth attachment beyond facet interiors.
    weights=np.maximum(np.stack((1-v-w,v,w),axis=-1),0.)
    weights/=np.maximum(weights.sum(-1,keepdims=True),1e-9)
    q=np.sum(BP[ids]*weights[...,None],axis=2)
    dist=np.sum((q-p)**2,axis=-1)
    choose=np.argsort(dist,axis=1)[:,:3]
    pick=ids[np.arange(len(pts))[:,None],choose]
    w=weights[np.arange(len(pts))[:,None],choose]
    cost=dist[np.arange(len(pts))[:,None],choose]
    mix=(cost+.00004)**-2; mix/=mix.sum(axis=1,keepdims=True)
    ds=np.einsum('pav,pavkc,pa->pkc',w,D[pick],mix)
    if use=='torso':
        # Preserve relative motion in a plate or drape without letting long sleeves
        # influence a piece moving with the spine.
        for key in ('IdleArms','IdleWide','ArmThicknessPlus','ArmThicknessMinus','IdleThicknessPlus','IdleThicknessMinus','WideThicknessPlus','WideThicknessMinus','LowerChin'):
            ds[:,KEYS.index(key)]=0
    if use=='legs':
        for key in ('IdleArms','IdleWide','ArmThicknessPlus','ArmThicknessMinus','IdleThicknessPlus','IdleThicknessMinus','WideThicknessPlus','WideThicknessMinus','LowerChin'):
            ds[:,KEYS.index(key)]=0
    return ds

def uv(tile,u,v):
    return [(tile%4*64+2+59*float(np.clip(u,0,1)))/256,(tile//4*64+2+59*float(np.clip(v,0,1)))/256]

class Part:
    def __init__(self,name):
        self.name=name;self.p=[];self.uv=[];self.ds=[];self.f=[];self.index={}
    def patch(self,pts,faces,u,fit='torso',deltas=None):
        pts=np.asarray(pts);ds=look_delta(pts,fit) if deltas is None else deltas
        for f in faces:
            ids=[]
            for j in f:
                xyz=pts[j]; tex=u[j]; d=ds[j]
                key=tuple(np.rint(np.r_[xyz,tex]*1e6).astype(int))
                q=self.index.get(key)
                if q is None:
                    q=len(self.p);self.index[key]=q;self.p.append(xyz);self.uv.append(tex);self.ds.append(d)
                ids.append(q)
            if len(set(ids))==3: self.f.append(ids)
    def export(self):
        p=np.array(self.p,dtype=np.float32);f=np.array(self.f);ds=np.array(self.ds)
        n=np.zeros_like(p)
        q=p[f];fn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
        for j in range(3):np.add.at(n,f[:,j],fn)
        n=norm(n)
        targets={}
        for j,k in enumerate(KEYS):
            q=ds[:,j]
            if np.max(abs(q))>.000045:
                targets[k]={'POSITION':q}
        if not targets: raise ValueError(self.name+' does not have fit target')
        emit(OUT,self.name,[(self.name,{'POSITION':p,'NORMAL':n,'TEXCOORD_0':np.array(self.uv)},f,targets)],atlas=True)
        path=OUT/(self.name+'.gltf');a=json.loads(path.read_text())
        a['asset']['generator']='CharStudio Cloaked Operator (male)'
        a['images'][0]['uri']='atlas.png';a['textures'][0]['sampler']=0
        a['samplers']=[dict(magFilter=9728,minFilter=9728,wrapS=33071,wrapT=33071)]
        a['materials'][0].update(name='Painted charcoal and slate', doubleSided=True)
        path.write_text(json.dumps(a,separators=(',',':'))+'\n')
        print(f'{self.name}: {len(p)} vertices, {len(f)} triangles, {len(targets)} fit shapes')

def shell(part,regions,pad,tex):
    # Clip neutral-body triangles against the chosen cut while transferring
    # exact corner weights to the original body reshaping channels.
    for f in body_faces:
        ps=BP[f]
        if any(np.max(rule(ps))<0 for rule in regions): continue
        poly=np.eye(3)
        for rule in regions:
            d=rule(ps); q=[]
            for a,b in zip(poly,np.roll(poly,-1,axis=0)):
                x,y=float(a@d),float(b@d)
                if x>=0:q.append(a)
                if (x>=0)!=(y>=0):q.append(a + (b-a)*x/(x-y))
            if len(q)<3: break
            poly=np.array(q)
        else:
            ease=pad(ps)
            p=poly@(ps+BN[f]*ease[:,None])
            ds=np.einsum('pi,ikc->pkc',poly,D[f])
            u=[tex(v,ps) for v in poly@ps]
            part.patch(p,[(0,i,i+1) for i in range(1,len(p)-1)],u,deltas=ds)
def band(part,rings,tile,fit='torso',N=12,cap=False,phase=0):
    pts=[]; coords=[]
    for j,(x,y,z,w,d) in enumerate(rings):
        for i in range(N+1):
            a=2*np.pi*i/N+phase
            pts.append([x+w*np.sin(a),y,z+d*np.cos(a)])
            coords.append(uv(tile,i/N,j/(len(rings)-1)))
    faces=[]
    for j in range(len(rings)-1):
        for i in range(N):
            k=j*(N+1)+i
            faces.extend([(k,k+1,k+N+1),(k+1,k+N+2,k+N+1)])
    if cap:
        for end in (0,len(rings)-1):
            x,y,z,*_=rings[end];idx=len(pts);pts.append([x,y,z]);coords.append(uv(tile,.5,.5))
            for i in range(N):
                j=end*(N+1)+i
                faces.append((idx,j,j+1) if end else (idx,j+1,j))
    part.patch(pts,faces,coords,fit)

def box(part,center,size,tile,fit='torso',rot=0.):
    # An octagonal bevel looks like soft stitched gear at this scale.
    x,y,z=center; w,h,d=size; bevel=.14
    ring=lambda sx,sy:[(-sx+bevel*sx,-sy),(sx-bevel*sx,-sy),(sx,-sy+bevel*sy),(sx,sy-bevel*sy),(sx-bevel*sx,sy),(-sx+bevel*sx,sy),(-sx,sy-bevel*sy),(-sx,-sy+bevel*sy)]
    pts=[];tex=[]
    for j,(k,dep) in enumerate(((1.,-d/2),(1.,d*.31),(.86,d/2))):
        for xx,yy in ring(w*k/2,h*k/2):
            pts.append([x+xx*np.cos(rot)+dep*np.sin(rot), y+yy, z-xx*np.sin(rot)+dep*np.cos(rot)])
            tex.append(uv(tile,.5+xx/w,.5-yy/h))
    faces=[]
    for layer in range(2):
        for i in range(8):
            k=i+layer*8;l=(i+1)%8+layer*8
            faces.extend([(k,l,k+8),(l,l+8,k+8)])
    for layer in (0,16):
        faces.extend((layer,layer+i+1,layer+i) if layer==0 else (layer,layer+i,layer+i+1) for i in range(1,7))
    part.patch(pts,faces,tex,fit)

def ribbon(part,nodes,width,tile,fit='torso'):
    p=np.asarray(nodes)
    for i in range(len(p)-1):
        v=unit(p[i+1]-p[i]);side=unit(np.cross(v,[0.,0.,1.]))*width/2
        if np.linalg.norm(side)<1e-9:side=np.array([width/2,0,0])
        part.patch([p[i]-side,p[i]+side,p[i+1]-side,p[i+1]+side],[(0,2,1),(1,2,3)],
                   [uv(tile,0,0),uv(tile,1,0),uv(tile,0,1),uv(tile,1,1)],fit)

def make_atlas():
    # Single small nearest-filtered atlas. Surface variation is painted, not geometry.
    bases=['#37343c','#615b65','#6b626e','#302d35','#3d3841','#514c56','#884b55','#29262d',
           '#39343e','#4d4652','#794651','#3e3740','#4d454e','#45404a','#655357','#b08a71']
    atlas=Image.new('RGB',(256,256));d=ImageDraw.Draw(atlas);rng=np.random.default_rng(39)
    for k,col in enumerate(bases):
        ox=k%4*64;oy=k//4*64
        b=tuple(int(col[i:i+2],16) for i in (1,3,5))
        def color(scale=1,plus=0):return tuple(int(np.clip(c*scale+plus,0,255)) for c in b)
        def polygon(points,value):d.polygon([(ox+x,oy+y) for x,y in points],fill=color(value))
        def line(points,value=1,width=1):d.line([(ox+x,oy+y) for x,y in points],fill=color(value),width=width)
        def rect(x,y,a,z,value):d.rectangle([ox+x,oy+y,ox+a,oy+z],fill=color(value))
        rect(0,0,63,63,1.)
        for j in range(6):
            x,y=rng.integers(0,63,2)
            polygon([(x,y),(min(63,x+15),max(0,y-8)),(min(63,x+24),min(63,y+12))],rng.uniform(.92,1.08))
        if k==0:
            line([(3,27),(16,22),(28,26),(35,24),(59,24)],.78,2)
            line([(12,5),(15,25),(13,58)],.86)
            line([(49,5),(45,23),(46,58)],.76)
            line([(31,4),(31,59)],.75)
            line([(32,4),(32,58)],1.16)
            for y in (11,20,31,42,54):rect(34,y,35,y+1,1.34)
            polygon([(4,45),(20,42),(27,61),(11,61)],.9)
            polygon([(59,45),(44,42),(40,61),(56,61)],.9)
        elif k==1:
            line([(7,4),(12,27),(13,47),(9,60)],.76,2)
            line([(6,4),(10,28),(11,49),(7,60)],1.13)
            polygon([(10,12),(19,19),(40,26),(33,28),(16,23)],.87)
            polygon([(7,39),(26,35),(42,42),(36,45),(16,41)],.89)
            polygon([(11,50),(34,52),(56,45),(47,54),(32,56)],.87)
            line([(31,7),(31,20),(28,24)],.80,2)
        elif k in (2,7,11):
            rect(0,0,63,9,1.19);rect(0,8,63,12,.81);rect(0,52,63,62,.72)
            line([(2,17),(61,17)],1.12);line([(2,48),(61,47)],.83)
            for x in range(3,61,6):rect(x,12,x+1,13,1.27)
        elif k in (3,4,5,9,12,13):
            polygon([(0,0),(63,0),(53,11),(12,11)],1.13)
            polygon([(0,61),(63,61),(55,49),(12,49)],.78)
            line([(7,53),(8,13),(54,13),(54,54)],.78)
            for x in (10,53):
                rect(x,9,x+2,11,1.43);rect(x,52,x+2,54,.64)
            if k==9:
                rect(6,7,56,26,1.13)
                line([(6,26),(56,26)],.67)
                rect(29,29,34,37,.75);rect(30,29,33,31,1.35)
        elif k in (6,10):
            polygon([(0,12),(63,12),(58,28),(5,34)],1.17)
            polygon([(0,59),(63,59),(59,45),(5,47)],.76)
            line([(3,13),(35,12),(60,14)],1.30)
        elif k==8:
            line([(5,2),(27,17),(37,34),(53,46)],.75,2)
            line([(7,2),(29,17),(39,34),(55,46)],1.09)
            polygon([(17,11),(33,8),(51,31),(63,37),(54,42)],.88)
        elif k==14:
            rect(1,1,62,5,1.4);rect(1,58,62,62,.70)
            line([(9,19),(32,43),(54,18)],1.3,3)
    atlas.save(OUT/'atlas.png',optimize=True)

def shirt_uv(p,f):
    x,y,z=p
    if abs(f[:,0]).mean()>.17:
        u=.5+np.clip(z/.19,-.49,.49)
        v=(1.36-y)/.32
        return uv(2 if abs(x)>.298 else 0,u,v)
    # Same cut, independent front/back textures via the body-facing chart.
    return uv(0,(x+.18)/.36,(1.42-y)/.50)

def trouser_uv(p,f):
    x,y,z=p
    return uv(1,(abs(x)-.012)/.221,(1.02-y)/.74)

def top():
    p=Part('top')
    shell(p,[lambda q:q[:,1]-.947,lambda q:1.395-q[:,1],lambda q:.314-abs(q[:,0])],
          lambda q:.013+.016*soft(.15,.28,abs(q[:,0]))+.006*soft(.27,.31,abs(q[:,0])),
          shirt_uv)
    band(p,[(0,1.379,.005,.079,.073),(0,1.414,.008,.073,.067),(0,1.424,.010,.070,.065)],3)
    # Sewn rolled sleeve edge: cuff carries the sleeve's original arm morphs.
    shell(p,[lambda q:abs(q[:,0])-.282,lambda q:.319-abs(q[:,0]),lambda q:q[:,1]-1.002,lambda q:1.26-q[:,1]],
          lambda q:np.full(len(q),.034),lambda v,_:uv(2,.5+v[2]/.18,(abs(v[0])-.282)/.037))
    # Small maroon shoulder patch; fabric follows the arm rather than the torso.
    for side in [1,-1]:
        q=np.array([[side*.165,1.307,.047],[side*.208,1.288,.052],[side*.227,1.229,.061],[side*.186,1.245,.063]])
        p.patch(q,[(0,1,2),(0,2,3)],[uv(14,i,j) for i,j in [(0,0),(1,0),(1,1),(0,1)]],fit='all')
    return p

def bottom():
    p=Part('bottom')
    shell(p,[lambda q:q[:,1]-.237,lambda q:1.016-q[:,1],lambda q:.255-abs(q[:,0])],
          lambda q:.018+.022*soft(.22,.33,q[:,1])*(1-soft(.36,.46,q[:,1]))+.007*soft(.56,.70,q[:,1])*(1-soft(.72,.85,q[:,1])),
          trouser_uv)
    for s in [-1,1]:
        # Low-profile sewn cargo pockets from the underlayer sheet.
        box(p,(s*.143,.718,.046),(.062,.106,.037),5,fit='legs',rot=s*.82)
        ribbon(p,[(s*.133,.965,.047),(s*.162,.879,.044),(s*.153,.805,.033)],.014,10,fit='legs')
    return p

def chest():
    p=Part('chest_armor')
    shell(p,[lambda q:q[:,1]-1.010,lambda q:1.332-q[:,1],
             lambda q:.153-abs(q[:,0]),lambda q:np.maximum(.077-abs(q[:,0]),1.28-q[:,1])],
          lambda q:np.full(len(q),.030),lambda v,_:uv(4,(v[0]+.15)/.30,(1.33-v[1])/.32))
    for s in [-1,1]:
        ribbon(p,[(s*.105,1.325,-.071),(s*.105,1.359,.012),(s*.105,1.281,.111),(s*.108,1.118,.130)],.032,13)
        ribbon(p,[(s*.109,1.303,-.072),(s*.101,1.210,-.109),(s*.083,1.078,-.102)],.028,13)
    for x in [-.083,0,.083]:
        box(p,(x,1.077,.135),(.070,.096,.057),9,rot=x*2.8)
    for y in [1.185,1.222]:
        ribbon(p,[(-.110,y,.110),(0,y,.132),(.110,y,.110)],.019,4)
    return p

def waist():
    p=Part('waist')
    band(p,[(0,.960,.019,.152,.092),(0,.994,.019,.153,.091),(0,1.005,.019,.145,.086)],7,N=12)
    box(p,(0,.982,.128),(.068,.052,.032),15)
    for s in [-1,1]:
        box(p,(s*.118,.935,.095),(.070,.095,.056),9,rot=s*.42)
        box(p,(s*.161,.938,-.014),(.070,.092,.049),9,rot=s*1.35)
    return p

def legs():
    p=Part('legs')
    for s in [-1,1]:
        # High, separate thigh packs on two wrap straps and split knee shells.
        for y,ra,rz,z in [(.759,.093,.097,.025),(.689,.086,.082,.025)]:
            band(p,[(s*.091,y-.013,z,ra,rz),(s*.091,y+.014,z,ra*.993,rz)],7,fit='legs',N=12)
        box(p,(s*.178,.721,.019),(.092,.166,.061),9,fit='legs',rot=s*1.15)
        box(p,(s*.088,.480,.110),(.116,.147,.048),11,fit='legs',rot=s*.064)
        box(p,(s*.088,.477,.136),(.087,.114,.026),5,fit='legs',rot=s*.065)
    return p

def hands():
    p=Part('hands')
    shell(p,[lambda q:abs(q[:,0])-.408,lambda q:.473-abs(q[:,0]),lambda q:q[:,1]-.785],
          lambda q:np.full(len(q),.011),lambda v,_:uv(7,.5+v[2]/.19,(abs(v[0])-.408)/.065))
    shell(p,[lambda q:abs(q[:,0])-.405,lambda q:.425-abs(q[:,0]),lambda q:q[:,1]-.813],
          lambda q:np.full(len(q),.014),lambda v,_:uv(13,.5+v[2]/.19,(abs(v[0])-.405)/.020))
    return p

def shoes():
    p=Part('shoes')
    for s in [-1,1]:
        x=s*.087
        band(p,[(x,-.006,.043,.084,.131),(x,.034,.044,.083,.13),(x,.069,.038,.076,.123),
                (x,.106,.014,.074,.090),(x,.158,-.009,.066,.061),(x,.229,-.012,.070,.063),
                (x,.279,-.014,.076,.073),(x,.294,-.014,.077,.072)],12,fit='legs',N=10,cap=True)
        band(p,[(x,.235,-.012,.073,.067),(x,.258,-.014,.079,.075),(x,.284,-.014,.080,.076)],7,fit='legs',N=10)
        band(p,[(x,.121,-.003,.073,.073),(x,.139,-.006,.074,.071)],7,fit='legs',N=10)
        box(p,(x,.166,.066),(.060,.047,.021),13,fit='legs',rot=s*.06)
        box(p,(x,.08,.120),(.099,.048,.045),5,fit='legs',rot=s*.09)
    return p

def helmet():
    p=Part('helmet')
    band(p,[(0,1.396,.019,.070,.078),(0,1.440,.015,.105,.116),(0,1.508,.015,.111,.134),
            (0,1.574,.008,.118,.142),(0,1.640,.003,.113,.132),(0,1.699,.005,.086,.105),
            (0,1.725,.001,.046,.063)],5,'head',N=12,cap=True)
    # Low, broad forehead plate and the reference's single continuous maroon V.
    def mask(points,tile,scale=1,push=.0):
        q=np.array(points)*[scale,1,1]
        q[:,2]+=push
        u=[uv(tile,.5+x/.24,1-(y-1.44)/.22) for x,y,z in q]
        # Restore a common front winding after mirroring the visor half.
        winding=np.sum(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1))
        fs=[(0,i,i+1) if winding>0 else (0,i+1,i) for i in range(1,len(q)-1)]
        p.patch(q,fs,u,fit='head')
    mask([(0,1.559,.157),(-.084,1.592,.120),(-.083,1.635,.104),(-.045,1.668,.116),(0,1.649,.140),(.045,1.668,.116),(.083,1.635,.104),(.084,1.592,.120)],9)
    # Each half of the asymmetric angular V is non-overlapping at its seam.
    for s in [-1,1]:
        mask([(0,1.491,.151),(s*.037,1.517,.153),(s*.101,1.564,.103),(s*.100,1.595,.104),(s*.055,1.585,.143),(0,1.550,.164)],6,push=.006)
        mask([(0,1.466,.133),(s*.068,1.476,.115),(s*.112,1.536,.070),(s*.102,1.558,.101),(s*.041,1.511,.155)],4)
        box(p,(s*.114,1.544,-.007),(.064,.105,.131),5,'head',rot=s*.22)
        box(p,(s*.137,1.551,-.004),(.030,.054,.072),10,'head',rot=s*.27)
    box(p,(0,1.687,.111),(.074,.044,.044),3,'head')
    return p

def cloak():
    p=Part('cloak')
    # Fitted fabric cowl obscures the helmet-to-shirt gap when both are worn.
    band(p,[(0,1.296,.004,.125,.113),(0,1.352,.005,.100,.106),
            (0,1.404,.004,.086,.089),(0,1.412,.005,.087,.086)],8,N=14)
    # Wearer's right is screen left in the source. Two connected wrapping
    # surfaces produce the asymmetric front diagonal and pointed rear drape.
    across=[
       [(-.083,1.398,.077),(-.126,1.372,.107),(-.193,1.324,.084),(-.223,1.253,.047),(-.236,1.160,.012)],
       [( .028,1.383,.107),(-.044,1.342,.152),(-.110,1.300,.152),(-.199,1.242,.094),(-.254,1.118,.025)],
       [( .119,1.350,.064),( .052,1.329,.126),(-.050,1.275,.145),(-.144,1.205,.131),(-.240,1.098,.051)],
       [( .147,1.312,.018),( .071,1.303,.102),(-.038,1.241,.145),(-.134,1.173,.127),(-.233,1.034,.062)]]
    back=[
       [(-.083,1.398,-.068),(-.126,1.373,-.112),(-.206,1.313,-.096),(-.245,1.185,-.089),(-.268,.928,-.088)],
       [(-.012,1.390,-.098),(-.076,1.351,-.133),(-.134,1.299,-.139),(-.213,1.196,-.119),(-.248,.996,-.104)],
       [( .095,1.367,-.083),( .039,1.337,-.128),(-.048,1.294,-.143),(-.132,1.204,-.145),(-.203,1.055,-.115)],
       [( .147,1.312,.018),( .094,1.314,-.081),( .024,1.263,-.125),(-.051,1.212,-.132),(-.106,1.145,-.120)]]
    for surface in (across,back):
        p0=np.array(surface);q=p0.reshape(-1,3)
        tri=[t for i in range(3) for j in range(4) for t in ((i*5+j,(i+1)*5+j,i*5+j+1),((i+1)*5+j,(i+1)*5+j+1,i*5+j+1))]
        p.patch(q,tri,[uv(8,i/4,j/3) for j in range(4) for i in range(5)])
        # Thin painted maroon hem, sampled from the exact drape edge.
        i=3
        ar=np.array([p0[i]+(p0[i-1]-p0[i])*.15,p0[i]+(p0[i-1]-p0[i])*.50])
        ar[:,:,2]+=.005 if surface is across else -.005
        p.patch(ar.reshape(-1,3),[t for j in range(4) for t in ((j,j+5,j+1),(j+5,j+6,j+1))],[uv(10,j/4,i) for i in range(2) for j in range(5)])
    # Connect the folded outer edge on the shoulder.
    a=np.array(across)[:2,-1];b=np.array(back)[:2,-1]
    p.patch([a[0],a[1],b[0],b[1]],[(0,2,1),(1,2,3)],[uv(8,x,y) for x,y in [(0,0),(1,0),(0,1),(1,1)]])
    return p

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    make_atlas()
    for fn in (helmet,cloak,chest,top,bottom,waist,legs,hands,shoes):
        fn().export()
