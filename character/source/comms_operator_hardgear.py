"""Comms Operator hard gear: exact shared topology and paint, fitted per base."""
from pathlib import Path
import json

import numpy as np
from PIL import Image, ImageDraw
from cloaked_operator_helmet import earclip, normalized
from transplant_head import emit, mesh, read

ASSETS = Path(__file__).resolve().parents[1] / "assets"
ATLAS = ASSETS / "comms_operator_shared"
INKS = {
    "edge": (39, 38, 44), "band": (56, 54, 59), "pad": (57, 52, 57), "joint": (65, 62, 66),
    "ear": (53, 52, 60), "cup": (65, 63, 71), "bevel": (82, 78, 83), "steel": (123, 114, 115),
    "plate": (130, 123, 130), "light": (149, 139, 144), "left": (123, 116, 123), "right": (110, 106, 115),
    "low": (100, 97, 108), "low2": (112, 108, 117), "rivet": (133, 103, 96), "tab": (99, 84, 84)
}
PLATES = {"plate", "light", "left", "right", "low", "low2"}


def paint():
    ATLAS.mkdir(exist_ok=True)
    img = Image.new("RGB", (256, 256), INKS["edge"])
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(98602)
    for i, (key, rgb) in enumerate(INKS.items()):
        ox, oy = i % 4 * 64, i // 4 * 64
        for x in range(0, 64, 3):
            for y in range(0, 64, 3):
                v = tuple(map(int, np.array(rgb) + rng.integers(-3, 4)))
                d.rectangle((ox+x, oy+y, ox+min(x+2,63), oy+min(y+2,63)), fill=v)
        if key in PLATES:
            for j in range(22):
                x, y = rng.integers(5, 58, size=2)
                v = tuple(map(int,np.array(rgb)+rng.choice([-8,-5,8,10])))
                d.line((ox+x,oy+y,ox+x+int(rng.integers(1,5)),oy+y-1),fill=v)
        elif key in ("band", "pad"):
            for x in (3, 7, 55, 59):
                d.line((ox+x,oy+1,ox+x,oy+62),fill=tuple(c-10 if x%2 else c+8 for c in rgb))
        elif key in ("cup", "ear", "joint"):
            for x in range(17, 34, 7):
                d.line((ox+x,oy+46,ox+x+12,oy+46),fill=tuple(c-14 for c in rgb),width=2)
    img.save(ATLAS/"hardgear_atlas.png", optimize=True)


