"""Transplant the v1.1.6 female head and apply the approved male turnaround sculpt."""
from argparse import ArgumentParser
from pathlib import Path
import json
import numpy as np
import transplant_head as gl

DONOR_CUT=1.4165
BODY_CUT=1.409
UPPER_JOIN=1.4210
CROWN=1.656900715
DONOR_CROWN=1.6800000
OPTIONS=('LowerChin','LowerChin')

def smooth(a,l,r):
    q=np.clip((a-l)/(r-l),0.,1.)
    return q*q*(3.-2.*q)

def study(p):
 # All measurements are in metres. Only the head and visible neck change.
 x,y,z=p.T
 ax=np.abs(x)
 def bell(v,c,w):return np.exp(-((v-c)/w)**2)
 def smooth(l,h,t):
  u=np.clip((t-l)/(h-l),0,1);return u*u*(3-2*u)
 q=p.copy()
 face=smooth(-.021,.059,z)
 neck=smooth(1.377,1.415,y)*(1-smooth(1.432,1.473,y))
 jaw=bell(y,1.460,.041)*face
 jaw_angle=bell(y,1.464,.032)*bell(ax,.054,.027)*smooth(-.010,.029,z)
 chin=bell(y,1.429,.024)*bell(ax,.016,.040)*smooth(.046,.085,z)
 cheek=bell(y,1.500,.038)*bell(ax,.066,.034)*smooth(.014,.078,z)
 brows=bell(y,1.554,.019)*bell(ax,.044,.036)*smooth(.043,.096,z)
 bridge=bell(y,1.530,.050)*bell(ax,0,.024)*smooth(.058,.108,z)
 q[:,0]=x*(1+.18*jaw+.14*jaw_angle+.073*cheek+.145*neck)+.003*np.tanh(x/.020)*chin
 q[:,1]=y-.005*jaw_angle-.006*chin+.003*brows
 q[:,2]=z+.010*chin+.006*jaw_angle+.006*brows+.007*bridge-.004*cheek
 # Widen the nape only enough to support the squarer jaw.
 q[:,2]-=.006*neck*(1-smooth(-.040,.026,z))
 return q

def shade_normals(module,p,t):
    _,i=np.unique(p.round(6),axis=0,return_inverse=True)
    tri=p[t]
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    a=np.zeros((int(i.max())+1,3),dtype=float)
    for j in range(3):np.add.at(a,i[t[:,j]],n)
    return module.norm(a[i])


def cut_radii(points,triangles,query):
    tri=points[triangles]
    a=tri.reshape(-1,3)
    b=np.roll(tri,-1,axis=1).reshape(-1,3)
    center=np.array((0.,-.004))
    result=[]
    for x,y,z in query:
        direction=np.array([x,z])-center
        direction/=max(np.linalg.norm(direction),1.e-9)
        k=(a[:,1]-y)*(b[:,1]-y)<0
        cut=a[k]+(b[k]-a[k])*((y-a[k,1])/(b[k,1]-a[k,1]))[:,None]
        raw=np.full((len(tri)*3,2),np.nan)
        raw[k]=cut[:,(0,2)]-center
        raw=raw.reshape(-1,3,2)
        raw=raw[np.sum(np.isfinite(raw[:,:,0]),axis=1)==2]
        vals=raw[np.isfinite(raw[:,:,0])].reshape(-1,2,2)
        A,B=vals[:,0],vals[:,1]
        delta=B-A
        ortho=np.array((-direction[1],direction[0]))
        d=delta@ortho
        u=np.divide(-(A@ortho),d,out=np.full(len(A),np.nan),where=abs(d)>1.e-10)
        f=(u>=0)&(u<=1)
        q=A[f]+delta[f]*u[f,None]
        radius=q@direction
        result.append(np.max(radius,initial=-np.inf))
    return np.array(result)


