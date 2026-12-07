"""Rose Mint rebuild in orthographic reference pixels. Y-up export uses the front sole as origin."""
from math import sin,cos,pi,exp,atan2
from model import Mesh,edges,unit,cross,sub,dot
FLOOR=794.0
SCALE=(610*1.68/587.8)/(FLOOR-132.0)

def join(m,a,b):
    """Join two open ordered boundaries, preserving both endpoints."""
    na,nb=len(a)-1,len(b)-1
    i=j=0
    while i<na or j<nb:
        u,v=(i+1)*nb,(j+1)*na
        if u==v:
            m.face(a[i],a[i+1],b[j+1],b[j]);i+=1;j+=1
        elif u<v:
            m.face(a[i],a[i+1],b[j]);i+=1
        else:
            m.face(a[i],b[j+1],b[j]);j+=1

def body_mesh():
    m=Mesh('Rose - body and costume')
    p=m.points
    f=m.face
    m.material='Skin'
    crown=p([(0,160,20),(20,162,17),(23,164,-17),(0,161,-25)])
    brow=p([(0,200.8,42),(26.3,202.2,40.3),(34,206,9),(29,203,-26),(0,200,-33)])
    cheek=p([(0,229.7,42.6),(28,229.6,40.8),(34.4,225.5,9)])
    jaw=p([(0,255.3,35),(21,245,38.1),(22.4,246.2,7),(18.6,242,-17),(0,241,-23)])
    f(*crown);join(m,crown,brow);m.strip(brow[:3],cheek)
    ear=m.vertex(36.1,227.8,-1)
    f(brow[2],brow[3],ear,cheek[2]);f(brow[3],jaw[3],ear)
    f(ear,jaw[3],jaw[2],cheek[2]);f(brow[3],brow[4],jaw[4],jaw[3])
    f(cheek[1],cheek[2],jaw[2],jaw[1])
    tip,wing,base=p([(0,233.2,49),(4.7,236.8,42.3),(0,238,42)])
    f(cheek[0],cheek[1],wing);f(cheek[0],wing,tip);f(tip,wing,base)
    f(cheek[1],jaw[1],wing);f(wing,jaw[1],jaw[0],base)
    neck=p([(0,254,25.5),(12.6,252.2,20.2),(16.3,247.8,5),(13,245,-10),(0,245,-14)])
    m.strip(jaw,neck)
    collar=p([(0,282.5,27),(14.8,275.4,22),(19.1,266.5,4),(15,266.5,-11.8),(0,269.5,-17.0)])
    m.material='Torso';m.strip(neck,collar)
    sh=p([(0,289,33),(22,281.8,24),(47.2,291.1,21),(51.4,273,6),(51.2,273,-9),
          (30.3,268.2,-21),(0,278.8,-25)])
    join(m,collar[:3],sh[:4]);join(m,collar[2:],sh[3:])
    ar=p([(0,298.8,39.5),(20,290.5,36.5),(44.4,300.1,22.1),(49,308.2,-1.6),
          (49.6,292,-20),(28.8,286,-27.8),(0,288,-29.3)])
    m.strip(sh,ar,skip=(2,3))
    build_arm(m,[sh[2],sh[3],sh[4],ar[4],ar[3],ar[2]])
    m.material='Torso'
    # Each station specifies the visible front width and the side-view anterior,
    # posterior and sternum positions independently. The breast returns to a
    # narrower posterior ribcage at the last two lateral facets.
    stations=[
      (304.5,50.2,71.6,-30.0,46.6,42.1,24),
      (310.7,54.6,76.7,-27.6,46.8,45.2,23),
      (318.5,57.4,82.5,-24.4,46.7,49.2,24),
      (325.8,58.2,85.4,-21.7,46.6,52.7,25),
      (332.5,58.1,87.0,-18.7,46.2,52.0,26.5),
      (341.5,56.7,85.1,-16.0,45.0,49.8,28.2),
      (349.5,51.1,80.0,-13.5,42.4,48.0,30.4),
      (355.8,44.0,71.9,-11.3,38.0,46.5,31.8),
      (360.8,35.9,65.2,-10.2,32.9,45.0,32.8),
      (363.0,31.8,61.7,-9.8,30.9,44.1,29.0)]
    rows=[]
    for j,(y,w,front,back,rib,med,lat) in enumerate(stations):
        # Keep the central fastening higher than the lower edge of each cup.
        end=max(0,(y-341)/22)
        root_y=y-5.8*end
        pts=[(0,root_y,med),(.13*w,y-3.8*end,med+.42*(front-med)),
          (.34*w,y-1.1*end,front-.126*(front-med)),(.60*w,y,front),
          (.82*w,y-.55,front-.135*(front-lat)),(.955*w,y-.2,front-.49*(front-lat)),
          (w,y,lat),(rib,max(y,310.2),4.6),(rib*.72,max(y,305.4),back+4.8),(0,y,back)]
        r=p(pts)
        if rows:
            m.strip(rows[-1][:2],r[:2])
            m.strip(rows[-1][6:8],r[6:8])
            if j in (1,9):m.strip(rows[-1][1:7],r[1:7])
        else:
            join(m,ar[:2],r[:3]);join(m,ar[1:3],r[2:6]);join(m,ar[2:4],r[5:8])
            join(m,ar[3:],r[7:])
        rows.append(r)
    # The anterior topology radiates out from each cup. Keep contour vertices
    # at the side and bridge longer spans on the comparatively straight back.
    add_cup(m,rows)
    for ja,jb in ((0,2),(2,5),(5,7),(7,9)):
        a,b=rows[ja],rows[jb]
        join(m,[r[7] for r in rows[ja:jb+1]],[a[8],b[8]])
        m.face(a[8],b[8],b[9],a[9])
    def trunk(y,w,front,back,cleft=0):
        z=(front+back)*.5
        return p([(0,y,front),(.66*w,y,front-3.3),(w,y,z+.23*(front-z)),
          (.97*w,y,z-.36*(z-back)),(.74*w,y,back+3),(.41*w,y,back),(0,y,back+cleft)])
    waist=trunk(366.1,28.55,40.5,-7.6)
    join(m,rows[-1][:8],waist[:3]);join(m,rows[-1][7:],waist[2:])
    prev=waist
    for data in [(377.6,28.6,40.8,-7.6,0),(393.4,35.7,44.8,-12.5,.8),
        (405.5,43.6,43.0,-18,2.5),(422.5,55.2,41.6,-32.5,5.4),
        (437.8,62.4,39.0,-43.5,6.4),(450.5,67.9,42.4,-47.8,8.3)]:
        r=trunk(*data);m.strip(prev,r);prev=r
    pelvic=p([(0,476.5,34.0),(49.2,465.4,44.8),(72.4,468.3,12.2),
              (72.5,469,-15.8),(54.3,470,-43.5),(27,469,-45.0),(0,480,-29.5)])
    m.strip(prev,pelvic,split=(0,4))
    saddle=m.vertex(0,481.5,3.8)
    build_leg(m,pelvic+[saddle])
    active=sorted({k for face in m.faces for k in face})
    remap={k:i for i,k in enumerate(active)}
    m.vertices=[m.vertices[i] for i in active]
    m._ids={v:i for i,v in enumerate(m.vertices)}
    m.faces=[[remap[k] for k in face] for face in m.faces]
    m.mirror();m.orient()
    return m

