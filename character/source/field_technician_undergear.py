"""Field Technician thin black spectacles and gray crew neck, shared masters."""
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw
from transplant_head import emit, mesh, read
from comms_operator_hardgear import Model, INKS, normals, attributes
from cloaked_operator_refit import surface_pairs
from w115_charcoal import Body, clip, normalize_n, smooth

ASSETS=Path(__file__).resolve().parents[1]/"assets"
SHARED=ASSETS/"field_technician_shared"
ATLAS="undergear_atlas.png"


def atlas():
    SHARED.mkdir(exist_ok=True)
    im=Image.new("RGB",(256,256),(44,42,48))
    d=ImageDraw.Draw(im)
    rng=np.random.default_rng(38402)
    for i,col in enumerate(((107,103,109),(96,94,101))):
        ox=i*128
        for y in range(128):
            for x in range(128):
                dy=max(0,y-11)
                wash=(2.5*np.sin(x*.033+y*.020)+1.6*np.cos(x*.130-y*.080)-
                      4.9*dy/116+rng.integers(-2,3)+(0 if x%3 else -1))
                if y<7: wash+=7 if x%3 else 0
                if y in (7,8): wash-=14
                if y in (122,125): wash-=7
                d.point((ox+x,y),fill=tuple(int(np.clip(c+wash,0,255)) for c in col))
        # Sparse soft weave marks and small cloth-only direction changes.
        for coords, adjust in [(((15,76),(31,71),(42,69)),-6),
                               (((86,47),(102,53),(110,59)),4),
                               (((12,107),(27,101),(38,101)),-5)]:
            pts=[(ox+x,y) for x,y in coords]
            d.line(pts,fill=tuple(c+adjust for c in col),width=1)
    for i,col in enumerate(((29,27,33),(37,35,40),(55,51,58),(43,42,46))):
        ox=i*64
        d.rectangle((ox,128,ox+63,255),fill=col)
        for y in range(134,256):
            k=int(round(3*np.sin((y-129)/17)))
            d.line((ox,y,ox+62,y),fill=tuple(c+k for c in col))
    im.save(SHARED/ATLAS,optimize=True)


def eyewear():
    m=Model()
    # Reference is rectangular, not round lab goggles: only tiny chamfers and
    # a short molded bridge. The eye holes truly contain no faces.
    for side in (-1,1):
        outside=np.array([( .013,1.534),(.019,1.540),(.078,1.542),(.086,1.537),
                          (.086,1.506),(.079,1.499),(.024,1.497),(.017,1.502)],dtype=float)
        center=outside.mean(axis=0)
        inside=center+(outside-center)*[.884,.798]
        def plane(p, gap):
            x,y=p.T
            z=.132-.023*(abs(x)/.086)**1.49+.002*(y-1.520)/.024
            return np.c_[x*side,y,z+gap]
        outer=plane(outside,0)
        outer_beveled=plane(center+.985*(outside-center),.0015)
        inner=plane(inside,.0015)
        inner_back=plane(inside,-.0030)
        rear=plane(outside,-.0030)
        for i in range(8):
            j=(i+1)%8
            hint=np.r_[side*((outside[i,0]+outside[j,0])*.5-center[0]),
                        (outside[i,1]+outside[j,1])*.5-center[1],.005]
            m.face([outer_beveled[i],outer_beveled[j],inner[j],inner[i]],
                   "band" if i in (0,1,2) else "edge",(0,0,1))
            m.face([outer[i],outer[j],outer_beveled[j],outer_beveled[i]],
                   "bevel" if i in (0,1,2) else "band",hint)
            m.face([rear[i],rear[j],outer[j],outer[i]],"edge",hint)
            m.face([inner[i],inner[j],inner_back[j],inner_back[i]],"edge",-hint)
            m.face([rear[i],rear[j],inner_back[j],inner_back[i]],"edge",(0,0,-1))
        # Operable little hinge and temples. Continue flush to each ear; tips
        # fall behind the pinna rather than crossing through it.
        m.tube([(side*.084,1.533,.109),(side*.091,1.532,.095),(side*.095,1.531,.051),
                (side*.098,1.529,.004),(side*.096,1.521,-.020),(side*.093,1.511,-.032)],
               [.0033,.0038,.0033,.0030,.0035,.0033],"joint",n=4,reference=(0,1,0))
        m.panel([(side*.087,1.536,.113),(side*.090,1.536,.099),
                 (side*.092,1.527,.098),(side*.088,1.527,.111)],
                (side,0,0),"band",gap=.0022,bevel_size=.88)
    m.tube([(-.018,1.526,.127),(-.008,1.530,.135),(0,1.531,.137),
            (.008,1.530,.135),(.018,1.526,.127)],
           [.0037,.0031,.003,.0031,.0037],"band",n=4,reference=(0,0,1))
    p,uv,t=attributes(m)
    # Canonical rectangular frame geometry uses the four dark detail swatches.
    ink_name=list(INKS)
    indices=np.floor(uv[:,0]*4).astype(int)+4*np.floor(uv[:,1]*4).astype(int)
    swatch={"edge":0,"band":1,"bevel":2,"joint":3}
    new_x=np.array([swatch[ink_name[i]] for i in indices])
    suv=np.c_[(new_x+.1+(uv[:,0]*4)%1*.76)*.25,
              .508+((uv[:,1]*4)%1)*.44]
    return p,suv,t


