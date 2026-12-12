"""Editable polygon panels traced in the front reference's coordinate system."""
from collections import defaultdict
from math import sqrt

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def cross(a,b):
    return a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]

def unit(v):
    length = sqrt(dot(v,v))
    if length < 1e-10:
        raise ValueError('Zero-length normal')
    return tuple(c/length for c in v)

def reverse(face):
    return [face[0],*reversed(face[1:])]

def edges(face):
    return zip(face,face[1:]+face[:1])

class Mesh:
    def __init__(self,name):
        self.name=name
        self.vertices=[]
        self.faces=[]
        self.materials=[]
        self.surface=[]
        self._ids={}
        self.material='Body'
        self.region=''

    def vertex(self,x,row,depth):
        point=(float(x),round(648-row,5),float(depth))
        if point not in self._ids:
            self._ids[point]=len(self.vertices)
            self.vertices.append(point)
        return self._ids[point]

    def points(self,rows):
        return [self.vertex(*p) for p in rows]

    def face(self,*indices):
        assert len(set(indices))==len(indices) and len(indices)>=3,(self.name,indices)
        self.faces.append(list(indices))
        self.materials.append(self.material)
        self.surface.append(self.region)

    def strip(self,a,b,closed=False,skip=(),split=()):
        assert len(a)==len(b)
        for i in range(len(a) if closed else len(a)-1):
            if i in skip:
                continue
            j=(i+1)%len(a)
            if i in split:
                self.face(a[i],a[j],b[i])
                self.face(a[j],b[j],b[i])
            else:
                self.face(a[i],a[j],b[j],b[i])

    def mirror(self):
        old_count=len(self.faces)
        mirrored=[self.vertex(-x,648-y,z) for x,y,z in list(self.vertices)]
        for i in range(old_count):
            self.material=self.materials[i]
            self.region=self.surface[i]
            self.face(*reverse([mirrored[k] for k in self.faces[i]]))

    def orient(self):
        shared=defaultdict(list)
        for i,f in enumerate(self.faces):
            for a,b in edges(f):
                shared[min(a,b),max(a,b)].append((i,a<b))
        open_edges=[(self.vertices[a],self.vertices[b],len(v)) for (a,b),v in shared.items() if len(v)!=2]
        if open_edges:
            raise ValueError((self.name,'nonmanifold edges',open_edges[:8]))
        adj=defaultdict(list)
        for (i,p),(j,q) in shared.values():
            adj[i].append((j,p==q))
            adj[j].append((i,p==q))
        stack=[0]
        flips={0:False}
        while stack:
            i=stack.pop()
            for j,opposite in adj[i]:
                value=flips[i]^opposite
                if j not in flips:
                    flips[j]=value
                    stack.append(j)
                else:
                    assert flips[j]==value
        assert len(flips)==len(self.faces)
        for i,v in flips.items():
            if v: self.faces[i]=reverse(self.faces[i])
        volume=sum(dot(self.vertices[f[0]],cross(self.vertices[f[j]],self.vertices[f[j+1]]))
                   for f in self.faces for j in range(1,len(f)-1))
        if volume<0:
            self.faces=[reverse(f) for f in self.faces]
        assert len(self.vertices)-len(shared)+len(self.faces)==2

    def tris(self,f):
        if len(f)==3:
            return [tuple(f)]
        if len(f)==4:
            # Pick the more nearly coplanar split; preserve the anchor on ties.
            options=[[(0,1,2),(0,2,3)],[(0,1,3),(1,2,3)]]
            scores=[]
            for split in options:
                ns=[]
                for tri in split:
                    a,b,c=[self.vertices[f[k]] for k in tri]
                    n=cross(sub(b,a),sub(c,a))
                    ns.append(unit(n) if dot(n,n)>1e-12 else (0,0,0))
                scores.append(dot(*ns) if all(any(n) for n in ns) else -3)
            choice=options[int(scores[1]>scores[0]+1e-8)]
            return [tuple(f[k] for k in t) for t in choice]
        # All larger source panels are convex planar shoe soles.
        return [(f[0],f[i],f[i+1]) for i in range(1,len(f)-1)]