def add_cup(m,rows):
    segments=[rows[1][1:4],rows[1][3:7],[r[6] for r in rows[1:5]],
              [r[6] for r in rows[4:9]],rows[8][6:2:-1],rows[8][3:0:-1],
              [r[1] for r in rows[8:3:-1]],[r[1] for r in rows[4:0:-1]]]
    def point(row,col):
        i,j=int(row),int(col);fy,fx=row-i,col-j
        pts=[m.vertices[rows[l][k]] for l,k in ((i,j),(i,j+1),(i+1,j),(i+1,j+1))]
        weights=[(1-fy)*(1-fx),(1-fy)*fx,fy*(1-fx),fy*fx]
        x,h,z=(sum(w*p[d] for w,p in zip(weights,pts)) for d in range(3))
        return m.vertex(x,648-h,z)
    ring=[point(r,c) for r,c in ((2.05,2.0),(2,3),(2.15,4.47),(4.04,5.22),
                                  (6.35,4.75),(6,3),(6.18,2.06),(4.02,1.55))]
    apex=m.vertex(39.5,325.8,85.4)
    high=rows[4][3]
    for i,outer in enumerate(segments):
        a,b=ring[i],ring[(i+1)%8]
        join(m,outer,[a,b])
        if i==4:
            m.face(apex,a,high);m.face(high,a,b)
        elif i==5:
            m.face(apex,high,b);m.face(high,a,b)
        else:m.face(apex,a,b)