def shirt_anchors(b):
    r,y,z,x=b.raw,b.y,b.z,b.x
    # Scoop center front subtly; retain full shoulder cover. Use the same
    # cut on every mesh variant through welded interpolation anchors.
    f=smooth(z,.019,.061)
    curve=.024*smooth(abs(x),.026,.055)
    edge=np.minimum(1.394,1.386-.015*f+curve)
    collar_dist=edge-y
    sleeve_dist=93-r
    hem=y-1.014
    keep=(collar_dist,sleeve_dist,hem)
    records=[]
    for tri in b.t:
        if any(np.all(cut[tri]<-1e-7) for cut in keep):
            continue
        w=np.eye(3)
        for cut in keep:
            w=np.asarray(clip(w,cut[tri]))
            if len(w)<3: break
        if len(w)<3: continue
        rest=w@b.p[tri]
        front=rest[:,2].mean()>.019
        u=.5+rest[:,0]/.55
        v=(w@collar_dist[tri]+.035*smooth(abs(rest[:,0]),.057,.083))/.380
        # Map one continuous knit collar band in texture: 0-7 pixels within
        # each chart, then interpolating into the rest of the crew shirt.
        uv=np.c_[((0 if front else 128)+2+.97*np.clip(u,0,1)*126)/256,
                  (2+np.clip(v,0,1)*124)/256]
        # Min clearance is 2.7 mm; ribbed binding protrudes less than 1 mm.
        lip=.0008*(1-smooth(w@collar_dist[tri],.002,.010))
        pad=.0034+lip+.0007*smooth(w@r[tri],88,92)+.0018*smooth(abs(rest[:,0]),.054,.101)*smooth(rest[:,1],1.221,1.35)
        records.append((tri,w,uv,pad))
    return records


def shirt(records,b,registered_ids):
    source,weights,pad=[],[],[]
    uv,tri=[],[]
    for orig,w,tex,ofs in records:
        off=len(source)
        source.extend(np.tile(registered_ids[orig],(len(w),1)))
        weights.extend(w)
        uv.extend(tex)
        pad.extend(ofs)
        tri.extend((off,off+j,off+j+1) for j in range(1,len(w)-1))
    source,weights,pad=np.asarray(source),np.asarray(weights),np.asarray(pad)
    uv,tri=np.asarray(uv),np.asarray(tri)
    def blend(arr):
        return np.einsum("ij,ijk->ik",weights,arr[source])
    n=normalize_n(blend(b.normal))
    p=blend(b.p)+n*pad[:,None]
    targets={}
    for key,d in b.s.items():
        dp=blend(d["POSITION"])+blend(b.normal_delta[key])*pad[:,None]
        if np.max(np.abs(dp))>1e-7:
            targets[key]={"POSITION":dp}
    return p,n,uv,tri,targets