def refit_hair(module,source,body,original,stage):
    name,a,t,m=source
    p=a['POSITION'].astype(float); n=a['NORMAL'].copy()
    _,b,tf,ms=body; _,old,tt,_=original
    q=b['POSITION']
    qs=q+ms[OPTIONS[1]]['POSITION']
    hnew=np.maximum(cut_radii(q,tf,p),cut_radii(qs,tf,p))
    hold=cut_radii(old['POSITION'],tt,p)
    valid=np.isfinite(hnew)&np.isfinite(hold)
    r=np.sqrt(p[:,0]**2+(p[:,2]+.004)**2)
    dr=np.zeros_like(r)
    dr[valid]=np.clip(hnew[valid]-hold[valid],-.012,.031)
    known=(valid & (r>=hold-.009))
    desired=np.maximum(r+.86*dr,hnew+.003)
    dr[known]=desired[known]-r[known]
    q=p.copy()
    q[:,0]+=(dr/np.maximum(r,.001))*p[:,0]
    q[:,2]+=(dr/np.maximum(r,.001))*(p[:,2]+.004)
    if stage>=3:
        # A modest air gap over the brow plate leaves room for the
        # forehead between vertices, not simply at the ring samples.
        x,y,z=q.T
        front=smooth(z,.031,.097)
        fringe=smooth(y,1.515,1.556)*(1-smooth(y,1.642,1.676))
        q[:,2]+=front*fringe*(.0135+.0055*(1-smooth(abs(x),.055,.096)))
        rear=(1-smooth(z,-.086,-.037))*(1-smooth(y,1.556,1.617))
        q[:,2]+=rear*.009
        wave=(.50+.50*np.cos(np.arctan2(x,z+.005)*9))
        q[:,1]+=(.0044-.0115*wave)*rear
        # Opposing sweeps are the same native two hair meshes, with
        # quietly articulated tips and no global button-like cap.
        center=smooth(y,1.627,1.680)*(1-smooth(abs(x),.018,.088))
        q[:,1]+=center*(.004+.004*(np.sin(x*67.0)**2))
    fringe=smooth(q[:,2],.052,.110)*smooth(q[:,1],1.515,1.549)*(1-smooth(q[:,1],1.607,1.644))
    temple=np.exp(-((abs(q[:,0])-.071)/.027)**2-((q[:,1]-1.569)/.031)**2)*smooth(q[:,2],.047,.090)
    q[:,2]+=.006*fringe+.011*temple
    normal=module.norm(n+shade_normals(module,q,t)-shade_normals(module,p,t))
    a['POSITION']=q
    a['NORMAL']=normal
    old_cap=p+m['CapFit']['POSITION']
    canopy=1-smooth(p[:,1],1.563,1.594)
    cap=old_cap+(q-p)*(.69*canopy[:,None])
    # Retain silhouette and clearance of the unshifted cap crown; allow
    # only the lower fringe and temple roots to follow head registration.
    preserving=(1-smooth(p[:,1],1.601,1.636))*.92
    cap=cap*(1-preserving[:,None])+q*preserving[:,None]
    cap[:,2]=np.minimum(cap[:,2],.159+.008*(1-smooth(cap[:,1],1.54,1.61)))
    m['CapFit']={'POSITION':cap-q,'NORMAL':shade_normals(module,cap,t)-shade_normals(module,q,t)}
    visor=q.copy()
    tuck=smooth(q[:,1],1.494,1.515)*(1-smooth(q[:,1],1.556,1.589))*smooth(q[:,2],.043,.091)
    visor[:,2]-=tuck*np.maximum(0,visor[:,2]-(.115-.032*smooth(abs(q[:,0]),.052,.106)))
    lens_side=(smooth(abs(q[:,0]),.065,.110)*smooth(q[:,2],.022,.070)*
               smooth(q[:,1],1.477,1.509)*(1-smooth(q[:,1],1.554,1.585)))
    visor[:,0]-=.032*lens_side*np.sign(q[:,0])
    m['VisorFit']={'POSITION':visor-q,'NORMAL':shade_normals(module,visor,t)-shade_normals(module,q,t)}
    return name,a,t,m



def register(p, square=False):
    q=study(p)
    x,y,z=q.T.copy()
    # Match the male neck's width at the seam, not across the jaw.
    collar=(1-smooth(p[:,1],DONOR_CUT,1.454))*(1-smooth(z,.044,.070))
    q[:,0]=x*(1+.18*collar)
    yoff=CROWN-DONOR_CROWN
    neck_lift=UPPER_JOIN-(DONOR_CUT+yoff)
    blend=(1-smooth(p[:,1],DONOR_CUT,1.480))*(1-smooth(z,.045,.077))
    chin_level=np.exp(-((y-1.426)/.020)**2)*smooth(z,.060,.090)
    q[:,1]=y+yoff+neck_lift*blend+.0065*chin_level
    q[:,2]=z+(z-.003)*.095*collar+.003*collar
    if square:
        jaw=np.exp(-((y-1.454)/.024)**2)*smooth(z,.025,.075)
        q[:,0]+=x*.085*jaw
        q[:,1]-=.0024*jaw
        q[:,2]+=.0029*jaw
    return q