def build_body():
    m=Mesh('Body')
    p=m.points
    f=m.face
    m.material='Face and arms'
    crown=p([(0,67,15),(21.5,68,12),(22.5,68.5,-14),(0,67,-20)])
    brow=p([(0,91,33.1),(26.6,92,31.35),(32.0,98,4.5),(26.5,94,-23.5),(0,93,-29)])
    cheek=p([(0,120,33.54),(27.3,120.5,31.79),(32.6,117,5.0)])
    jaw=p([(0,149.1,28),(20.8,135.3,30.6),(19.7,139.2,3.6),(17,134,-16.8),(0,133,-20)])
    f(*crown)
    f(crown[0],crown[1],brow[1],brow[0])
    f(crown[1],brow[2],brow[1])
    f(crown[1],crown[2],brow[3],brow[2])
    f(crown[2],crown[3],brow[4],brow[3])
    m.strip(brow[:3],cheek)
    # Single low-relief ear plane on the side of the head.
    ear=m.vertex(34.4,118.8,-4.5)
    f(brow[2],brow[3],ear,cheek[2])
    f(brow[3],jaw[3],ear)
    f(ear,jaw[3],jaw[2],cheek[2])
    f(brow[3],brow[4],jaw[4],jaw[3])
    f(cheek[1],cheek[2],jaw[2],jaw[1])
    tip,wing,base=p([(0,128.5,40.4),(4.95,130.9,33.1),(0,132.0,33.35)])
    f(cheek[0],cheek[1],wing)
    f(cheek[0],wing,tip)
    f(tip,wing,base)
    f(cheek[1],jaw[1],wing)
    f(wing,jaw[1],jaw[0],base)
    throat=p([(0,146.7,18.5),(12.5,145,16.5),(16.6,141,2),(13.1,138,-10),(0,137.8,-13.2)])
    m.strip(jaw,throat)
    m.material='Body'
    collar=p([(0,164.5,21.5),(14.7,162.1,17.3),(19.1,159.8,2.6),(14.7,159.7,-11.5),(0,159.4,-15.8)])
    m.strip(throat,collar)
    shoulder=p([(0,174.3,24),(18.3,171,20.5),(32.4,179.6,19),(43,166.1,6.3),
                (39.8,166.4,-11),(0,170,-20.5)])
    f(collar[0],collar[1],shoulder[1],shoulder[0])
    f(collar[1],collar[2],shoulder[2],shoulder[1])
    f(collar[2],shoulder[3],shoulder[2])
    f(collar[2],collar[3],shoulder[4],shoulder[3])
    f(collar[3],collar[4],shoulder[5],shoulder[4])
    pit=p([(0,188.8,30.5),(17.8,190,32),(32.3,198.4,21.8),(35.5,203.5,-1),
           (33.4,185,-18.8),(0,189,-22.5)])
    m.strip(shoulder,pit,skip=(2,3))
    # The extra points on the front end at the side of the bust.
    # The rear ribcage retains its own narrow edges under the arm.
    upper=p([(0,205.4,39.8),(18.3,205.5,48.5),(33.7,205.7,36.7),(37.5,207.5,21.0)])
    bust=p([(0,224.4,47.3),(18.6,224.4,57.5),(35.5,224.5,45.7),(42.4,225.8,22.5),
            (31.2,225.6,2.0),(23.6,224.2,-15.3),(0,225,-20.3)])
    fold=p([(0,240.2,37.8),(16.2,241.4,45),(32.1,240.4,36.9),(39.1,236,20.8)])
    lower=p([(0,246.2,33.8),(21.1,246.3,30.4),(30,243.6,4),(22.7,244,-13),(0,244,-17.5)])
    m.strip(pit[:3],upper[:3])
    f(pit[2],upper[3],upper[2])
    f(pit[2],pit[3],upper[3])
    m.strip(upper,bust[:4])
    m.region='bust return'
    f(upper[3],pit[3],bust[4],bust[3])
    m.region=''
    m.strip(pit[3:],bust[4:])
    m.strip(bust[:4],fold)
    m.region='bust return'
    f(bust[3],bust[4],lower[2],fold[3])
    m.region=''
    m.strip(bust[4:],lower[2:])
    f(fold[0],fold[1],lower[1],lower[0])
    f(fold[1],fold[2],lower[1])
    f(fold[2],fold[3],lower[2],lower[1])
    waist=p([(0,263.7,33),(19.6,263.8,29.5),(27.6,263.8,10.5),(20.2,264.1,-7.5),(0,263.8,-11)])
    highhip=p([(0,288.7,36),(26,290,31.8),(40.2,288.8,8.7),(29.5,289,-13.9),(0,287.2,-18)])
    hip=p([(0,326.4,39),(39.9,325,34.8),(56.6,326,9.6),(43.1,324.8,-18.8),(0,322.7,-27.3)])
    pelvis=p([(0,353.8,36.1),(48.0,345.1,34.9),(63.4,351.2,9),(47.5,345.5,-28.2),(0,352,-22)])
    m.strip(lower,waist)
    m.strip(waist,highhip)
    m.strip(highhip,hip)
    m.strip(hip,pelvis,split=(0,))
    perineum=m.vertex(0,361,5.8)
    build_leg(m,pelvis+[perineum])
    build_arm(m,[shoulder[2],shoulder[3],shoulder[4],pit[4],pit[3],pit[2]])
    m.mirror()
    m.orient()
    return m