def build_arm(m,root):
    p=m.points
    # The diamond-section mouths seen end-on in the side reference.
    upper=p([(82.2,291.5,20.3),(82,271.8,5.8),(82,272,-10.2),
             (82,291.6,-19.8),(82,307.7,-7),(82,308.1,6.1)])
    m.material='Sleeve';m.strip(root,upper,True)
    # Raised upper shoulder facets are skin. Their curved lower border is
    # carried by the sleeve UVs, so there is no second arm cutting the cloth.
    last=upper
    for r in [
        [(124,292,15.5),(122.8,276.4,3.1),(124,274.9,-5),
         (126,290,-16.4),(124.8,304.1,-4.8),(124.7,304.9,5.3)],
        [(162.5,292,24.1),(162.4,263.4,.8),(163.5,266,-6),
         (162.4,287.2,-24.2),(162.4,312.4,-6.1),(162.5,315.4,1.5)]]:
        n=p(r);m.strip(last,n,True,split=(0,4) if last is upper else ());last=n
    rim=p([(244,292.1,40.1),(240,249.8,.2),(240.7,282.5,-40.1),(241.2,325.9,-.6)])
    # Collapse the upper and lower bevels to the four sharp cuff corners.
    m.face(last[0],last[1],rim[1],rim[0]);m.face(last[1],last[2],rim[1])
    m.face(last[2],last[3],rim[2],rim[1]);m.face(last[3],last[4],rim[3],rim[2])
    m.face(last[4],last[5],rim[3]);m.face(last[5],last[0],rim[0],rim[3])
    inner=p([(242,292.2,37.8),(238.8,252.4,.3),(239.3,282.8,-37.6),(239.9,323.3,-.6)])
    m.strip(rim,inner,True);m.material='Cuff inside'
    hidden=p([(229,291.5,21),(229,273.5,1),(229,286,-22),(229,306,0)])
    m.strip(inner,hidden,True)
    wrist=p([(241.6,290.7,9.6),(241.4,281.1,1.4),(241.6,287.4,-8.8),(241.7,299.4,-.4)])
    m.strip(hidden,wrist,True)
    m.material='Hand'
    palm=p([(255.2,291.7,19.6),(256.4,278.5,2.5),(254.9,283,-16.3),(254,296.4,-2.6)])
    m.strip(wrist,palm,True,skip=(3,))
    knuckle=p([(273,291.0,17.4),(274,279.6,1),(273.8,283.3,-14.3),(271.3,291.6,-3.8)])
    m.strip(palm,knuckle,True)
    tip=p([(292,292.2,5.2),(285,285.4,.4),(283.9,287.4,-4.1)])
    join(m,knuckle+[knuckle[0]],tip+[tip[0]]);m.face(*tip)
    thumb=p([(252.2,304.3,20.6),(252.2,297.5,23.4),(254.1,295.8,21.5)])
    m.face(wrist[3],wrist[0],thumb[1],thumb[0]);m.face(wrist[0],palm[0],thumb[2],thumb[1])
    m.face(palm[0],palm[3],thumb[2]);m.face(palm[3],wrist[3],thumb[0],thumb[2])
    point=m.vertex(274.9,296.3,24.4)
    for a,b in edges(thumb):m.face(a,b,point)

