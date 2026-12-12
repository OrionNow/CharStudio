"""Build a body-con lab dress with no independent padding or rigid hardware."""
import numpy as np
from PIL import ImageDraw
import json
import w115_classic_lab as design

b=design.base
m=b.g
P=b.BODY
T=b.TRI
D=np.stack([b.DELTA[key] for key in b.KEYS])
STEM='w115_classic_lab_dress'
FIT=.0032
SEAM=.808
HEM=.542

def bodice(mesh):
    x,_,z=b.RAW.T
    row=b.ROWS
    # Short sleeves and collar are part of the fabric on the body,
    # not separate pieces crossing the outer coat.
    neck=np.full(len(row),145.)
    # Keep the two layers' cutouts from chafing at the cropped armpit.
    width=55.+4.*b.ramp(147,168,row)*(1-b.ramp(181,213,row))+34*b.ramp(231,280,row)
    stop=np.where((abs(x)>50.) & (row<230),216.,415.)
    limits=(row-neck,width-abs(x),stop-row,P[:,1]-SEAM)
    pad=b.BN*FIT
    for ids in T:
        poly=[(1.,0.,0.),(0.,1.,0.),(0.,0.,1.)]
        for lim in limits:
            v=lim[ids]
            poly=m.clip(poly,lambda w:np.dot(w,v))
        if len(poly)<3:
            continue
        w=np.asarray(poly)
        face=(P+pad)[ids]
        points=w@face
        d=np.einsum('iq,kqj->ikj',w,D[:,ids,:])
        persp=0 if z[ids].mean()>0 else 1
        uv=[b.panel_uv(persp,(u+60)/120,(648-h-145)/160) for u,h,_ in w@b.RAW[ids]]
        mesh.patch(points,uv,[(0,j,j+1) for j in range(1,len(w)-1)],d)

def pencil_skirt(mesh):
    # The body supplies the outer boundary at each height. Draw one
    # cloth surface spanning the gap between the legs, not two tubes.
    # Tangent planes surround the real silhouette instead of relying on
    # generic ellipse radii; keep the same ring angles for all morphs.
    count=36
    theta=np.arange(count)*2*np.pi/count
    vectors=np.stack((np.sin(theta),np.cos(theta)),axis=1)
    inv=np.linalg.inv(np.stack((vectors,np.roll(vectors,1,axis=0)),axis=1))
    e=np.unique(np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),axis=1),axis=0)
    e=e[np.all(b.ROWS[e]>=253.,axis=1)]
    edge_index={tuple(edge):i for i,edge in enumerate(e)}
    face_edges=np.array([[edge_index.get(tuple(sorted((t[j],t[(j+1)%3]))),-1) for j in range(3)] for t in T])
    geometry=[]
    deformation=[]
    for h in np.linspace(SEAM+.034,HEM,13):
        q=P[e,1]-h
        ix=(q[:,0]*q[:,1]<0)
        seg=e[ix]
        u=q[ix,0]/(q[ix,0]-q[ix,1])
        cross=P[seg[:,0]]*(1-u[:,None])+P[seg[:,1]]*u[:,None]
        delta=D[:,seg[:,0]]*(1-u[None,:,None])+D[:,seg[:,1]]*u[None,:,None]
        maps=np.full(len(e),-1)
        maps[ix]=np.arange(len(seg))
        lookup=np.where(face_edges>=0,maps[face_edges],-1)
        crossings=lookup[(lookup>=0).sum(1)==2]
        line_ix=crossings[crossings>=0].reshape(-1,2)
        pad=FIT+.0018*(1-b.ramp(SEAM-.033,SEAM+.013,h))
        def ring(points):
            rad=np.max(points[:,[0,2]]@vectors.T,axis=0)+pad
            xz=np.einsum('ijk,ik->ij',inv,np.stack((rad,np.roll(rad,1)),axis=1))
            # Above the leg separation follow the actual curved silhouette.
            # A convex wrap in the waist can bridge concavities and add bulk.
            outward=(vectors+np.roll(vectors,1,axis=0))*.5
            outward/=np.linalg.norm(outward,axis=1,keepdims=True)
            curve=points[line_ix][:,:,[0,2]]
            a=curve[:,0]
            v=curve[:,1]-a
            tangent=outward[:,::-1]*np.array([1.,-1.])
            qa=a@tangent.T
            qv=v@tangent.T
            with np.errstate(divide="ignore",invalid="ignore"):
                along=np.where(abs(qv)>1e-8,-qa/qv,-2.)
            radius=(a@outward.T)+along*(v@outward.T)
            hit=np.max(np.where((along>=0)&(along<=1)&(radius>0),radius,-1.),axis=0)
            offset=outward*(hit+pad+.0006)[:,None]
            high=b.ramp(.808,.848,h)
            high=np.where(hit>0,high*.42,0.)
            xz=xz*(1-high[:,None])+offset*high[:,None]
            return np.c_[xz[:,0],np.full(count,np.median(points[:,1])),xz[:,1]]
        base=ring(cross)
        geometry.append(base)
        deformation.append(np.stack([ring(cross+d)-base for d in delta],axis=1))
    geometry=np.array(geometry); deformation=np.array(deformation)
    assert geometry.shape==(13,36,3)
    for i in range(len(geometry)-1):
        for j in range(count):
            k=(j+1)%count
            ids=[(i,j),(i+1,j),(i,k),(i+1,k)]
            front=np.cos(theta[j]-.5*np.pi/count)+np.cos(theta[k]-.5*np.pi/count)>0
            uv=[b.panel_uv(4 if front else 5,.5+.49*np.sin(theta[col]-np.pi/count),row/(len(geometry)-1)) for row,col in ids]
            mesh.patch([geometry[a] for a in ids],uv,[(0,1,2),(2,1,3)],[deformation[a] for a in ids])