def build_arm(m,root):
    # Six long facets around the arm; the front ridge is level in the T-pose.
    section=[(0,1),(-1,.32),(-.86,-.63),(.04,-1),(.89,-.56),(1,.36)]
    m.material='Face and arms'
    for x,row,h,depth,shift,slant in [(75,183.5,16.5,17.0,1.1,0),
              (114.2,184,13.3,13.7,-.4,3.2),(152,183.7,14.4,15.7,1.2,0),
              (204.5,185.4,8.25,9.2,2.0,0)]:
        ring=m.points([(x+slant*v,row+h*v,shift+depth*d) for v,d in section])
        m.strip(root,ring,True,split=(0,4) if x==75 else ())
        root=ring
    palm=m.points([(234,184.8,16.4),(235.4,174.0,6.7),(233.8,174.7,-5.7),
                   (232,182,-11.8),(231.4,190.4,-5.8),(232.5,191.2,9.8)])
    m.material='Gloves and ties'
    m.strip(root,palm,True,skip=(5,))
    # A single finger wedge and one distinct thumb read clearly at game scale.
    tip=m.points([(249.0,184.0,12.6),(249.7,174.6,1.9),(248.1,178.6,-6.4)])
    m.face(palm[0],palm[1],tip[1],tip[0])
    m.face(palm[1],palm[2],tip[1])
    m.face(palm[2],palm[3],tip[2],tip[1])
    m.face(palm[3],palm[4],tip[2])
    m.face(palm[4],palm[5],tip[0],tip[2])
    m.face(palm[5],palm[0],tip[0])
    m.material='Face and arms'
    finger=m.vertex(264.7,183.0,6.7)
    for a,b in edges(tip):
        m.face(a,b,finger)
    thumbbase=[root[5],root[0],palm[0],palm[5]]
    knuckle=m.points([(235.8,196.3,17.7),(237.7,190.5,20.4),(241.3,189.4,17.1)])
    m.material='Gloves and ties'
    m.face(thumbbase[0],thumbbase[1],knuckle[1],knuckle[0])
    m.face(thumbbase[1],thumbbase[2],knuckle[2],knuckle[1])
    m.face(thumbbase[2],thumbbase[3],knuckle[2])
    m.face(thumbbase[3],thumbbase[0],knuckle[0],knuckle[2])
    thumb=m.vertex(254.2,193.8,22)
    m.material='Face and arms'
    for a,b in edges(knuckle):
        m.face(a,b,thumb)

def build_leg(m,root):
    # Flat front shin and thigh panels bounded by a bevel on each side.
    m.material='Body'
    section=[(-.68,.91),(.64,.91),(1,-.02),(.61,-.90),(-.59,-.94),(-1,.02)]
    levels=[
        (35.1,30.1,9.4,32,35,[359,358,361,359.2,360.3,365]),
        (34.5,28.0,11.0,32,30,[401.5,401.8,398.8,401.7,402.3,405.5]),
        (32.2,17.6,14.1,21,19,[462,462,461,465.3,465.4,462]),
        (31.0,23.0,-2,22,27.8,[528.7,528,509.4,513.5,514.4,521.6]),
        (28.1,12.8,-10,13.8,15,[605,605,608.7,607,607,608.2]),
        (28.0,13.3,-10,21.8,16.4,[627.3,627.3,628.0,625.5,625.5,628.0])]
    for i,(center,w,d,front,back,ys) in enumerate(levels):
        ring=m.points([(center+w*s,ys[j],d+q*(front if q>=0 else back)) for j,(s,q) in enumerate(section)])
        if i>=4: m.material='Boots'
        if i==3:
            # Two points give the knee its short front plane without a full loop.
            knee=m.points([(19.8,474.0,29.2),(43.8,474.0,29.2)])
            m.strip(root,ring,True,skip=(0,1,5))
            m.strip(root[:2],knee)
            m.strip(knee,ring[:2])
            m.face(root[1],root[2],knee[1])
            m.face(knee[1],root[2],ring[2],ring[1])
            m.face(root[5],root[0],knee[0])
            m.face(root[5],knee[0],ring[0],ring[5])
        else:
            m.strip(root,ring,True)
        root=ring
    upper=m.points([(15.6,638.9,41.0),(40.1,638.9,41.0)])
    sole=m.points([(14.5,648,46),(41.1,648,46),(44.6,648,21),(41.8,648,-25.8),
                   (14.4,648,-25.8),(11.3,648,21)])
    m.face(root[0],root[1],upper[1],upper[0])
    m.face(upper[0],upper[1],sole[1],sole[0])
    m.face(root[1],root[2],sole[2],upper[1])
    m.face(upper[1],sole[2],sole[1])
    m.strip(root[2:6],sole[2:6])
    m.face(root[5],root[0],upper[0],sole[5])
    m.face(upper[0],sole[0],sole[5])
    m.face(*sole)

