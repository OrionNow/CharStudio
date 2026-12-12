"""Build one helmet master and fit it to both CharStudio heads.

Geometry, topology, UVs, and painted material are shared by the two outputs.
The fit is a single body-local scale and translation per base; height movement
is copied from the rigid head channels of that base.
"""

from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
from transplant_head import read, mesh, emit


ASSETS = Path(__file__).resolve().parents[1] / "assets"
ATLAS = "cloaked_operator_shared"
PALETTE = {
    "shell": (52, 47, 55), "dark": (30, 27, 32),
    "edge": (39, 35, 41), "bevel": (68, 60, 65),
    "plate": (61, 55, 64), "slope": (74, 65, 71),
    "cap": (81, 73, 80), "steel": (96, 82, 87),
    "red": (111, 56, 67), "red_deep": (82, 40, 50),
    "red_edge": (93, 47, 56), "red_facet": (124, 63, 73),
    "mute": (90, 54, 62), "matte": (48, 43, 49)
}
SOLE = .000001


def atlas():
    folder = ASSETS / ATLAS
    folder.mkdir(exist_ok=True)
    im = Image.new("RGB", (128, 128), PALETTE["dark"])
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(811)
    for i, (tag, base) in enumerate(PALETTE.items()):
        x0, y0 = i % 4 * 32, i // 4 * 32
        for y in range(0, 32, 4):
            for x in range(0, 32, 4):
                rgb = np.clip(np.array(base)+int(rng.integers(-2, 3)),0,255)
                d.rectangle((x0+x, y0+y, x0+x+3, y0+y+3), fill=tuple(map(int,rgb)))
        if tag not in {"red", "red_deep", "red_facet", "red_edge", "dark", "matte"}:
            # Small baked abrasions are paint, not bevel geometry.
            d.line([(x0+11,y0+25),(x0+14,y0+24),(x0+15,y0+24)],
                   fill=tuple(min(255,c+11) for c in base))
            d.rectangle((x0+21,y0+13,x0+22,y0+14),
                        fill=tuple(min(255,c+9) for c in base))
    im.save(folder/"helmet_atlas.png", optimize=True)