def build_leg(m,root):
    m.material='Leg'
    # Outboard and inboard contours, front and rear depth, measured at
    # matching front/side stations. Rear fullness is concentrated at the seat.
    for y,out,ins,fr,bk in [
      (484,73.5,3.0,46.4,-36.5),(512.8,73.6,3.4,46.8,-29.4),
      (518.3,70.5,4.3,44.9,-26.2),(524,69.3,5.6,44.5,-25.6),
      (552.8,66.9,7,42.0,-23.1),(593.4,52.6,13.5,32.1,-11.7),
      (604.2,51.3,17.3,27.9,-13.4),(644.7,60.4,17.4,23.5,-26.5),
      (734.2,42.4,18.3,13.5,-9.7),(751.8,43.3,18.5,17.7,-12.2)]:
        c=(out+ins)/2;w=(out-ins)/2;mid=(fr+bk)/2
        # Broad anterior quad and flat side facets reflect the wireframe.
        r=m.points([(c-.62*w,y,fr),(c+.63*w,y,fr),(out,y,mid+.34*(fr-mid)),
          (out,y,mid-.35*(mid-bk)),(c+.55*w,y,bk),(c-.54*w,y,bk),
          (ins,y,mid-.37*(mid-bk)),(ins,y,mid+.28*(fr-mid))])
        m.strip(root,r,True);root=r
    m.material='Shoe'
    # Forefoot and heel share the same closed sole; the middle stations
    # form an actual raised arch instead of an intersecting heel block.
    upper=[];lower=[]
    for zt,yt,wt,zb,yb,wb in [
      (46.7,780.8,15.0,49.8,794.0,16.7),(31.4,773.9,17.7,32,794,18.4),
      (17.1,761.5,14.0,15.8,794,14.7),(7.2,758.4,12.4,7.2,774.0,11.4),
      (.2,758.9,12.9,1.3,794.0,8.8),(-13.5,764.2,12.1,-8.1,794,8.3)]:
        upper.append(m.points([(30.3-wt,yt,zt),(30.3+wt,yt,zt)]))
        lower.append(m.points([(30.3-wb,yb,zb),(30.3+wb,yb,zb)]))
    m.face(root[0],root[1],upper[0][1],upper[0][0])
    join(m,root[1:5],[r[1] for r in upper])
    m.face(root[4],root[5],upper[-1][0],upper[-1][1])
    join(m,[root[5],root[6],root[7],root[0]],[r[0] for r in reversed(upper)])
    for j in range(5):
        m.face(lower[j][0],lower[j][1],lower[j+1][1],lower[j+1][0])
        for i in (0,1):m.face(upper[j][i],upper[j+1][i],lower[j+1][i],lower[j][i])
    for j in (0,5):m.face(upper[j][0],upper[j][1],lower[j][1],lower[j][0])

def bob_mesh():
    m=Mesh('Rose - stepped fringe and bob');m.material='Hair'
    levels=[
      [(0,154.5,15.5),(20.3,154.3,15),(21.4,155.6,8),(23.5,157.4,.2),(23.3,159,-12),
       (20.5,158.8,-22),(16,157,-31),(0,156.1,-33.4)],
      [(0,177,42.5),(21.9,177,41.9),(31.0,178,34.2),(37.8,179,20.5),(40.5,179,-.5),
       (39.1,179.2,-21),(30.3,179,-40),(0,176.5,-49.1)],
      [(0,192.8,48.2),(21.4,193,46.9),(30.2,194,42.8),(40,195.8,26.5),(46.6,197,2),
       (45,195.5,-24),(34,196.4,-47.5),(0,195,-58.5)],
      [(0,209.0,44.5),(20.5,209.1,44.1),(25.8,198.8,43.7),(32.9,212.4,38.8),(45.8,215,11),
       (50.5,216,-19),(38.5,217,-43.8),(0,215.5,-58.0)]]
    rr=[m.points(q) for q in levels]
    m.face(*rr[0])
    for a,b in zip(rr,rr[1:]):m.strip(a,b)
    prev=rr[-1][3:];inside_rim=list(rr[-1][:4])
    for pts in [
      [(29.3,228.1,40.1),(44.7,228.4,26.7),(55.3,228.2,-2.2),(45.1,229.5,-36.4),(0,229,-56.3)],
      [(26.2,244.5,31.2),(39.0,248.5,23),(46.55,249.1,-2.3),(40.2,249,-39.4),(0,251,-51.0)],
      [(16.2,258.5,19.4),(24.4,262.6,14),(34.1,260.5,-4.3),(27.5,261.5,-24.2),(0,265.0,-30)]]:
        new=m.points(pts);m.strip(prev,new);inside_rim.append(new[0]);prev=new
    inside_rim.extend(prev[1:]);inside=m.vertex(0,192,0)
    for a,b in zip(inside_rim,inside_rim[1:]):m.face(a,b,inside)
    m.mirror();m.orient();return m

def solid(name,mat,levels):
    m=Mesh(name);m.material=mat
    rings=[m.points(points) for points in levels];m.face(*rings[0])
    for a,b in zip(rings,rings[1:]):m.strip(a,b,True)
    m.face(*rings[-1]);m.orient();return m

def ellipse(cx,y,cz,w,d,n=8,phase=0):
    return [(cx+w*sin(phase+i*2*pi/n),y,cz+d*cos(phase+i*2*pi/n)) for i in range(n)]