def fabric(stem):
    art=design.ink(stem)
    d=ImageDraw.Draw(art)
    # The belt and buckle are inked into the fabric, not volume added
    # around the waist. Keep the subtle charcoal/plum palette.
    for i in (0,1):
        dx=i*128
        d.rectangle((dx,191,dx+127,213),fill='#24202a')
        d.line((dx,191,dx+127,191),fill='#5b4e5a',width=2)
        d.line((dx,212,dx+127,212),fill='#1f1b25',width=2)
        if i==0:
            d.rectangle((55,190,72,213),outline='#b4a9b0',width=2)
            d.line((63,200,69,200),fill='#b4a9b0',width=2)
        d.rectangle((dx,256,dx+127,323),fill='#37313b')
        d.line((dx+27,256,dx+34,323),fill='#413742',width=2)
        d.line((dx+99,256,dx+92,323),fill='#413742',width=2)
        d.line((dx,12,dx+127,12),fill='#615260',width=2)
    return art

def add_under_coat_shape():
    # Tuck only the hidden hip panels where the stock coat's front edges
    # curve inward. With the coat off, the sheath preserves its own fit.
    path=b.ASSETS/(STEM+'.gltf')
    binary=path.with_suffix('.bin')
    doc=json.loads(path.read_text())
    mesh=doc['meshes'][0]
    primitive=mesh['primitives'][0]
    acc=doc['accessors'][primitive['attributes']['POSITION']]
    view=doc['bufferViews'][acc['bufferView']]
    data=bytearray(binary.read_bytes())
    pos=np.frombuffer(bytes(data),'<f4',acc['count']*3,view.get('byteOffset',0)+acc.get('byteOffset',0)).reshape(-1,3)
    x,y,z=pos.T
    hip=b.ramp(.747,.815,y)*(1-b.ramp(.908,.985,y))*b.ramp(.087,.135,abs(x))
    # Under the coat's rear hem, keep a slight clearance even when the
    # stance and inseam settings raise the hem disproportionately.
    hem=(1-b.ramp(.542,.612,y))*(1-b.ramp(-.050,.012,z))
    delta=np.ascontiguousarray(np.column_stack((-.011*np.sign(x)*hip,.022*hem,-.017*np.tanh(z/.052)*hip)),dtype='<f4')
    data.extend(bytes(-len(data)%4))
    av=len(doc['bufferViews'])
    doc['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=delta.nbytes))
    data.extend(delta.tobytes())
    ai=len(doc['accessors'])
    doc['accessors'].append(dict(bufferView=av,componentType=5126,count=len(pos),type='VEC3',min=delta.min(0).tolist(),max=delta.max(0).tolist()))
    primitive['targets'].append(dict(POSITION=ai))
    mesh['extras']['targetNames'].append('LabUnderCoat')
    mesh['weights'].append(0.)
    doc['buffers'][0]['byteLength']=len(data)
    binary.write_bytes(data)
    path.write_text(json.dumps(doc,separators=(',',':'))+'\n')

if __name__=='__main__':
    b.texture=fabric
    g=b.Garment()
    bodice(g)
    pencil_skirt(g)
    g.emit(STEM)
    add_under_coat_shape()