def normalized(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def earclip(poly):
    """Triangulate a planar projection without a fan crossing a concave V."""
    p = np.asarray(poly,dtype=float)
    direction = np.sign(np.dot(p[:,0],np.roll(p[:,1],-1))-np.dot(p[:,1],np.roll(p[:,0],-1)))
    if not direction:
        raise ValueError("Zero area polygon")
    route=list(range(len(p)));out=[]
    def det(a,b):
        return a[0]*b[1]-a[1]*b[0]
    while len(route)>3:
        for j, b in enumerate(route):
            a,c=route[j-1],route[(j+1)%len(route)]
            if direction*det(p[b]-p[a],p[c]-p[b]) < 1e-7:
                continue
            if any(
                min(direction*det(p[v]-p[u],p[q]-p[u]) for u,v in ((a,b),(b,c),(c,a))) > 1e-7
                for q in route if q not in (a,b,c)
            ):
                continue
            out.append((a,b,c));route.pop(j);break
        else:
            raise ValueError("No valid ear")
    return out+[tuple(route)]


class Master:
    def __init__(self):
        self.p=[]; self.uv=[]; self.tri=[]; self.norm=[]; self.hull=[]

    def face(self, coords, ink, outward, *, hull=False):
        p=np.asarray(coords,dtype=float)
        # For a slight non-planar polygon keep each structural row faceted.
        n=np.cross(p[1]-p[0],p[2]-p[0])
        if n @ outward < 0:
            p=p[::-1].copy()
            n=np.cross(p[1]-p[0],p[2]-p[0])
        if np.linalg.norm(n) < 1e-8:
            return
        ax=int(np.argmax(abs(n)))
        q=p[:,[i for i in range(3) if i!=ax]]
        indices=earclip(q) if len(p)>3 else [(0,1,2)]
        i=list(PALETTE).index(ink)
        extent=q.max(0)-q.min(0)
        uv=(q-q.min(0))/np.maximum(extent,1)
        flow=np.array([i%4*32+4,i//4*32+4])+uv*23
        k=len(self.p)
        self.p.extend(p)
        self.uv.extend((flow+0.5)/128)
        self.norm.extend(np.tile(normalized(n[None,:]),(len(p),1)))
        for f in indices:
            a,b,c=(p[j] for j in f)
            if np.linalg.norm(np.cross(b-a,c-a)) < 1.e-9:
                continue
            self.tri.append(tuple(k+j for j in f))
            if hull:
                self.hull.append((a,b,c))

    def front_z(self, xy):
        p=np.asarray(xy)
        t=np.asarray(self.hull)
        a,b,c=t[:,0,:2],t[:,1,:2],t[:,2,:2]
        d=b-a;e=c-a; q=p-a
        den=d[:,0]*e[:,1]-d[:,1]*e[:,0]
        safe=np.where(abs(den)>SOLE,den,1)
        u=(q[:,0]*e[:,1]-q[:,1]*e[:,0])/safe
        v=(d[:,0]*q[:,1]-d[:,1]*q[:,0])/safe
        valid=(abs(den)>SOLE)&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)
        values=t[:,0,2]+(t[:,1,2]-t[:,0,2])*u+(t[:,2,2]-t[:,0,2])*v
        return values[valid].max() if valid.any() else 48.0

    def front_patch(self, poly, ink, gap, thickness=0):
        xy=np.asarray(poly,dtype=float)
        assembly=xy[:,1].max()<=60.01
        def surface(q):
            x,y=q
            if not assembly:
                return self.front_z(q)
            x=abs(x)
            return 137-.43*x-.24*max(0,x-62)-.20*max(0,-55-y)-.21*max(0,y-26)
        z=np.asarray([surface(q)+gap for q in xy])
        # All paint and plate regions use the same piecewise planar face
        # carrier, so crossing XY facets never punch through the visor.
        core=xy.mean(axis=0)
        def half(poly,axis,lim,positive):
            facts=poly[:,axis]-lim
            if not positive: facts=-facts
            out=[]
            for j in range(len(poly)):
                k=(j+1)%len(poly);a,b=facts[j],facts[k]
                if a>=-1e-7:out.append(poly[j])
                if a*b<-1.e-10:
                    out.append(poly[j]+a/(a-b)*(poly[k]-poly[j]))
            return np.array(out)
        data=[xy[list(t)] for t in earclip(xy)]
        if assembly:
            for axis,lim in ((0,-62),(0,0),(0,62),(1,-55),(1,26)):
                result=[]
                for q in data:
                    if min(q[:,axis])<lim-1.e-6 and max(q[:,axis])>lim+1.e-6:
                        result.extend(r for d in (True,False) if len(r:=half(q,axis,lim,d))>=3)
                    else: result.append(q)
                data=result
        for q in data:
            v=np.c_[q,np.asarray([surface(u)+gap for u in q])]
            for j in range(1,len(v)-1):
                self.face([v[0],v[j],v[j+1]],ink,(0,0,1))
        if thickness:
            for i in range(len(xy)):
                j=(i+1)%len(xy)
                a,b=np.c_[xy,z][[i,j]]
                d=np.r_[((a+b)/2)[:2]-core,0]
                self.face([a,b,b-[0,0,thickness],a-[0,0,thickness]],"edge",d)


def shell(m):
    # Axis-aligned master fit in millimeters around y=1550, z=14.
    # Rings use a flattened yaw outline: defined chin, cheek and rear head panel.
    rows=[
        (-137,  8, 62, 77,75,.73),
        (-109,  5, 85,108,99,.73),
        ( -79,  3, 97,119,120,.74),
        ( -32,  2,108,134,128,.76),
        (  10, -1,111,134,125,.77),
        (  49, -1,110,129,127,.76),
        (  84, -2, 96,117,113,.81),
        ( 116, -3, 80, 88, 91,.85),
        ( 146, -8, 51, 58, 64,.91)]
    angles=np.arange(16)*np.pi/8
    si=np.sin(angles);co=np.cos(angles)
    rings=[]
    for y,zc,w,f,b,power in rows:
        x=w*np.sign(si)*np.abs(si)**power
        depth=np.where(co>=0,f,b)*np.sign(co)*np.abs(co)**power
        rings.append(np.c_[x,np.full(16,y),zc+depth])
    shards=["shell","plate","plate","shell","matte","shell","plate","matte"]
    for j in range(len(rings)-1):
        for i in range(16):
            k=(i+1)%16
            v=np.array([rings[j][i],rings[j][k],rings[j+1][k],rings[j+1][i]])
            n=v.mean(axis=0)*[1,0,1]
            ink=shards[(min(i,15-i)+j*2)%len(shards)]
            if j in (0,1): ink="edge" if i%2 else "matte"
            m.face(v[[0,1,2]],ink,n,hull=True)
            m.face(v[[0,2,3]],ink,n,hull=True)
    m.face(rings[-1],"cap",(0,1,0),hull=True)
    m.face(rings[0],"edge",(0,-1,0),hull=True)
    return np.asarray(rings)


def face_plates(m):
    # Matte red V is one region with a darker lower facet and a subdued upper edge.
    # The frown-shaped armor above it cuts precisely into the point of the V.
    border=[(-97,14),(-72,14),(-36,-14),(0,-40),(36,-14),(72,14),(97,14),
            (90,-33),(62,-48),(32,-63),(19,-89),(0,-95),(-19,-89),(-32,-63),(-62,-48),(-90,-33)]
    lens=[(-91,9),(-67,8),(-33,-21),(0,-46),(33,-21),(67,8),(91,9),
          (83,-25),(56,-42),(28,-60),(15,-83),(0,-88),(-15,-83),(-28,-60),(-56,-42),(-83,-25)]
    m.front_patch(border,"dark",12,5)
    m.front_patch(lens,"red",16)
    m.front_patch([(-83,-25),(-56,-42),(-28,-60),(-15,-83),(0,-88),
                   (15,-83),(28,-60),(56,-42),(83,-25),(69,-26),(37,-46),(0,-70),
                   (-37,-46),(-69,-26)],"red_deep",17.6)
    for sign in (-1,1):
        mirror=lambda p:[(sign*x,y) for x,y in p]
        m.front_patch(mirror([(6,-44),(32,-24),(65,4),(88,6),(83,-1),(66,-2),(31,-30),(9,-50)]),"red_facet",18.8)
        m.front_patch(mirror([(32,-61),(52,-48),(76,-35),(90,-23),(95,-40),(80,-65),(63,-80),
                              (39,-98),(23,-95),(25,-77)]),"plate",13,6)
        m.front_patch(mirror([(35,-62),(55,-48),(76,-37),(88,-25),(90,-36),(80,-50),
                              (54,-69),(42,-80)]),"bevel",15.5)
        m.front_patch(mirror([(53,-85),(75,-72),(82,-62),(87,-66),(75,-84),(56,-91)]),"edge",14.8)
        m.front_patch(mirror([(90,-34),(97,-19),(99,-3),(103,-6),(101,-26),(95,-45)]),"matte",14)
    # Downturned faceted brow over the edge of the optics.
    m.front_patch([(-88,31),(-56,53),(-36,60),(36,60),(56,53),(88,31),
                   (66,7),(42,-8),(0,-44),(-42,-8),(-66,7)],
                  "edge",19,9)
    m.front_patch([(-83,31),(-52,49),(-34,56),(34,56),(52,49),(83,31),
                   (62,10),(37,-7),(0,-39),(-37,-7),(-62,10)],"plate",22)
    for sign in (-1,1):
        mirror=lambda p:[(sign*x,y) for x,y in p]
        m.front_patch(mirror([(0,40),(35,55),(58,46),(80,32),(61,13),(34,19),(0,20)]),"bevel",24)
        m.front_patch(mirror([(0,17),(32,19),(60,11),(37,-8),(0,-39)]),"plate",25)
        m.front_patch(mirror([(55,33),(61,36),(64,30),(58,27)]),"mute",25)
    # Compact wedge with a squared-off graphite leading edge.
    m.front_patch([(-26,-83),(-15,-79),(15,-79),(26,-83),(26,-109),
                   (15,-118),(-15,-118),(-26,-109)],"edge",17,5)
    m.front_patch([(-19,-91),(-10,-87),(10,-87),(19,-91),(16,-107),
                   (9,-111),(-9,-111),(-16,-107)],"bevel",20)


def ears(m):
    # Recessed rotary ear caps. They don't read as add-on headphones.
    theta=np.arange(10)*2*np.pi/10+np.pi/10
    for sign in (-1,1):
        def oval(x,ry,rz):
            return np.c_[np.full(len(theta),sign*x),-14+ry*np.sin(theta),-24+rz*np.cos(theta)]
        a=oval(96,45,48); b=oval(112,39,42); c=oval(118,32,35); d=oval(119.5,26,29)
        for i in range(len(theta)):
            j=(i+1)%len(theta)
            for row1,row2,ink in [(a,b,"edge"),(b,c,"bevel"),(c,d,"plate")]:
                q=np.asarray([row1[i],row1[j],row2[j],row2[i]])
                m.face(q,ink,np.r_[sign,(q[:,1].mean()+14)*.018,(q[:,2].mean()+24)*.018])
        m.face(d,"matte",(sign,0,0))
        q=np.array([[sign*120.,3,-47],[sign*120.,10,-34],[sign*120.,9,-8],
                    [sign*120.,2,3],[sign*120.,-3,-10],[sign*120.,-4,-38]])
        m.face(q,"red_edge",(sign,0,0))
        for dz in (-14,12):
            q=np.array([[sign*120.,-17,-25+dz],[sign*120.,-14,-19+dz],
                        [sign*120.,-20,-14+dz],[sign*120.,-27,-16+dz],[sign*120.,-29,-21+dz]])
            m.face(q,"edge",(sign,0,0))


def crown(m,rings):
    # Three slab segments per raised brow/crown rail, separated by painted seams.
    # Each segment rides the same faceted hull and links around the rear temple.
    for sign in (-1,1):
        for j,j2 in ((4,5),(5,6),(6,7),(7,8)):
            for lo,hi in ((1,3),):
                idx=[lo,hi,hi,lo] if sign>0 else [(-lo)%16,(-hi)%16,(-hi)%16,(-lo)%16]
                base=np.array([rings[j,idx[0]],rings[j,idx[1]],rings[j2,idx[2]],rings[j2,idx[3]]])
                ctr=base.mean(axis=0)
                rim=ctr+(base-ctr)*.84
                n=normalized(np.array([[ctr[0],max(0,ctr[1]-39)*.7,ctr[2]]]))[0]
                high=rim+6.5*n
                inside=high.mean(axis=0)+(high-high.mean(axis=0))*.81+2.5*n
                m.face(inside,"cap" if (j+lo)%2 else "slope",n)
                for i in range(4):
                    k=(i+1)%4
                    m.face([high[i],high[k],inside[k],inside[i]],"bevel",n)
                    reach=(rim[i]+rim[k])/2-ctr+n*4
                    m.face([rim[i],rim[k],high[k],high[i]],"edge",reach)
    m.front_patch([(-33,121),(-26,132),(26,132),(33,121),(27,101),(-27,101)],"cap",6,3)
    m.front_patch([(-21,107),(21,107),(25,99),(22,88),(-22,88),(-25,99)],"edge",8,3)
    m.front_patch([(-17,102),(17,102),(19,97),(15,94),(-15,94),(-19,97)],"matte",10)
    # Small stern center plates in the back, above the cowl.
    for yy,w,z,ink in [(-55,51,-122,"shell"),(-30,65,-131,"plate"),(-2,66,-134,"bevel"),(26,63,-133,"shell")]:
        m.face([(-w,yy+12,z+7),(-w+12,yy+18,z),(w-12,yy+18,z),(w,yy+12,z+7),
                (w-5,yy-10,z+5),(-w+5,yy-10,z+5)],ink,(0,0,-1))


MASTER_FIT={
    # Shared dimensions of the CharStudio heads are similar. The male crown is
    # 15 mm taller with a slightly deeper brow, but the x silhouette is unscaled.
    "female": (np.array([1.,1.,1.]), np.array([0.,1.550,.014])),
    "male": (np.array([1.,1.035,1.023]), np.array([0.,1.561,.016]))
}


def build():
    atlas()
    m=Master()
    rings=shell(m); face_plates(m); ears(m); crown(m,rings)
    position=np.asarray(m.p)*.001
    normal=np.asarray(m.norm)
    topology=np.asarray(m.tri)
    uv=np.asarray(m.uv,dtype=np.float32)
    for sex,(scale,origin) in MASTER_FIT.items():
        out=ASSETS/("cloaked_operator_"+sex)
        heads=mesh(read(ASSETS,sex+"_body"))
        headmask=heads[1]["POSITION"][:,1]>1.516
        targets={}
        for k in ("HeightPlus","HeightMinus"):
            motion=np.median(heads[3][k]["POSITION"][headmask],axis=0)
            targets[k]={"POSITION":np.tile(motion,(len(position),1))}
        attrs={"POSITION":position*scale+origin,
               "NORMAL":normalized(normal/scale),"TEXCOORD_0":uv}
        emit(out,"helmet",[("CloakedOperatorHelmet",attrs,topology,targets)],True)
        path=out/"helmet.gltf"
        data=json.loads(path.read_text())
        data["asset"]["generator"]="CharStudio Cloaked Operator shared helmet master"
        data["images"][0]["uri"]="../"+ATLAS+"/helmet_atlas.png"
        data["materials"][0]["name"]="Cloaked Operator helmet: graphite and oxblood"
        data["materials"][0]["pbrMetallicRoughness"].update(roughnessFactor=.96,metallicFactor=0)
        data["textures"][0]["sampler"]=0
        data["samplers"]=[{"magFilter":9728,"minFilter":9728,"wrapS":33071,"wrapT":33071}]
        path.write_text(json.dumps(data,separators=(",",":"))+"\n")
    print(f"Shared helmet: {len(position)} vertices and {len(topology)} triangles, identical topology and UVs.")


if __name__=="__main__":
    build()