def write(base,slot,p,n,uv,tri,targets):
    dst=ASSETS/f"field_technician_{base}"
    dst.mkdir(exist_ok=True)
    emit(dst,slot,[(slot,{"POSITION":p,"NORMAL":n,"TEXCOORD_0":uv},tri,targets)],True)
    g=dst/(slot+".gltf")
    data=json.loads(g.read_text())
    data["asset"]["generator"]="CharStudio Field Technician shared undergear"
    data["images"][0]["uri"]="../field_technician_shared/"+ATLAS
    data["materials"][0]["name"]="Charcoal spectacles and layer knit"
    data["materials"][0]["pbrMetallicRoughness"]["roughnessFactor"]=.94
    data["textures"][0]["sampler"]=0
    data["samplers"]=[{"magFilter":9728,"minFilter":9728,"wrapS":33071,"wrapT":33071}]
    g.write_text(json.dumps(data,separators=(",",":"))+"\n")
    print(base,slot,len(p),"vertices",len(tri),"triangles",len(targets),"fit targets")


def build():
    atlas()
    raw={sex:mesh(read(ASSETS,sex+"_body")) for sex in ("female","male")}
    bodies={sex:Body(data) for sex,data in raw.items()}
    female=bodies["female"]
    anchors=shirt_anchors(female)
    ids={"female":np.arange(len(female.p)),"male":surface_pairs(female,bodies["male"])}
    # Weld UV splits of the same skin point to one male carrier.
    for i in np.unique(female.copies):
        q=np.flatnonzero(female.copies==i)
        if len(q)>1:
            j=int(np.argmin(np.linalg.norm(bodies["male"].p[ids["male"][q]]-female.p[q[0]],axis=-1)))
            ids["male"][q]=ids["male"][q[j]]
    fits={sex:shirt(anchors,b,ids[sex]) for sex,b in bodies.items()}
    # Remove collapsed correspondence faces and duplicate UV/normal/morph
    # vertices using a combined signature. Both exports keep identical indices.
    cols=[]
    shared_valid=None
    for q,n,tex,ft,d in fits.values():
        cols.extend((q,n,tex,*[i["POSITION"] for i in d.values()]))
        a,c,e=q[ft].transpose(1,0,2)
        valid=np.linalg.norm(np.cross(c-a,e-a),axis=1)>1e-8
        shared_valid=valid if shared_valid is None else shared_valid&valid
    _,unique,lookup=np.unique(np.round(np.column_stack(cols),6),axis=0,
                              return_index=True,return_inverse=True)
    p,uv,tri=eyewear()
    p[:,1]-=.003*smooth(p[:,2],.02,.095)
    for sex,b in bodies.items():
        e=p.copy()
        if sex=="male":
            x,y,z=e.T
            front=smooth(z,.015,.104)
            x*=.99
            y+=.006+.013*front
            z+=.007*front
        head=b.y>1.513
        targets={k:{"POSITION":np.tile(np.median(b.s[k]["POSITION"][head],axis=0),(len(e),1))}
                 for k in ("HeightPlus","HeightMinus")}
        write(sex,"eyewear",e,normals(e,tri),uv,tri,targets)
        q,n,tex,ft,d=fits[sex]
        write(sex,"underwear_top",q[unique],n[unique],tex[unique],lookup[ft[shared_valid]],
              {k:{"POSITION":a["POSITION"][unique]} for k,a in d.items()})


if __name__=="__main__":
    build()