def body_fit(male, donor):
    name,a,t,m=male
    _,b,td,md=donor
    # The supplied mockup was made with the female default LowerChin active.
    # Blend the same donor morph before sculpting and restore the male option separately.
    b={k:v.copy() for k,v in b.items()}
    b['TEXCOORD_0'][:,0]-=2.
    gl.BASE_CUT=BODY_CUT
    gl.DONOR_CUT=DONOR_CUT
    gl.register_mesh=lambda a,m: None
    def apply(attrs, targets, _offset):
        raw=attrs['POSITION'].copy()
        delta=targets['LowerChin']
        p=raw+delta['POSITION']
        n=attrs['NORMAL'].copy()+delta['NORMAL']
        eps=2e-5
        def normal(square: bool):
            jac=np.stack([(register(p+e,square)-register(p-e,square))/(2*eps) for e in np.eye(3)*eps],axis=2)
            return gl.norm(np.einsum('nji,nj->ni',np.linalg.inv(jac),n))
        base=register(p)
        base_norm=normal(False)
        delta['POSITION'][:]=register(p,True)-base
        delta['NORMAL'][:]=normal(True)-base_norm
        attrs['POSITION'][:]=base
        attrs['NORMAL'][:]=base_norm
        attrs['TEXCOORD_1'][:]=[1.,0.]
        # Above the neck, stature is a rigid vertical move, not face scaling.
        for key,vertical in [('HeightPlus',.22),('HeightMinus',-.18)]:
            targets[key]['POSITION'][:]=[0.,vertical,0.]
            targets[key]['NORMAL'][:]=0.
    gl.donor_transform=apply
    return gl.join_body((name,a,t,m),('Female donor',b,td,{k:v for k,v in md.items() if k=='LowerChin'}),0.)

def fit_gear(assets,path,stem):
    doc,blob=gl.read(assets,stem)
    model=doc['meshes'][0]; prim=model['primitives'][0]
    a={k:gl.array(doc,blob,v) for k,v in prim['attributes'].items()}
    t=gl.array(doc,blob,prim['indices']).reshape(-1,3) if 'indices' in prim else np.arange(len(a['POSITION'])).reshape(-1,3)
    targets={n:{k:gl.array(doc,blob,i) for k,i in v.items()} for n,v in zip(model['extras']['targetNames'],prim['targets'])}
    p=a['POSITION'].copy()
    if stem=='visor':
        a['POSITION'][:,0]*=1.16
        a['POSITION'][:,2]+=.019+.017*smooth(p[:,2],.013,.095)+.019*smooth(abs(p[:,0]),.063,.09)*smooth(p[:,2],.014,.048)
    else:
        a['POSITION'][:,0]*=1.052
        a['POSITION'][:,1]+=.011
        a['POSITION'][:,2]+=.032*smooth(p[:,2],.008,.106)
    a['NORMAL']=gl.norm(a['NORMAL']+shade_normals(gl,a['POSITION'],t)-shade_normals(gl,p,t))
    gl.emit(path,stem,[(model['name'],a,t,targets)])

def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('original',type=Path)
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    assert args.original.resolve()!=args.output.resolve()
    args.output.mkdir(parents=True,exist_ok=True)
    raw=gl.read(args.original,'male_body')
    male=gl.mesh(raw)
    donor=gl.mesh(gl.read(args.original,'female_body'))
    graft=body_fit(male,donor)
    hair=[refit_hair(gl,gl.mesh(raw,i),graft,male,2) for i in range(1,len(raw[0]['meshes']))]
    gl.emit(args.output,'male_body',[graft,*hair],atlas=True)
    p=args.output/'male_body.gltf';j=json.loads(p.read_text())
    for field in ('materials','textures','images','samplers'):
        if field in raw[0]:j[field]=raw[0][field]
    p.write_text(json.dumps(j,separators=(',',':'))+'\n')
    for stem in ("cap","visor"):fit_gear(args.original,args.output,stem)

if __name__=='__main__':
    main()
