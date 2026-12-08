"""Hair 5–9 fidelity update, preserving the body and Hair 1–4/10."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
import numpy as np
from PIL import Image
from transplant_head import read,mesh,emit
from build_layered_shag import Tresses,smoothed
from build_wardrobe_hair import emit_style
from fit_wip_headgear import fade

# Lower edge envelopes for angle from front towards nape. The 1.55
# group is the eye/brow line; jaw, ear and nape are independently cut.
HEMS={
'shag': [(0,1.552),(12,1.577),(24,1.586),(35,1.569),(49,1.478),(62,1.445),(75,1.470),(96,1.436),(119,1.421),(140,1.405),(159,1.425),(180,1.412)],
'pony': [(0,1.589),(18,1.597),(35,1.548),(49,1.454),(61,1.477),(75,1.518),(90,1.527),(105,1.502),(122,1.474),(147,1.460),(180,1.459)],
'maid': [(0,1.551),(10,1.551),(20,1.553),(29,1.555),(37,1.543),(45,1.501),(56,1.453),(75,1.441),(96,1.440),(120,1.452),(150,1.458),(180,1.462)],
'patrol': [(0,1.598),(15,1.584),(30,1.550),(46,1.475),(59,1.433),(78,1.420),(94,1.418),(120,1.426),(145,1.430),(180,1.427)],
'drill': [(0,1.552),(11,1.554),(22,1.549),(33,1.551),(43,1.527),(52,1.478),(64,1.456),(78,1.462),(95,1.491),(111,1.466),(136,1.458),(154,1.462),(180,1.452)],
}
STYLE={
'shag':(1.695,.109,.137,.115,.102,.115),
'pony':(1.690,.108,.142,.113,.097,.106),
'maid':(1.693,.108,.140,.113,.129,.112),
'patrol':(1.692,.110,.142,.120,.104,.112),
'drill':(1.691,.106,.144,.111,.102,.108),
}

def shell(ob,style):
    h,xr,zf,zb,xbot,zbot=STYLE[style]
    if style in ('maid','drill'):
        xr+=.007;zb+=.007;zbot+=.010
        if style=='drill':xbot+=.005
    refs=HEMS[style]
    # Side/end silhouette sample density is intentional and keeps
    # forehead cutouts independent of larger rear facets.
    deg=np.array(sorted(set(range(-180,181,15))|{s*a for a,_ in refs for s in (-1,1)}))
    th=np.deg2rad(deg);c=np.cos(th);s=np.sin(th);ad=abs(deg)
    s[ad==180]=0.
    hy=np.interp(ad,*np.asarray(refs).T)
    if style in ('pony','patrol'):
        # Sweep to left of front view; shorter and flatter on the open
        # right temple. Asymmetry is geometric, not an atlas shadow.
        sgn=-1 if style=='pony' else -1
        slant=np.maximum(sgn*s,0)
        hy-= (.050 if style=='pony' else .042)*slant*fade(c,.04,.55)
        hy+= .036*np.maximum(-sgn*s,0)*fade(c,.23,.62)
        hy+= (.014 if style=='pony' else 0)*fade(c,.55,.88)
    if style in ('maid','drill'):
        for a in (13,30):hy+=.0075*np.exp(-((ad-a)/2.3)**2)
    if style=='shag':
        hy+=.005*np.cos(11*th)*(1-fade(c,.3,.95))
    rows=[]
    def ring(x,y,z,uvv):
        uvv=np.broadcast_to(uvv,x.shape)
        x=x.copy();y=y.copy();z=z.copy()
        x[0]=x[-1]=0.
        y[0]=y[-1]=(y[0]+y[-1])*.5
        z[0]=z[-1]=(z[0]+z[-1])*.5
        rows.append([ob.point((xx,yy,zz),(2.43+deg[j]/465,v)) for j,(xx,yy,zz,v) in enumerate(zip(x,y,z,uvv))])
    for i,(y,rx,rz,v) in enumerate([(h-.006,.37,.36,.025),(h-.022,.59,.61,.073),(h-.056,.84,.83,.132),
                                    (h-.096,.99,1.,.215)]):
        rad=1+.012*np.cos(th*11) if style in ('shag','maid','drill') else 1+.007*np.cos(th*7)
        zz=.008+np.where(c>0,zf,zb)*rz*c*rad
        x=xr*rx*s*rad
        yy=y+.002*np.sin(4*th)+.005*np.maximum(c,0)**3*int(i==3)
        ring(x,yy,zz,v)
    # Segmented outward flare for the bob, controlled jaw line in every
    # other cut. Front depth narrows toward bangs so they hug the brow.
    for k in (.41,.75,1.,1.035):
        f=min(k,1.); r0=.99*xr*s
        rb=xbot*s* (1+.015*np.cos(12*th))
        y4=h-.096+.005*np.maximum(c,0)**3+.002*np.sin(4*th)
        yy=(1-f)*y4+f*hy
        x=(1-f)*r0+f*rb
        front=np.maximum(c,0)
        ztop=.008+np.where(c>0,zf,zb)*c
        zbotpos=.006+np.where(c>0,.128,zbot)*c
        zz=(1-f)*ztop+f*zbotpos
        if style=='maid':
            bell=np.sin(np.pi*.78*f)*np.maximum(abs(s),.2)
            x+=np.sign(x)*.009*bell
            x-=np.sign(x)*.004*fade(f,.77,1)*(1-.25*front)
            zz-=.006*bell*(1-front)
        if style=='patrol':
            x+=.006*np.sin(np.pi*f)*front
            zz+=.009*fade(-s,.20,.75)*fade(c,.14,.76)*np.sin(np.pi*f)
        if style=='shag':
            rear=1-fade(c,-.33,.42)
            zz-=.007*rear*np.cos(9*th)*f
            x+=.004*np.sign(x)*np.cos(7*th)*f*(1-front)
        if k>1:
            x*=.946
            zz=.012+(zz-.012)*.945
            yy+=.003
        ring(x,yy,zz,.24+f*.34+np.maximum(0,1.56-yy)*.44+(f>.99)*.018)
    tip=ob.point((-.003,h,.006),(2.42,.009))
    for a,b in zip(rows[0],rows[0][1:]):ob.f.append((tip,a,b))
    for a,b in zip(rows,rows[1:]):ob.stripe(a,b)

def strand(ob,profile,twist=0.,n=6,interval=(.16,.53),v=(.08,.65)):
    ob.lock(profile,turn=twist,interval=interval,v=v,sides=n)

def color_part(ob,points,faces,u0,u1,v0,v1):
    a=len(ob.p)
    for j,p in enumerate(points):
        ob.point(p,(2+(u0 if j%2 else u1),v0+(v1-v0)*(j/(len(points)-1))))
    ob.f.extend([tuple(a+i for i in tri) for tri in faces])

def strap(ob,center,rx,rz,height,style):
    x,y,z=center
    u0,u1=(.84,.871) if style=='gold' else (.916,.966)
    th=np.linspace(0,np.pi*2,11)
    L=[ob.point((x+rx*np.sin(a),y+.010*np.cos(a),z+rz*np.cos(a)),(2+u0,.82+j*.004)) for j,a in enumerate(th)]
    R=[ob.point((x+rx*np.sin(a),y-.016+height+.010*np.cos(a),z+rz*np.cos(a)),(2+u1,.82+j*.004)) for j,a in enumerate(th)]
    ob.stripe(L,R)

def build(style):
    ob=Tresses();shell(ob,style)
    if style=='shag':
        # One thin leaf flyaway, two separated side feather cuts and
        # staggered nape tips, tucked into rather than floating over dome.
        strand(ob,[(.006,1.679,.004,.010,.009),(.004,1.709,.002,.016,.010),
          (-.010,1.738,-.003,.012,.007),(-.022,1.754,-.012,0,0)],n=5)
        for s in (-1,1):
            strand(ob,[(s*.061,1.646,-.037,.025,.012),(s*.101,1.606,-.046,.022,.017),
              (s*.129,1.578,-.065,0,0)],twist=s*.52,interval=(.36,.62))
            strand(ob,[(s*.082,1.537,-.065,.025,.017),(s*.093,1.472,-.088,.019,.013),
              (s*.110,1.420,-.078,0,0)],twist=s*.51,interval=(.33,.60))
            strand(ob,[(s*.028,1.484,-.089,.032,.015),(s*.049,1.423,-.119,.025,.012),
              (s*.064,1.393,-.108,0,0)],twist=s*.42,interval=(.29,.62))
    if style=='pony':
        # Large set of forehead angles: one sweeping, tapered leaf
        # carries the fringe across the brow; the temple on the open
        # side remains distinct. Single broad tail tapers and is tied.
        strand(ob,[(.027,1.675,.058,.022,.012),(-.014,1.631,.101,.041,.020),
          (-.056,1.575,.131,.040,.013),(-.080,1.508,.107,.025,.013),
          (-.078,1.471,.082,0,0)],twist=-.44,n=7,interval=(.28,.64))
        strand(ob,[(.062,1.632,.057,.022,.014),(.088,1.580,.063,.019,.018),
          (.102,1.532,.060,.017,.015),(.088,1.448,.038,0,0)],twist=.42,n=6)
        strand(ob,[(.006,1.661,-.079,.027,.021),(.011,1.705,-.108,.042,.038),
          (.018,1.699,-.149,.052,.044),(.026,1.646,-.171,.054,.039),
          (.032,1.557,-.165,.049,.040),(.041,1.449,-.176,.054,.036),
          (.050,1.343,-.179,.045,.043),(.049,1.257,-.161,.034,.035),
          (.029,1.195,-.144,0,0)],twist=-.12,n=8,interval=(.36,.68),v=(.03,.773))
        tie(ob)
    if style=='patrol':
        strand(ob,[(.025,1.674,.048,.026,.014),(-.023,1.622,.109,.039,.019),
          (-.055,1.572,.129,.039,.015),(-.078,1.519,.113,.021,.011),
          (-.080,1.492,.092,0,0)],twist=-.30,n=7,interval=(.25,.61))
        strand(ob,[(.049,1.654,.052,.021,.013),(.074,1.606,.080,.024,.017),
          (.103,1.556,.070,.022,.016),(.097,1.464,.056,.017,.011),
          (.089,1.424,.039,0,0)],twist=.47,n=6)
    if style=='maid':
        # Calm bell flares at the two lower side edges. Tiny bevels
        # near cheeks avoid the flat-front "helmet" effect.
        for s in (-1,1):
            strand(ob,[(s*.073,1.622,.063,.018,.009),(s*.103,1.553,.071,.025,.013),
              (s*.112,1.489,.064,.019,.011),(s*.101,1.450,.051,0,0)],
              twist=s*.54,n=5,interval=(.31,.58))
    if style=='drill':
        for s in (-1,1):
            drill(ob,s)
    return ob

def tie(ob):
    center=np.array([.009,1.691,-.099])
    axis=np.array([.07,.84,-.54]);axis/=np.linalg.norm(axis)
    right=np.array([1.,0.,0.]);depth=np.cross(axis,right)
    th=np.linspace(0,2*np.pi,13)
    rows=[]
    for j,w in enumerate((-.008,.008)):
        rows.append([ob.point(center+w*axis+.038*np.sin(a)*right+.029*np.cos(a)*depth,
                      (2.849+.017*j,.815+i*.005)) for i,a in enumerate(th)])
    ob.stripe(*rows)

def drill(ob,s):
    # Mirrored broad corkscrew. A compressed eight-vertex cross-section
    # rotates as it narrows; raised ribs trace one uninterrupted twist.
    profile=[
      (.071,1.634,-.040,.035,.029,0.),
      (.124,1.651,-.062,.053,.045,.25),
      (.163,1.630,-.065,.061,.051,.83),
      (.163,1.588,-.066,.056,.044,1.48),
      (.171,1.551,-.067,.050,.039,2.30),
      (.162,1.511,-.071,.040,.033,3.05),
      (.178,1.478,-.061,.031,.026,3.90),
      (.153,1.446,-.058,.022,.020,4.74),
      (.166,1.424,-.050,.012,.014,5.55)]
    rows=[]
    N=8
    t=np.linspace(0,2*np.pi,N+1)
    for j,(x,y,z,rx,rz,phase) in enumerate(profile):
        L=[]
        for i,a in enumerate(t):
            # An alternating raised ridge on the broad facets rotates
            # with the drill. Larger turns are at top, tips fan inward.
            u=a+phase
            r=1+.13*np.cos(a*2)+.08*np.cos(a*3)
            yy=y+.012*np.sin(a)*(.92-.43*j/len(profile))
            p=(s*(x+rx*np.sin(u)*r),yy,z+rz*np.cos(u)*r)
            L.append(ob.point(p,(2.04+.70*i/N,.16+.062*j)))
        rows.append(L)
    tip=ob.point((s*.151,1.399,-.045),(2.38,.73))
    lockroot=ob.point((s*.072,1.634,-.041),(2.36,.145))
    k=len(ob.f)
    for a,b in zip(rows[0],rows[0][1:]):ob.f.append((lockroot,b,a))
    for a,b in zip(rows,rows[1:]):ob.stripe(a,b)
    for a,b in zip(rows[-1],rows[-1][1:]):ob.f.append((a,tip,b))
    if s<0:ob.f[k:]=[t[::-1] for t in ob.f[k:]]
    # Fluted black fabric wraps the attached roots; both ribbon blades
    # attach to the same geometry, with light rose linings.
    strap(ob,(s*.119,1.635,-.061),.042,.040,.040,'black')
    strap(ob,(s*.107,1.665,-.063),.036,.035,.006,'gold')
    pts=[(s*.084,1.640,-.032),(s*.107,1.676,-.055),(s*.126,1.714,-.071),
         (s*.134,1.669,-.083),(s*.147,1.650,-.074),(s*.136,1.675,-.055),
         (s*.141,1.704,-.069),(s*.171,1.681,-.088),(s*.164,1.644,-.077)]
    color_part(ob,pts,[(0,1,3),(1,2,3),(2,5,3),(3,5,4),(4,5,8),(5,6,7),(5,7,8)],.927,.961,.79,.923)

def pigment(path,style):
    yy,xx=np.indices((256,256))
    x=xx+2.5*np.sin(yy*.019+xx*.043)
    strands=.031*np.cos(x*.46)+.021*np.cos(x*1.12)+.011*np.cos(x*2.31)
    shine=np.exp(-((yy-(46+5*np.cos(xx*.027)))/(15 if style=='maid' else 20))**2)
    shade=.835+strands+( .21 if style in ('maid','drill') else .16)*shine-.12*(yy/255)
    if style=='shag':shade+=.045*np.cos(xx*.21+yy*.068)
    if style=='drill':shade+=.061*np.cos(xx*np.pi/33.0)+.039*np.cos(yy*np.pi/17.0+xx*.02)
    shade=np.round(np.clip(shade,.58,1.16)*32)/32
    basis={'shag':(189,168,136),'pony':(184,173,140),'maid':(185,175,143),'patrol':(194,171,138),'drill':(191,171,137)}[style]
    img=np.full((256,256,4),255,np.uint8)
    img[:,:,:3]=np.clip(shade[...,None]*np.array(basis),0,255).astype(np.uint8)
    img[191:,209:228,:3]=np.array((180,139,76))
    img[191:,228:,:3]=np.array((47,37,44))
    img[191:,209:,3]=80
    img[191:,209:,:3]=np.clip(img[191:,209:,:3]*(.91+.12*np.sin(xx[191:,209:]*.7)+.095*np.cos(yy[191:,209:]*.37))[...,None],0,255)
    Image.fromarray(img).save(path,optimize=True)

def radial_limit(q,outer,faces,margin=.004):
    # Intersect a horizontal radius against the fitted headgear mesh.
    # When the gear has no surface at that height/angle, leave the
    # below-brim hair untouched (including visible tails).
    center=np.column_stack((np.zeros(len(q)),q[:,1],np.full(len(q),.012)))
    ray=q-center
    r=np.linalg.norm(ray,axis=1)
    ray/=np.maximum(r[:,None],1e-7)
    a,b,c=np.moveaxis(outer[faces],1,0)
    e=b-a; f=c-a
    h=np.cross(ray[:,None],f[None,:])
    det=np.einsum('mni,ni->mn',h,e)
    good=abs(det)>1e-9
    inv=np.divide(1.,det,out=np.zeros_like(det),where=good)
    pts=center[:,None]-a[None,:]
    u=inv*np.einsum('mni,mni->mn',pts,h)
    cross=np.cross(pts,e[None,:])
    v=inv*np.einsum('mi,mni->mn',ray,cross)
    length=inv*np.einsum('ni,mni->mn',f,cross)
    ok=good&(u>=-1e-6)&(v>=-1e-6)&((u+v)<=1.000001)&(length>0)
    furthest=np.where(ok,length,0).max(1)
    use=furthest>.043
    d=np.where(use,np.maximum(0,r-furthest+margin),0.)
    # Worn hair may thin against the head but must not collapse across
    # a distant surface or make a folded lower hem.
    return q-ray*np.minimum(d,.026)[:,None]

def fit_special(new,style,assets):
    _,a,t,m=new
    p=a['POSITION']; x,y,z=p.T
    # Protect the dense fringe near the brow where the visor needs a
    # gentle tuck, without pushing it into the original scalp.
    avg=fade(abs(x),.031,.073)
    v=m['VisorFit']['POSITION']
    v*=np.where(z>.066,.32+.68*avg,1.)[:,None]
    m['VisorFit']['NORMAL']=smoothed(p+v,t)-a['NORMAL']
    # Edge-on high accessories and tail mounts go behind the cap crown
    # or under the helmet. Leave the visible below-rim silhouette.
    if style in ('drill','pony','shag'):
        for k in ('CapFit','ArmorFit'):
            q=p+m[k]['POSITION']
            ident=fade(y,1.623,1.682)
            if style=='drill':
                outer=fade(abs(x),.095,.147)*ident
                q[:,0]*=1-.21*outer
                q[:,1]-=.040*outer
            if style=='shag':
                top=fade(y,1.686,1.731)
                q[:,1]-=.075*top
            if style=='pony':
                tie=(1-fade(z,-.132,-.081))*ident
                q[:,1]-=.027*tie
                q[:,2]+=.012*tie
            m[k]={'POSITION':q-p,'NORMAL':smoothed(q,t)-a['NORMAL']}
    if (assets/'w115_armor_helmet.gltf').is_file():
        _,out,faces,_=mesh(read(assets,'w115_armor_helmet'))
        q=p+m['ArmorFit']['POSITION']
        q=radial_limit(q,out['POSITION'],faces)
        m['ArmorFit']={'POSITION':q-p,'NORMAL':smoothed(q,t)-a['NORMAL']}

def main(assets):
    d=read(assets,'female_body')
    parts=[mesh(d,i) for i in range(len(d[0]['meshes']))]
    assert len(parts)==11 and parts[10][0]=='Hair10'
    for i,style in enumerate(('shag','pony','maid','patrol','drill'),5):
        new=emit_style('Hair'+str(i),build(style),parts[i],assets)
        fit_special(new,style,assets)
        parts[i]=new
        pigment(assets/f'retro_hair_{i}.png',style)
        print(new[0],len(new[2]),len(new[3]))
    with TemporaryDirectory(dir=assets) as tmp:
        tmp=Path(tmp)
        emit(tmp,'female_body',parts,atlas=True)
        f=tmp/'female_body.gltf'
        out=json.loads(f.read_text())
        for k in ('images','materials','samplers','textures'):
            if k in d[0]:out[k]=d[0][k]
        f.write_text(json.dumps(out,separators=(',',':'))+'\n')
        for k in ('female_body.gltf','female_body.bin'):(tmp/k).replace(assets/k)

if __name__=='__main__':main(Path(sys.argv[1]))