def hair_accessories():
    parts=[]
    for s in (-1,1):
        side=' L' if s>0 else ' R'
        levels=[ellipse(x,y,z,w,d,8) for x,y,z,w,d in [
          (52,164,-13,4.4,5),(55.5,170.8,-15,8,9.6),(62.2,194.8,-16,11.8,15.4),
          (65.3,216.5,-17.6,19.1,20.3),(69.6,235.1,-16.4,1.05,1.4)]]
        parts.append(solid('Rose - high pigtail'+side,'Pigtail',[[(s*x,y,z) for x,y,z in r] for r in levels]))
        for label,points in [
            ('outer',[(37.4,177.4,6.5),(55.2,154.6,10),(34,156.5,11.5)]),
            ('inner',[(38.3,174.8,-5),(39.2,148.9,-2),(22.5,157.5,-1.6)])]:
            m=Mesh('Ivory bow '+label+side);m.material='Ribbon'
            a=m.points([(s*x,y,z) for x,y,z in points])
            hi=m.vertex(s*sum(p[0] for p in points)/3,sum(p[1] for p in points)/3,points[0][2]+5)
            lo=m.vertex(s*sum(p[0] for p in points)/3,sum(p[1] for p in points)/3,points[0][2]-5)
            for u,v in edges(a):m.face(u,v,hi);m.face(v,u,lo)
            m.orient();parts.append(m)
    parts.append(solid('Rose - crown curl','Hair',[
        ellipse(-1.3,154.7,-2.3,2.4,2,4),ellipse(-7.1,147.3,-2.7,2.1,1.6,4),
        ellipse(-2.5,137.8,-5.3,1.65,1.35,4),ellipse(13.4,132.1,-10.0,.38,.42,4)]))
    return parts

def waist_pieces():
    # Front and back depth differ substantially at this height.
    pieces=[solid('Rose - waist belt','Belt',[
      ellipse(0,363.8,17.4,31.6,28.0,12),ellipse(0,365.4,17.3,32.0,28.7,12),
      ellipse(0,376.2,17.1,31.3,28.5,12),ellipse(0,377.7,17.0,31.0,28.0,12)])]
    # Fitted cloth runs from the central front slit around each hip. The
    # source shows bare skin immediately beneath the middle of the rear belt.
    pattern=[
        ((.7,45.2),(8.2,400.8,47.8)),((12.1,43.5),(17.2,400.8,48.2)),
        ((19.1,40.5),(27.4,399.1,47.5)),((24,35.7),(32.8,395.2,43.6)),
        ((28.2,29.8),(37.0,393.5,35.8)),((31.0,20.5),(42.5,389.7,23.5)),
        ((30.8,10.2),(41.7,389.7,8.1)),((28.1,2.7),(37.2,393.0,-5.5)),
        ((23.1,-3.0),(33.9,392.5,-11.7)),((18.9,-6.0),(23.1,389.7,-14.0))]
    def blend(a,b,t):
        return tuple(x+(y-x)*t for x,y in zip(a,b))
    for sign,nm in [(1,'L'),(-1,'R')]:
        for j,(start,end) in enumerate([(0,2),(2,5),(5,9)]):
            m=Mesh('Rose - jacket hem '+nm+str(j+1));m.material='Jacket'
            profiles=[]
            for i in range(start,end+1):
                a,b=pattern[i];top=(a[0],376.9,a[1]);hem=b
                if i==start and i>0 or i==end and i<len(pattern)-1:
                    neighbor=i+1 if i==start else i-1
                    na,nb=pattern[neighbor]
                    top=blend(top,(na[0],376.9,na[1]),.018)
                    hem=blend(hem,nb,.092)
                mid=blend(top,hem,.53)
                profiles.append((top,mid,hem))
            rows=[m.points([(sign*x,y,z) for x,y,z in col]) for col in zip(*profiles)]
            for r,n in zip(rows,rows[1:]):m.strip(r,n)
            outer=list(m.vertices);faces=list(m.faces)
            inner=[m.vertex(x*.985,648-h,17.3+(z-17.3)*.98) for x,h,z in outer]
            for f in faces:m.face(*[inner[k] for k in reversed(f)])
            loop=[*rows[0],rows[1][-1],*reversed(rows[-1]),rows[1][0]]
            for u,v in edges(loop):m.face(u,v,inner[v],inner[u])
            m.orient();pieces.append(m)
    return pieces

meshes=[body_mesh(),bob_mesh(),*hair_accessories(),*waist_pieces()]
if __name__=='__main__':
    print([(m.name,len(m.vertices),sum(len(f)-2 for f in m.faces)) for m in meshes])