def build_bob():
    m=Mesh('Hair - bob')
    m.material='Hair'
    c=m.points([(0,60.2,17.5),(24,63.6,16),(25.4,65,-11),(20.5,63.8,-19.5),(0,60.8,-20.8)])
    h=m.points([(0,92,42.1),(26.2,92.2,38.6),(35.4,91.4,11.0),(32.2,90.1,-25.9),(0,89,-36.7)])
    m.face(c[0],c[1],c[2])
    m.face(c[0],c[2],c[4])
    m.face(c[2],c[3],c[4])
    m.strip(c,h,split=(0,1))
    side,notch,hem,corner,back=m.points([(30.5,140.1,23.5),(35.0,111.7,7.0),(36.8,144.4,-12.6),
                                          (34.7,144.2,-27.9),(0,143.8,-43.3)])
    rear=m.vertex(0,116.4,-41.0)
    rim_mid=m.vertex(36.7,116.5,-28.8)
    m.face(h[1],h[2],notch,side)
    m.face(h[2],h[3],rim_mid,notch)
    m.face(notch,rim_mid,corner)
    m.face(notch,corner,hem)
    m.face(h[3],h[4],rear)
    m.face(h[3],rear,rim_mid)
    m.face(rim_mid,rear,corner)
    m.face(corner,rear,back)
    # The inside of the removable cap needs only a few hidden planes.
    inside=m.vertex(0,89,-1)
    rim=[h[0],h[1],side,notch,hem,corner,back]
    for a,b in zip(rim,rim[1:]):
        m.face(a,b,inside)
    m.mirror()
    m.orient()
    return m

def build_fringe():
    m=Mesh('Hair - swept fringe')
    m.material='Hair'
    part,temple,edge,tip=m.points([(0,92,42.1),(-26.2,92.2,38.6),(-25.5,118.2,35.0),
                                  (-29.58,129.85,26.73)])
    m.face(part,temple,edge)
    m.face(temple,tip,edge)
    inner=m.vertex(-19,95.5,31.0)
    for a,b in edges([part,temple,tip,edge]):
        m.face(a,b,inner)
    m.orient()
    return m

def build_tail(side):
    m=Mesh('Hair - tail '+('L' if side>0 else 'R'))
    def ring(x,row,z,w,d):
        return m.points([(side*(x+sx*w),row+dy,z+sz*d) for sx,sz,dy in
                         [(-.88,.83,-.7),(.83,1,.6),(1,-.75,.7),(-.70,-1,-.5)]])
    root=ring(21.7,142.6,-27.1,6.6,6.0)
    tie=ring(23.1,157.2,-30.2,7.4,7.5)
    tail=ring(25.1,164.1,-32.1,10.0,9.1)
    m.material='Gloves and ties'
    m.face(*root)
    m.strip(root,tie,True)
    m.material='Hair'
    m.strip(tie,tail,True)
    tip=m.vertex(side*31.3,208.6,-39.7)
    for a,b in edges(tail):
        m.face(a,b,tip)
    m.orient()
    return m

meshes=[build_body(),build_bob(),build_fringe(),build_tail(1),build_tail(-1)]
SCALE=1.68/(648-60.2)

# Make the sharper diagonal folds editable edges. Gently warped quads keep
# their original panel boundaries. This operation adds no triangles at export.
for mesh in meshes:
    polygons,materials,regions=[],[],[]
    for face,mat,region in zip(mesh.faces,mesh.materials,mesh.surface):
        pieces=[face]
        if len(face)==4:
            pair=mesh.tris(face)
            normals=[]
            for tri in pair:
                a,b,c=[mesh.vertices[k] for k in tri]
                normals.append(unit(cross(sub(b,a),sub(c,a))))
            if dot(*normals)<.89:
                pieces=[list(tri) for tri in pair]
        polygons.extend(pieces)
        materials.extend([mat]*len(pieces))
        regions.extend([region]*len(pieces))
    mesh.faces,mesh.materials,mesh.surface=polygons,materials,regions