class Model:
    def __init__(self):
        self.vert=[]; self.uv=[]; self.tri=[]

    def face(self, p, ink, outward, uv=None):
        p=np.asarray(p,dtype=float)
        n=np.cross(p[1]-p[0],p[2]-p[0])
        if uv is None:
            keep=[i for i in range(3) if i!=int(np.argmax(abs(n)))]
            q=p[:,keep]; uv=(q-q.min(axis=0))/np.maximum(np.ptp(q,axis=0),.005)
        uv=np.array(uv)
        if n@outward<0:
            p=p[::-1];uv=uv[::-1]
        i=list(INKS).index(ink)
        off=len(self.vert)
        self.vert.extend(p)
        self.uv.extend((np.asarray([i%4*64+4,i//4*64+4])+uv*54+.5)/256)
        if len(p)==3:
            t=[(0,1,2)]
        else:
            keep=[i for i in range(3) if i!=int(np.argmax(abs(n)))]
            try: t=earclip(p[:,keep])
            except ValueError: t=[(0,j,j+1) for j in range(1,len(p)-1)]
        self.tri.extend(tuple(off+j for j in f) for f in t)

    def panel(self, p, outward, ink, border="edge", bevel="bevel", gap=.008, bevel_size=.85):
        p=np.asarray(p)
        out=np.asarray(outward,dtype=float)
        center=p.mean(axis=0)
        if len(p)<3: raise ValueError("Panel requires three vertices")
        mid=p+.45*gap*out
        top=center+(p-center)*bevel_size+gap*out
        for j in range(len(p)):
            k=(j+1)%len(p)
            guide=(p[j]+p[k])*.5-center + .001*out
            self.face([p[j],p[k],mid[k],mid[j]],border,guide)
            self.face([mid[j],mid[k],top[k],top[j]],bevel,guide+.02*out)
        self.face(top,ink,out)

    def tube(self, centers, rad, ink, n=4, reference=(0,0,1), cap=True):
        centers=np.asarray(centers,dtype=float)
        radius=np.broadcast_to(np.asarray(rad).reshape(-1), (len(centers),))
        a=np.arange(n)*2*np.pi/n+np.pi/4
        frames=[]
        for i in range(len(centers)):
            t=normalized(centers[min(i+1,len(centers)-1)]-centers[max(0,i-1)])
            d=normalized(np.cross(t,reference)); f=np.cross(t,d)
            frames.append(centers[i]+radius[i]*(np.cos(a)[:,None]*d+np.sin(a)[:,None]*f))
        for i in range(len(centers)-1):
            for j in range(n):
                k=(j+1)%n
                self.face([frames[i][j],frames[i][k],frames[i+1][k],frames[i+1][j]],ink,
                          (frames[i][j]+frames[i][k])*.5-centers[i])
        if cap:
            self.face(frames[0],ink,centers[0]-centers[1])
            self.face(frames[-1],ink,centers[-1]-centers[-2])

    def ribbon(self, centers, widths, half_depth, ink, edge="edge"):
        centers=np.array(centers)
        up=np.array([1,0,0])
        rings=[]
        for i,c in enumerate(centers):
            tangent=normalized(centers[min(i+1,len(centers)-1)]-centers[max(0,i-1)])
            cross=normalized(np.cross(tangent,up))
            stride=np.cross(cross,tangent)*widths[i]*.5
            depth=cross*half_depth
            rings.append([c-stride-depth,c+stride-depth,c+stride+depth,c-stride+depth])
        for i in range(len(rings)-1):
            for j in range(4):
                k=(j+1)%4
                self.face([rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]],ink if j%2==0 else edge,
                          (rings[i][j]+rings[i][k])*.5-centers[i],[(0,.1),(1,.1),(1,.9),(0,.9)])
        self.face(rings[0],edge,centers[0]-centers[1])
        self.face(rings[-1],edge,centers[-1]-centers[-2])


def headset():
    m=Model()
    # Flat, lightly padded arc; not a scalp cap. Z is forward; -X is wearer right.
    arc=np.array([(-.129,1.552,-.018),(-.141,1.600,-.012),(-.130,1.645,-.007),
                  (-.103,1.690,-.001),(-.054,1.716,.003),(0,1.724,.004),
                  (.054,1.716,.003),(.103,1.690,-.001),(.130,1.645,-.007),
                  (.141,1.600,-.012),(.129,1.552,-.018)])
    for i in range(len(arc)-1):
        j=i+1
        a,b=arc[i],arc[j]
        da=normalized([a[0],a[1]-1.548,0]); db=normalized([b[0],b[1]-1.548,0])
        z1=np.array([0.,0.,.012]); thick=.008
        v=np.array([a-z1,a+z1,b+z1,b-z1])
        u=v+np.array([da,da,db,db])*thick
        m.face(u,"band",da+db)
        m.face(v,"pad",-da-db)
        for l,k,d in ((0,3,-1),(1,2,1)):
            m.face([v[l],v[k],u[k],u[l]],"edge",(0,0,d))
        if i in (2,3,4,5,6,7):
            c=v.mean(axis=0)
            vv=c+(v-c)*.86-(da+db)*.0046
            inner=c+(v-c)*.86-(da+db)*.0001
            m.face(vv,"pad",-da-db)
            for j in range(4):
                k=(j+1)%4
                m.face([inner[j],inner[k],vv[k],vv[j]],"joint",(vv[j]+vv[k])*.5-c)
    # Dark ear cushions with compact angular shells and inset face.
    ear=[(1.580,-.030),(1.583,-.004),(1.567,.016),(1.536,.016),
         (1.513,.000),(1.514,-.026),(1.531,-.041),(1.559,-.042)]
    for s in (-1,1):
        d=(s,0,0)
        m.panel([(s*.109,y,z) for y,z in ear],d,"pad",gap=.019,bevel_size=.94)
        m.panel([(s*.130,1.550+(y-1.550)*.94,-.012+(z+.012)*.89) for y,z in ear],
                d,"cup",gap=.018,bevel_size=.78)
        m.panel([(s*.149,y,z) for y,z in [(1.563,-.023),(1.566,-.009),(1.552,.001),
                                           (1.539,-.006),(1.538,-.025),(1.552,-.030)]],
                d,"ear",gap=.002,bevel_size=.86)
        # Flat external rail narrows toward the headband.
        m.panel([(s*.139,1.571,-.022),(s*.141,1.610,-.016),
                 (s*.141,1.611,-.002),(s*.139,1.578,.001)],
                d,"joint",gap=.005,bevel_size=.86)
    # Tall single antenna; thicker articulated collar then thin whip.
    m.tube([(-.147,1.565,-.023),(-.149,1.600,-.023),(-.151,1.625,-.024)],
           [.008,.008,.005],"joint")
    m.tube([(-.151,1.617,-.024),(-.154,1.744,-.026),(-.155,1.760,-.026)],
           [.0041,.0035,.0032],"edge")
    m.tube([(-.155,1.751,-.026),(-.155,1.764,-.026)],[.0045,.0045],"joint")
    # Opposite ear boom runs forward and inward with a little mic capsule.
    m.tube([(.147,1.532,.002),(.143,1.509,.034),(.111,1.485,.080),
            (.071,1.470,.111),(.044,1.467,.127)],[.0044,.0042,.0039,.0037,.0037],"edge",
           n=5,reference=(0,1,0))
    m.tube([(.056,1.468,.120),(.041,1.466,.132),(.031,1.464,.132)],
           [.0061,.0070,.005],"joint",n=6,reference=(0,1,0))
    return m


# Armor master returns planar X/Y silhouette and a signed fitting depth.
# Design units: x,y metres, z signed distance above fitted front/back carriers.
def harness():
    m=Model()
    front=[(-.077,1.300),(-.044,1.309),(.044,1.309),(.077,1.300),
           (.107,1.256),(.086,1.218),(.074,1.163),(.049,1.158),
           (-.049,1.158),(-.074,1.163),(-.086,1.218),(-.107,1.256)]
    back=[(-.067,1.311),(-.045,1.322),(.045,1.322),(.067,1.311),
          (.098,1.266),(.078,1.208),(.069,1.176),(.045,1.184),
          (-.045,1.184),(-.069,1.176),(-.078,1.208),(-.098,1.266)]

    def plate(poly, s):
        vec=np.array([0,0,s])
        base=np.c_[poly,np.full(len(poly),s*(.024 if s>0 else .022))]
        core=np.asarray(poly).mean(axis=0)
        top=np.c_[core+(np.asarray(poly)-core)*.91,np.full(len(poly),s*(.034 if s>0 else .029))]
        for k in range(len(poly)):
            j=(k+1)%len(poly)
            guide=np.r_[((base[k]+base[j])*.5)[:2]-core,.055*s]
            m.face([base[k],base[j],top[j],top[k]],"bevel",guide)
        # Full row edges connect exactly: plate break and central polished face.
        mid_top=np.asarray([[x,y,s*(.041 if s>0 else .035)] for x,y in
                            ([(-.061,1.251),(-.050,1.271),(.050,1.271),(.061,1.251),(.049,1.213),(-.049,1.213)]
                             if s>0 else [(-.051,1.267),(-.045,1.286),(.045,1.286),(.051,1.267),(.048,1.208),(-.048,1.208)])])
        d0,d1,d2,d3,d4,d5=mid_top
        for points,ink in [
            ([top[0],top[1],top[2],top[3],d2,d1],"light" if s>0 else "plate"),
            ([top[3],top[4],d3,d2],"right"),([top[4],top[5],top[6],d4,d3],"plate"),
            ([top[6],top[7],top[8],top[9],d5,d4],"low"),
            ([top[9],top[10],top[11],d0,d5],"left"),([top[11],top[0],d1,d0],"light"),
            ([d1,d2,d3,d0],"plate"),([d0,d3,d4,d5],"low2"),
        ]: m.face(points,ink,vec)
        # Rivet heads sit over the front surface. Raster paint preserves a small head silhouette without round bolts.
        for i in (0,1,2,3,4,6,7,8,9,11):
            p=top[i]*.90+np.r_[core,s*(.041 if s>0 else .035)]*.10
            p[2]+=s*.003
            rr=.0027
            m.face([p+[rr,0,0],p+[0,rr,0],p+[-rr,0,0],p+[0,-rr,0]],"rivet",vec)
        if s<0:
            p=[(-.029,1.296,s*.040),(.029,1.296,s*.040),(.029,1.280,s*.040),(-.029,1.280,s*.040)]
            m.panel(p,vec,"left",gap=.002,bevel_size=.90)
    plate(front,1)
    plate(back,-1)
    m.plate_end=len(m.vert)
    # Shoulder straps bridge front and back across a true top surface.
    for s in (-1,1):
        m.ribbon([(s*.067,1.295,.026),(s*.082,1.326,.027),(s*.102,1.354,.026),
                  (s*.108,1.377,.0),(s*.101,1.356,-.027),(s*.087,1.329,-.025),
                  (s*.069,1.306,-.023)], [.034]*7,.004,"band")
        # Two narrow flank bands meet their plate edges instead of floating as pouches.
        for y in (1.191,1.219):
            m.ribbon([(s*.074,y,.024),(s*.103,y+.001,.024),(s*.119,y+.008,.0),
                      (s*.096,y+.017,-.024),(s*.068,y+.028,-.024)], [.018]*5,.004,"band")
        for zsign,b_y in ((1,1.320),(-1,1.325)):
            # Buckle outline remains readable at native pixel scale.
            c=np.array([s*.085,b_y,zsign*.040])
            pts=np.array([[-.014,-.009,0],[.014,-.009,0],[.014,.009,0],[-.014,.009,0]])+c
            inner=(pts-c)*[.79,.63,1]+c
            for j in range(4):
                k=(j+1)%4
                m.face([pts[j],pts[k],inner[k],inner[j]],"steel",(0,0,zsign))
            m.face(inner+[0,0,zsign*.0003],"joint",(0,0,zsign))
    return m


def sample(pts, tri, xy, direction):
    """Ray-project body anchors, interpolating continuous shape deltas."""
    a,b,c=pts[tri].transpose(1,0,2)
    p=a[:,:2]; u=b[:,:2]-p; v=c[:,:2]-p; q=xy-p
    den=u[:,0]*v[:,1]-v[:,0]*u[:,1]
    den_safe=np.where(abs(den)>1e-10,den,1)
    w1=(q[:,0]*v[:,1]-q[:,1]*v[:,0])/den_safe
    w2=(u[:,0]*q[:,1]-u[:,1]*q[:,0])/den_safe
    w0=1-w1-w2
    z=a[:,2]*w0+b[:,2]*w1+c[:,2]*w2
    ok=(abs(den)>1e-10)&(np.minimum(np.minimum(w0,w1),w2)>=-1e-5)
    if not ok.any(): return None
    i=int(np.argmax(np.where(ok,z*direction,-np.inf)))
    return float(z[i]),tri[i],np.asarray([w0[i],w1[i],w2[i]])


def fit_harness(p, body, sex, plate_end):
    bp=body[1]["POSITION"].astype(float); bt=body[2]
    # Exclude sleeves and armpit wall; disjoint arms never anchor armor.
    keep=(np.abs(bp[:,0])<(.174 if sex=="male" else .152))&(bp[:,1]>1.095)&(bp[:,1]<1.39)
    bt=bt[np.sum(keep[bt],axis=1)>=2]
    xscale=1.15 if sex=="male" else 1.
    fitted=p.copy()
    all_targets={k:np.zeros_like(p) for k,d in body[3].items() if "POSITION" in d and k not in
                 ("IdleArms","IdleWide","IdleThicknessPlus","IdleThicknessMinus","ChestDownL","ChestDownR")
                 and np.abs(d["POSITION"][keep]).max()>1e-7}
    for i,(x,y,z) in enumerate(p):
        x*=xscale
        is_plate=i<plate_end
        if is_plate:
            # Lift the chest plate's hem nearer the visible upper chest,
            # in line with the concept's short center armor panel.
            if z>0: y+=.014*np.clip((1.273-y)/.095,0,1)
        direction=1 if z>=0 else -1
        ang=np.clip((abs(z)-.005)/.016,0,1)
        # The flank straps wrap around the torso instead of exploding to the projected front/back edges.
        wrap=(np.clip((abs(x)/xscale-.105)/.018,0,1)*
              np.clip((1.248-y)/.014,0,1)) * (1-ang*.24)
        if y>1.358 and not is_plate:
            clearance=np.clip((y-1.348)/.024,0,1)
            y+=.003*clearance
            ang*=1-clearance
        q=np.array([x,y])
        a=sample(bp,bt,q,direction)
        if a is None:
            for sx,sy in ((.94,-.008),(.86,-.016),(.74,-.022),(.60,-.032)):
                a=sample(bp,bt,[x*sx,y+sy],direction)
                if a is not None: break
        if a is None: raise ValueError(f"{sex}: no torso anchor around {q}")
        surface,ids,ww=a
        center=sample(bp,bt,[0,np.clip(y,1.123,1.360)],direction)
        if center is not None and direction>0:
            # Avoid turning individual bust lobes into armor dimples, while
            # retaining a shallow central front facet across both bases.
            surface=max(surface,center[0]-.021*(abs(x)/.135)+.004)
        elif center is not None:
            surface=min(surface,center[0]+.018*(abs(x)/.135))
        # Clothing remains visible beneath metal with a few millimetres of
        # neutral air; the atlas art, not a second shell, supplies paint wear.
        seat=.005
        projected=seat + (surface-seat)*ang*(1-wrap)
        if is_plate:
            # Real armor is much smoother than the underlying anatomy and
            # follows a single broad center plane rather than skintight lobes.
            taps=[]
            for sx,sy in ((.0,-.020),(.055,-.020),(.0,0.),(.055,0.),(.0,.020),(.055,.020)):
                hit=sample(bp,bt,[sx,min(y+sy,1.364)],direction)
                if hit is not None: taps.append(hit[0])
            if taps:
                nominal=.67*max(direction*np.asarray(taps))+.33*np.mean(direction*np.asarray(taps))
                projected=direction*(nominal-.013*(abs(x)/.13)**1.5)+direction*.009
            wrap=0
        elif abs(x)/xscale>.101 and y<1.249:
            # Keep the belt bands clear of the sleeves and in continuous
            # contact with the hanging chest plate edges instead of opening spikes.
            projected*=.88
        # The offset channel carries plate, webbing, and buckle relief,
        # not clearance for an assumed bulky jacket. Preserve that relief
        # while moving its whole depth stack closer to the wearer.
        fitted[i]=[x+np.sign(x)*.006*wrap,y,.64*z+projected]
        for k,v in all_targets.items():
            shift=ww@body[3][k]["POSITION"][ids]
            if direction<0 and k in ("BustPlus","BustMinus"):
                continue
            shift[2]*=ang*(1-wrap)
            if is_plate and k in ("BustPlus","BustMinus","UpperTorsoPlus","UpperTorsoMinus"):
                mean_ids,mean_w=ids,ww
                mid=sample(bp,bt,[abs(x)*.44,y],direction)
                if mid is not None: _,mean_ids,mean_w=mid
                center_delta=(mean_w@body[3][k]["POSITION"][mean_ids])
                shift[2]=.45*shift[2]+.55*center_delta[2]
                if k.startswith("Bust"):
                    # Armor stays near the same height/width while its anchors
                    # follow the chest's depth. Don't inflate it like cloth.
                    shift[0]*=.22
                    shift[1]*=.31
            v[i]=shift
    return fitted, {k:{"POSITION":v} for k,v in all_targets.items() if np.max(np.abs(v))>1e-7}


def attributes(m):
    p=np.asarray(m.vert)
    uv=np.asarray(m.uv)
    tri=np.asarray(m.tri)
    return p,uv,tri


def normals(p,tri):
    t=p[tri]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    a=np.zeros_like(p)
    for i in tri.T:
        np.add.at(a,i,n)
    return normalized(a)


def write_asset(sex,slot,master,body):
    p,uv,tri=attributes(master)
    if slot=="ears":
        if sex=="male":
            p=(p-[0,1.551,0])*[1.026,.998,1.009]+[0,1.562,.001]
        heads=body[1]["POSITION"][:,1]>1.52
        targets={k:{"POSITION":np.tile(np.median(body[3][k]["POSITION"][heads],axis=0),(len(p),1))}
                 for k in ("HeightPlus","HeightMinus")}
    else:
        p,targets=fit_harness(p,body,sex,master.plate_end)
    out=ASSETS/f"comms_operator_{sex}"
    out.mkdir(exist_ok=True)
    emit(out,slot,[(slot,{"POSITION":p,"NORMAL":normals(p,tri),"TEXCOORD_0":uv},tri,targets)],True)
    g=out/(slot+".gltf"); info=json.loads(g.read_text())
    info["asset"]["generator"]="CharStudio Comms Operator shared hard gear"
    info["images"][0]["uri"]="../comms_operator_shared/hardgear_atlas.png"
    info["materials"][0]["name"]="Comms Operator painted hard gear"
    info["materials"][0]["pbrMetallicRoughness"]["roughnessFactor"]=.94
    info["textures"][0]["sampler"]=0
    info["samplers"]=[{"magFilter":9728,"minFilter":9728,"wrapS":33071,"wrapT":33071}]
    g.write_text(json.dumps(info,separators=(",",":"))+"\n")
    print(sex,slot,len(p),"vertices",len(tri),"triangles", len(targets),"fit targets")


def main():
    paint()
    master={"ears":headset(),"chest_armor":harness()}
    for sex in ("female","male"):
        body=mesh(read(ASSETS,sex+"_body"))
        for slot,model in master.items():
            write_asset(sex,slot,model,body)


if __name__=="__main__":
    main()
