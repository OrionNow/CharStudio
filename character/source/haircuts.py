"""Short layered field cut and a straight-fringe bob in body reference space."""
import math
from model import Mesh

def haircut(bob):
    mesh=Mesh("Blunt bob" if bob else "Layered sweep")
    rings=[]
    for level in range(6):
        ring=[]
        for i in range(32):
            t=math.tau*i/32
            front=math.cos(t)
            side=math.sin(t)
            fringe=max(0,min(1,(front-.56)/.19))
            if bob:
                hem=(142-6*abs(side))*(1-fringe)+(101+1.3*(i%3))*fringe
            else:
                hem=(140-11*abs(side))*(1-fringe)+(98-13*side+3*math.sin(4*t))*fringe
                hem+=3 if i%2==0 else -4
            row=[55,62,79,97,hem,hem-3][level]
            w=[10,29,38,41,40,35][level]
            d=[12,33,42,43,42,37][level]
            angle=t if bob else t+[.4,.39,.30,.16,0,0][level]
            flare=1 if bob or level!=4 else (1.13 if i%3==0 else 1)
            ring.append(mesh.vertex(w*flare*math.sin(angle),row,d*math.cos(angle)-3))
        rings.append(ring)
    mesh.face(*rings[0])
    for a,b in zip(rings,rings[1:]):mesh.strip(a,b,True)
    # Recess the interior so the underside never crosses the face.
    inner=[mesh.vertex(29*math.sin(math.tau*i/32),80,31*math.cos(math.tau*i/32)-3) for i in range(32)]
    mesh.strip(rings[-1],inner,True)
    mesh.face(*reversed(inner))
    mesh.orient()
    if not bob:
        # Layer a long diagonal forelock and outward-pointing temple locks
        # over the underlying cap so the cut reads in profile as well.
        locks=[((13,65,33),(24,81,38),(-6,83,42),(-24,107,36)),
               ((3,68,36),(8,82,43),(-18,88,40),(-36,115,26))]
        for sign in (-1,1):
            locks.extend([((sign*31,77,21),(sign*41,96,19),(sign*37,104,33),(sign*49,120,12)),
                          ((sign*38,89,6),(sign*43,107,-5),(sign*38,112,23),(sign*46,132,8))])
        for root,left,right,tip in locks:
            lock=Mesh("Layer")
            crown,edge,fringe,point=[lock.vertex(*p) for p in (root,left,right,tip)]
            for face in [(crown,edge,fringe),(edge,point,fringe),(crown,point,edge),(crown,fringe,point)]:
                lock.face(*face)
            lock.orient()
            ids=[mesh.vertex(x,648-h,z) for x,h,z in lock.vertices]
            for face in lock.faces: mesh.face(*(ids[i] for i in face))
    return mesh
