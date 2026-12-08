"""Build the shared body from the Ash panels and register fuller shapes to Rose Mint."""
import json
import math
import struct
import zlib
from pathlib import Path

HERE=Path(__file__).resolve().parent
import model as ash
import rose_fit_model as rose
from model import Mesh,edges,dot,sub,cross,unit

ASSETS=HERE.parent/'assets'
SOURCE=HERE
S=ash.SCALE
CONTROL_NAMES=['Bust','Waist','Hips','Thighs','Butt','LegRatio','Height']
NAMES=[s+e for s in CONTROL_NAMES for e in ('Plus','Minus')]
MOTION=['ChestDownL','ChestUpL','ChestDownR','ChestUpR']
IDLE=['IdleArms','IdleWide','IdleBreath']
ROSE={'Bust':.70,'Hips':.65,'Thighs':.60}

def ramp(v,a,b):
    t=max(0,min(1,(v-a)/(b-a)))
    return t*t*(3-2*t)

def curve(x,points):
    for (a,p),(b,q) in zip(points,points[1:]):
        if x<=b:
            t=max(0,min(1,(x-a)/(b-a)))
            return p+(q-p)*t
    return points[-1][1]

def bare_leg(m,root):
    m.material='Body'
    # Same six landmarks as Ash's pelvis, connected to a bare ankle and foot.
    stations=[(363,34.2,29.1,40,-24),(392,33.5,26.2,40,-19.7),
              (420,32.5,22.8,37.1,-12),(459,31.5,17.4,31.5,-7.6),
              (471,31.2,16.6,30.0,-8.4),(507,30.3,20.5,20.4,-25.3),
              (528,30.1,19.0,15.6,-29.0),(571,29.0,12.3,5.8,-23.3),
              (603,28.5,9.4,3.0,-19.8),(617,28.4,10,8.5,-20.0)]
    for row,c,w,fr,bk in stations:
        d=(fr+bk)/2
        ring=m.points([(c-.58*w,row,fr-.7),(c+.58*w,row,fr),
           (c+w,row,d+.8),(c+.6*w,row,bk),(c-.58*w,row,bk+1.0),(c-w,row,d+.9)])
        m.strip(root,ring,True);root=ring
    for points in [
        [(18,637,43.4),(35,635,41),(42.5,634,13),(37.2,632,-23),(20,632,-24),(15.6,636,13)],
        [(14.9,642.5,49.8),(35.8,642,47),(44.3,641,20),(37.6,642,-26),(19.1,642,-26),(13.5,642,17)],
        [(15,647.5,48),(35.2,647.5,45),(43,648,18),(36.7,648,-25.3),(19.8,648,-25.3),(14.1,648,17)]]:
        ring=m.points(points);m.strip(root,ring,True);root=ring
    m.face(*root)

def split_horizontal(m,row):
    # Insert only the loops that let a cup compress or settle without a hinge.
    old=(m.faces,m.materials,m.surface)
    m.faces=[];m.materials=[];m.surface=[]
    for face,mat,region in zip(*old):
        m.material,m.region=mat,region
        ys=[648-m.vertices[i][1] for i in face]
        if min(ys)<row<max(ys):
            upper=[];lower=[]
            for i,j in edges(face):
                a,b=m.vertices[i],m.vertices[j];ya,yb=648-a[1],648-b[1]
                if ya<=row:upper.append(i)
                if ya>=row:lower.append(i)
                if (ya-row)*(yb-row)<0:
                    t=(row-ya)/(yb-ya)
                    k=m.vertex(round(a[0]+(b[0]-a[0])*t,6),row,round(a[2]+(b[2]-a[2])*t,6))
                    upper.append(k);lower.append(k)
            for part in (upper,lower):
                if len(part)>=3:m.face(*part)
        else:m.face(*face)

def make_body():
    original=ash.build_leg
    try:
        ash.build_leg=bare_leg
        m=ash.build_body()
    finally:ash.build_leg=original
    # Close the crown with a shallow dome visible in the bald option.
    top=m.vertex(0,60.2,-2)
    for i in reversed(range(len(m.faces))):
        f=m.faces[i]
        if all(648-m.vertices[k][1]<72 for k in f):
            m.material=m.materials.pop(i);m.region=m.surface.pop(i);m.faces.pop(i)
            for a,b in edges(f):
                if abs(m.vertices[a][0])+abs(m.vertices[b][0])>0:m.face(a,b,top)
    for y in (216.5,233.0,279.0,306.0,335.5):split_horizontal(m,y)
    m.orient()
    # Route the underarm diagonal down the fixed rib cage, not from
    # the back of the armpit across the moving outer cup. Same tri count.
    for old,new in [
        ([39,46,40],[39,46,373,40]),([46,372,373,40],[46,372,373]),
        ([223,224,228],[223,224,379,228]),([228,224,379,378],[228,379,378]),
        ([40,166,39],[40,166,167]),([39,166,167],[40,167,39]),
        ([224,223,334],[224,335,334]),([223,335,334],[224,223,335])]:
        i=m.faces.index(old)
        m.faces[i]=new[:3]
        if len(new)==4:
            m.faces.append([new[0],new[2],new[3]])
            m.materials.append(m.materials[i]);m.surface.append(m.surface[i])
    # Build each ear into the side of the head. One raised rim and a shallow bowl.
    for side,outer in [(1,[6,11,14,15,17,7]),(-1,[203,206,208,209,210,204])]:
        for i in reversed(range(len(m.faces))):
            if len(m.faces[i])==4 and set(m.faces[i])<=set(outer):
                for field in [m.faces,m.surface,m.materials]:field.pop(i)
        rim=m.points([(side*x,y,z) for x,y,z in [(35,108,1),(36,115,5),(31,130,2),
                      (31.2,129,-3),(36.8,117,-7),(36.2,108,-5)]])
        fold=m.points([(side*x,y,z) for x,y,z in [(34.7,111,.7),(34,116,2.4),(31,125,.5),
                       (31.3,124,-2.7),(34.3,117,-4.5),(34.8,111,-3.5)]])
        bowl=m.vertex(side*33.2,117,-1)
        m.material='Face and arms'
        for j in range(6):
            k=(j+1)%6
            m.region='Ear rim'
            m.face(*( [outer[j],outer[k],rim[k],rim[j]][::side] ))
            m.region='Ear bowl'
            m.face(*( [rim[j],rim[k],fold[k],fold[j]][::side] ))
            m.region='Ear fold'
            m.face(*( [fold[j],fold[k],bowl][::side] ))
    return m

def extent(mesh,row):
    pts=[]
    for f in mesh.faces:
        for i,j in edges(f):
            a,b=mesh.vertices[i],mesh.vertices[j];ya,yb=648-a[1],648-b[1]
            if min(ya,yb)<=row<max(ya,yb):
                t=(row-ya)/(yb-ya);pts.append((a[0]+t*(b[0]-a[0]),a[2]+t*(b[2]-a[2])))
    return max(p[0] for p in pts),min(p[1] for p in pts),max(p[1] for p in pts)

body=make_body()
hair=Mesh('Hair')
for source in ash.meshes[1:]:
    remap=[hair.vertex(x,647-h,z) for x,h,z in source.vertices]
    for f,mat in zip(source.faces,source.materials):
        hair.material=mat;hair.region=source.name;hair.face(*[remap[k] for k in f])
hair2=Mesh('Hair2')
for source in rose.meshes[1:9]:
    remap=[]
    for x,h,z in source.vertices:
        row=curve(648-h,[(130,37),(154,57),(177,76),(193,88),(209,99),(228,120),(255,149),(265,156)])
        remap.append(hair2.vertex(x,row,z-8))
    for f,mat in zip(source.faces,source.materials):
        hair2.material=mat;hair2.region=source.name;hair2.face(*[remap[k] for k in f])

def clear_temple(mesh, pink):
    for i,(x,h,z) in enumerate(mesh.vertices):
        row=648-h
        temple=ramp(abs(x),13,30)*ramp(z,3,25)*ramp(row,83,104)*(1-ramp(row,137,158))
        x+=math.copysign(3.5*temple,x)
        z-=10.5*temple
        h+=3.5*temple
        if pink and z < -16:
            z=-16+(z+16)*.70
        mesh.vertices[i]=(x,h,z)

def attach_pigtail(mesh,side):
    # Open two facing quads and stitch their boundaries. The locks share
    # vertices with the bob and the pigtail, including at the tie.
    verts=mesh.vertices
    def select(region, facing, target):
        candidates=[]
        for i,(f,label) in enumerate(zip(mesh.faces,mesh.surface)):
            if region not in label or len(f)!=4:continue
            pts=[verts[k] for k in f]
            center=tuple(sum(axis)/4 for axis in zip(*pts))
            n=unit(cross(sub(pts[1],pts[0]),sub(pts[2],pts[0])))
            if center[0]*side>0 and n[0]*facing>.22:
                candidates.append((math.dist(center,target),i))
        return min(candidates)[1]
    a=select('fringe and bob',side,(side*32,579,-19))
    b=select('high pigtail',-side,(side*49,579,-19))
    start=mesh.faces[a][:]
    end=mesh.faces[b][::-1]
    end=min((end[i:]+end[:i] for i in range(4)),key=lambda seq:sum(math.dist(verts[j],verts[k]) for j,k in zip(start,seq)))
    for i in sorted([a,b],reverse=True):
        for field in (mesh.faces,mesh.surface,mesh.materials):field.pop(i)
    center=tuple(sum(verts[k][d] for k in start)/4 for d in range(3))
    inset=[]
    for k in start:
        x,h,z=(.42*verts[k][d]+.58*center[d] for d in range(3))
        inset.append(mesh.vertex(x,648-h,z))
    mesh.material='Hair';mesh.region='Twin-tail root'
    mesh.strip(start,inset,True)
    mesh.strip(inset,end,True)

clear_temple(hair,False)
clear_temple(hair2,True)
for side in (-1,1):
    attach_pigtail(hair2,side)
roy=rose.meshes[0]
ratio=(648-60.2)/(794-154.4)
b0,_,bf0=extent(body,224.5);br,_,bfr=extent(roy,332.5)
_,nb,nf=extent(body,263.8);_,rb,rf=extent(roy,375)
registration=(nf+nb)/2-ratio*(rf+rb)/2
cup_width=(br*ratio-b0)/ROSE['Bust']
cup_depth=(bfr*ratio+registration-bf0)/ROSE['Bust']
h0,seat0,_=extent(body,350.8);hr,seatr,_=extent(roy,468.8)
hip_width=(hr*ratio-h0)/ROSE['Hips']
seat_depth=(seat0-(seatr*ratio+registration))/ROSE['Hips']
t0,_,_=extent(body,392.1);tr,_,_=extent(roy,511.9)
thigh_width=(tr*ratio-t0)/ROSE['Thighs']

def arm_weight(x,row):
    return ramp(abs(x),29.5,64)*(1-ramp(row,202.7,210))*ramp(row,152,164)

# Keep the original face UVs and frontal eye spacing. Carry the outer
# eye corners back in depth, then run the cheek down to the jaw perimeter.
head_landmarks = {
    4:(0,91,35), 5:(26.6,92,20.0), 9:(0,120,35.2), 10:(27.3,120.5,19.1),
    12:(0,147.5,27), 13:(18.3,142.6,18.0), 14:(24.0,133.1,0.6),
    18:(0,128.5,40.0), 19:(4.95,130.9,32.1),
    21:(0,146.2,14.1), 22:(11.6,140.5,9.4), 23:(14.6,133.5,-1),
    24:(12.5,133.7,-10), 25:(0,133.5,-13.2)
}
head_positions = {(abs(body.vertices[k][0]),*body.vertices[k][1:]):v for k,v in head_landmarks.items()}

def base_pos(p,is_hair):
    x,h,z=p;y=648-h;arm=0 if is_hair else arm_weight(x,y)
    if not is_hair and abs(x)<66:
        # Start the outer cup in front of the inner arm, leaving room for
        # the thickest idle arm even when the chest moves upward.
        underarm=ramp(abs(x),24,30)*(1-ramp(abs(z),4,12))*curve(y,[(204,0),(216,1),(226,1),(243,0)])
        z+=9*underarm
        x-=math.copysign(3*underarm,x)
        cup_root=ramp(abs(x),32,37)*ramp(z,13,19)*(1-ramp(z,25,36))*curve(y,[(201,0),(207.5,1),(216.5,.7),(226,0)])
        z+=5*cup_root
        x-=math.copysign(2*cup_root,x)
        rounding=curve(y,[(194,0),(205.5,1.6),(216.5,2.6),(224.5,0),
                           (233,3.25),(241.4,.8),(246,0)])
        z+=rounding*ramp(z,9,43)*ramp(abs(x),1,14)
        # Fill part of the center-to-apex depth difference under the fabric.
        z+=1.4*curve(y,[(184,0),(207,1),(225,.85),(244,0)])*ramp(z,18,31)*(1-ramp(abs(x),0,17))
        head=head_positions.get((abs(p[0]),p[1],p[2]))
        if head:
            x=math.copysign(head[0],p[0]);h=648-head[1];z=head[2]
        if (abs(x),round(y,1))==(34.4,118.8):
            x-=math.copysign(4.4,x); z-=1.5
        if z<0:
            fullness=curve(y,[(296,0),(325,4.2),(335.5,4.6),(346,1.5),(363,0)])
            z-=fullness*ramp(abs(x),0,28)*ramp(-z,8,20)
            z+=3.2*(1-ramp(abs(x),0,35))*curve(y,[(298,0),(323,1),(346,0)])
    if arm:
        sign=1 if x>=0 else -1
        angle=math.radians(51+9*ramp(abs(x),75,160))*arm;u=abs(x)-40;v=h-(648-181.8)
        x=sign*(40+u*math.cos(angle)+v*math.sin(angle)+10.0*arm)
        h=648-181.8-u*math.sin(angle)+v*math.cos(angle)
        z+=2.4*arm
        # Narrow the lateral deltoid, most at its high outer corner.
        x-=sign*curve(abs(p[0]),[(29,0),(40,3.1),(44,4.1),(75,4),(114,1.1),(152,0)])*ramp(h,425,449)
    return (x*S,h*S,z*S)

def influence(p):
    x,h,z=p;a=abs(x);y=648-h
    band=curve(y,[(180,0),(190,.09),(205.6,.64),(218,1),(225.8,1),(235,.84),
                  (241,.58),(247,.18),(257,0)])
    front=ramp(z,2.2,44)
    width_w=ramp(z,-3,20)*ramp(a,0,25)
    support=curve(y,[(183,0),(197,.17),(208,.57),(221,1),(231,1),(241,.81),
                     (248,.67),(265,.35),(282,.1),(297,0)])
    cup=support*ramp(z,-5,28)*(.70+.30*ramp(a,0,16))
    if a>57:return 0.,0.,0.
    return band*width_w,band*front*(.15+.85*ramp(a,0,16)),cup

def height_progress(h):
    return curve(h,[(0,0),(.11,.018),(.52,.33),(.84,.61),(1.19,.81),(1.40,.985),(1.44,1.)])

def idle_delta(p,name):
    x,h,z=p
    row=648-h
    if name=='IdleBreath':
        w=curve(row,[(150,0),(168,.72),(204,1),(244,.74),(282,0)])
        return (0,.005*w,.006*w*ramp(z,-12,35)*(1-ramp(abs(x),38,73)))
    if abs(x)<70 or not 154<row<207:return (0.,0.,0.)
    # Rotate each existing arm ring into a relaxed stance, with a soft
    # bend at the elbow and the fingers pointing slightly inward.
    a=abs(x)
    if a<90:    u,v,d,c,y,f,angle,pitch=70.6,438,3.5,60,427.5,-4,27,-8
    elif a<130:u,v,d,c,y,f,angle,pitch=90.5,404,2,64.5,389,-8,23,3
    elif a<180:u,v,d,c,y,f,angle,pitch=104.4,368.5,3.5,72.5,353,2,18,14
    else:      u,v,d,c,y,f,angle,pitch=129,322,4.5,82,303,15,32,5
    bx,by,bz=base_pos((a,h,z),False)
    U,V,D=bx/S-u,by/S-v,bz/S-d
    angle,pitch=map(math.radians,(angle,pitch))
    xx=U*math.cos(angle)+V*math.sin(angle)
    yy=V*math.cos(angle)-U*math.sin(angle)
    X=c+xx; Y=y+yy*math.cos(pitch)+D*math.sin(pitch)
    Z=f-yy*math.sin(pitch)+D*math.cos(pitch)
    if name=='IdleWide':
        # Open the arm from the shoulder as the hips and thighs widen.
        angle=math.radians(7.5)
        X,Y=40+(X-40)*math.cos(angle)-(Y-466.2)*math.sin(angle),466.2+(Y-466.2)*math.cos(angle)+(X-40)*math.sin(angle)
    return (math.copysign(1,x)*(X*S-bx),Y*S-by,Z*S-bz)

# Every shared shoulder corner stays pinned during chest edits and motion.
arm_vertices={body.vertices[k] for face,mat in zip(body.faces,body.materials)
              if mat=='Face and arms' for k in face}
arm_modes={'ArmThickness':'','IdleThickness':'IdleArms','WideThickness':'IdleWide'}
thickness={}
for prefix,pose in arm_modes.items():
    offsets={}
    for side in [-1,1]:
        for lo,hi,gain in [(70,90,.27),(90,130,.20),(130,180,.24),(180,215,.075)]:
            ring=[p for p in arm_vertices if lo<side*p[0]<hi and 154<648-p[1]<207]
            assert len(ring)==6
            points=[tuple(a+b for a,b in zip(base_pos(p,False),idle_delta(p,pose) if pose else (0,0,0))) for p in ring]
            center=tuple(sum(axis)/len(ring) for axis in zip(*points))
            for p,point in zip(ring,points):
                offsets[p]=tuple(gain*d for d in sub(point,center))
    thickness[prefix+'Plus']=offsets
    thickness[prefix+'Minus']={p:tuple(-d for d in v) for p,v in offsets.items()}

def target_delta(p,name,is_hair):
    x,h,z=p;y=648-h;a=abs(x);sgn=1 if x>=0 else -1;dx=dy=dz=0.
    if is_hair and name=='CapFit':
        # Tuck only the crown and ribbon roots into the band's oval.
        tuck=1-ramp(y,94,113)
        radius=math.hypot(x/36,(z+4)/39)
        fitted=.8+.19*(1-math.exp(-max(radius-.8,0)/.19)) if radius>.8 else radius
        scale=1+(fitted/max(radius,1e-7)-1)*tuck
        ceiling=648-68
        return (x*(scale-1)*S,-.85*max(h-ceiling,0)*S,(z+4)*(scale-1)*S)
    if name.startswith('Height'):
        change=.22 if name.endswith('Plus') else -.18
        if is_hair:return (0,change,0)
        lift=change*height_progress(h*S)
        arm=arm_weight(x,y)
        if not arm:return (0,lift,0)
        # Scale in the final A-pose about the moving shoulder, including the
        # hand. Blend into the shared shoulder ring to keep the torso intact.
        root=(sgn*40*S,(648-181.8)*S,2.4*S)
        px,py,pz=sub(base_pos(p,False),root)
        scale=arm*change/1.68
        return (px*scale,py*scale+arm*change*height_progress(root[1])+(1-arm)*lift,pz*scale)
    if is_hair:return (0.,0.,0.)
    if name in IDLE:return idle_delta(p,name)
    if name=='LowerChin':
        weight=ramp(y,131,149)*(1-ramp(y,150,155))*ramp(z,6,25)
        return (0,-2.1*S*weight,0)
    if name.startswith('Calves'):
        weight=ramp(y,471,508)*(1-ramp(y,528,603))
        center_x=curve(y,[(471,31.2),(507,30.3),(528,30.1),(603,28.5)])
        center_z=curve(y,[(471,10.8),(507,-2.45),(528,-6.7),(603,-8.4)])
        gain=(.32 if name.endswith('Plus') else -.32)*weight*S
        return (sgn*(a-center_x)*gain,0,(z-center_z)*gain)
    if name.startswith('ShoulderWidth'):
        weight=ramp(a,17,42)*ramp(y,155,166)*(1-ramp(y,203,223))
        if p in arm_vertices and a>54:weight=1
        return ((1 if name.endswith('Plus') else -1)*sgn*11*S*weight,0,0)
    if name.startswith('UpperTorso'):
        sign=1 if name.endswith('Plus') else -1
        weight=curve(y,[(150,0),(165,.35),(182,.85),(207,1),(246,.92),(264,.55),(289,0)])
        if a>57 and 154<y<207:
            shift=6.2
        else:
            shift=min(a,43)*.17*weight
            # The front cup and its outer edge stay fixed. Transfer width
            # through the side ribs and back, fading above and below the cup.
            cup_band=ramp(y,180,197)*(1-ramp(y,243,263))
            shift*=1-cup_band*ramp(z,1,18)
        return (sign*sgn*shift*S,0,0)
    if name in thickness:return thickness[name].get(p,(0.,0.,0.))
    large=name.endswith('Plus');v=1 if large else -1
    if name.startswith('LegRatio'):
        # The hip seam moves between fixed ankle and shoulder landmarks.
        return (0,v*.063*curve(y,[(182,0),(352,1),(608,0)])*(1-arm_weight(x,y)),0)
    elif name.startswith('Bust') or name.startswith('Chest'):
        if p in arm_vertices or a>57:return (0.,0.,0.)
        wx,wz,w=influence(p)
        if name.startswith('Bust'):
            dx=v*sgn*wx*(cup_width if large else 10.2)
            dz=v*wz*(cup_depth if large else 18.7)
            center=curve(y,[(185,0),(205,.78),(222,1),(236,.87),(249,0)])*ramp(z,17,32)*(1-ramp(a,0,21))
            dz+=(13.0 if large else -9.2)*center
            lower=curve(y,[(190,0),(205,.11),(216,.30),(225,.50),(233,.77),(241,1),
                           (252,1),(264,.81),(279,.59),(306,.19),(329,0)])
            fall=ramp(z,-15,24)*(.86+.14*ramp(a,0,15))*(1-ramp(a,47,57))
            dy=-lower*fall*(22.0 if large else -5.0)
            if large:
                rounding=curve(y,[(190,0),(205.5,6.1),(216.5,.9),(224.4,0),
                                  (233,3.9),(241.4,5.5),(247,0)])
                dz+=rounding*ramp(z,9,43)*ramp(a,1,16)*(1-ramp(a,45,57))
                # Keep the outer cup ahead of the upper arm at the axilla.
                side=ramp(a,28,36)*ramp(z,4,16)*(1-ramp(z,24,38))
                dz+=side*curve(y,[(198,0),(207.5,10),(226,10),(241,0)])
                dx-=sgn*side*curve(y,[(198,0),(207.5,6),(216,2),(226,0)])
                dx-=sgn*1.5*ramp(a,23,31)*(1-ramp(abs(z),3,13))*curve(y,[(204,0),(216,1),(231,0)])
        else:
            left=ramp(x,-13,13)
            w*=left if name.endswith('L') else 1-left
            dy=(-.07 if 'Down' in name else .07)*w/S
            dz=-dy*.085
    elif name.startswith('Waist'):
        w=curve(y,[(241,0),(251,.42),(264,1),(280,.85),(294,.52),(321,0)])
        dx=v*x*(.34 if large else .24)*w
        dz=v*(z-11)*(.31 if large else .23)*w
    elif name.startswith(('Hips','Butt')):
        w=curve(y,[(278,0),(302,.32),(323,.81),(346,1),(355,.97),(373,.57),(396,.07),(417,0)])
        rear=-v*w*(seat_depth if large else 10.7)*ramp(12-z,0,34)
        if name.startswith('Hips'):
            dx=v*sgn*ramp(a,3,50)*w*(hip_width if large else 8.8)
            dz=v*w*6.0*ramp(z,10,36)+.20*rear
        else:dz=.80*rear
    elif name.startswith('Thighs'):
        w=curve(y,[(343,0),(355,.29),(369,.87),(392,1),(418,.79),(444,.38),(465,0)])
        center=curve(y,[(349,34.3),(393,33.4),(460,31.5)])
        side=(a-center)/26
        shift=side*(thigh_width if large else 11.5) if side>0 else side*(4.4 if large else 7.4)*ramp(a,0,7)
        dx=v*sgn*shift*w
        dz=v*(z-8)*(.37 if large else .29)*w
    return dx*S,dy*S,dz*S

def original_texture():
    b=(SOURCE/'Female_PSX_Ash_512_Atlas.png').read_bytes()
    pieces=[];i=8
    while i<len(b):
        n,t=struct.unpack_from('>I4s',b,i)
        if t==b'IDAT':pieces.append(b[i+8:i+8+n])
        i+=12+n
    data=zlib.decompress(b''.join(pieces))
    assert len(data)==512*2049 and not any(data[j] for j in range(0,len(data),2049))
    return bytearray(b''.join(data[j+1:j+2049] for j in range(0,len(data),2049)))

def write_png(path,pixels):
    def chunk(k,x):return struct.pack('>I',len(x))+k+x+struct.pack('>I',zlib.crc32(k+x))
    rows=b''.join(b'\0'+pixels[i:i+2048] for i in range(0,len(pixels),2048))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',512,512,8,6,0,0,0))+
                     chunk(b'IDAT',zlib.compress(rows,9))+chunk(b'IEND',b''))

# Give the curved top more pixels than the almost uniform lower legs.
v_rows=[(152,193),(264,350),(392,431),(648,510)]
row_at_v=[(v,y) for y,v in v_rows]

def distance_to_edge(x,y,points):
    best=36.
    for (a,b),(c,d) in zip(points,points[1:]):
        if a>x+6 or c<x-6:continue
        u,v=c-a,d-b
        t=max(0,min(1,((x-a)*u+(y-b)*v)/(u*u+v*v)))
        best=min(best,(x-a-t*u)**2+(y-b-t*v)**2)
    return math.sqrt(best)

def paint():
    pixels=original_texture()
    mask=bytearray(512*512*4)
    for iy in range(192):
        for ix in range(512):
            n=(iy*512+ix)*4
            r,g,b=pixels[n:n+3]
            is_skin=320<=ix<416 or ix<160 and r>149 and r>g+13 and r>b+15
            brow=ix<160 and 68<iy<95 and (r,g,b)==(121,99,82)
            iris=ix<160 and 92<iy<125 and (r,g,b) in [(64,73,82),(87,99,103),(144,158,153)]
            mask[n:n+4]=bytes([255*is_skin,255*(160<=ix<320 or brow),255*iris,255])
            if ix in range(418,436) and iy<100:
                ear_shade=curve(ix,[(418,0),(420,0),(434,1)])
                pixels[n:n+3]=bytes(round(c-d*ear_shade) for c,d in zip((231,199,177),(37,49,42)))
                mask[n:n+4]=bytes((255,0,0,255))
            if ix>483:pixels[n:n+4]=bytes((235,227,219,255))
    bell=lambda x,w: math.exp(-min(100,(x/w)**2))
    # The sleeve-length skin island wraps both arms. Periodic shading joins
    # across the UV seam and follows the same elbow through both poses.
    def around(phase,center,width):
        return bell((phase-center+.5)%1-.5,width)
    for iy in range(106,192):
        phase=(iy+.5-109)/63
        for ix in range(416,512):
            length=30+(ix+.5-418)*2.0
            elbow=bell(length-114,11)*around(phase,.50+.048*math.tanh((length-114)/7),.076)
            inner=bell(length-114,8)*around(phase,.10-.065*math.tanh((length-114)/5),.08)
            deltoid=bell(length-47,12)*around(phase,.22+.047*math.tanh((length-47)/7),.15)
            joint=ramp(elbow+.70*inner,.12,.68)
            warmth=.78*deltoid+1.55*joint
            lift=1.8*bell(length-109,11)*around(phase,.59,.064)
            n=(iy*512+ix)*4
            pixels[n:n+4]=bytes([round(c+lift-d*warmth) for c,d in zip((235,207,185),(13,20,17))]+[255])
            mask[n:n+4]=bytes((255,0,0,255))
    bare=bytearray(pixels)
    layers={key:bytearray(512*512*4) for key in ('tee','stockings')}
    def ink(layer,n,color,coverage,shade):
        layers[layer][n:n+4]=bytes([max(0,min(255,round(c+shade))) for c in color]+[round(255*coverage)])
    for iy in range(106,192):
        for ix in range(416,512):
            length=30+(ix+.5-418)*2.0
            shade=-10*bell(length-81,2)+2*math.cos(iy*.1)
            ink('tee',(iy*512+ix)*4,(185,177,156),1-ramp(length,84,85),shade)
    for iy in range(192,512):
        y=curve(iy+.5,row_at_v)
        for ix in range(512):
            back=ix>=256;x=abs((((ix+.5)%256)-128)/1.69)
            skin=(235,207,185)
            light=(3.4*bell(x-17,13)-5.5*bell(y-253,8)*bell(x-16,20)
                   -5.2*bell(y-(270+2*math.cos(x/9)),9)*bell(x-20,11)
                   -10*bell(y-282.4,2.1)*bell(x,2.3)
                   +6*bell(y-458,9)*bell(x-31,11)-4.5*bell(y-470,5)*bell(x-30,14)
                   -5*bell(y-615,8)*bell(x-32,16))
            if back:light=2.7*bell(x-17,13)-4*bell(x,6)*bell(y-265,47)-3*bell(y-470,8)
            cleft=0  # Center shading follows the bust setting in the material.
            if not back:light+=4.7*bell(y-205,11)*bell(x-8,5)
            # Small warm shifts describe the landmarks at low contrast.
            clavicle=bell(x-12,9)*bell(y-(178.2-.38*x),2.8)
            patella=bell(x-32,10)*bell(y-(466.5+.22*abs(x-32)),5.2)
            back_knee=bell(x-32,13)*bell(y-(465+.24*(x-32)),4.5)
            blade=bell(y-211,18)*bell(x-(15+.26*(y-207)),4.8)
            warmth=(.70*blade+.59*back_knee) if back else (.78*clavicle+.68*patella)
            if not back:light+=1.5*bell(y-(175.5-.38*x),2.3)*bell(x-12,9)
            rgb=[v+light-cleft*shade-warmth*d for v,shade,d in zip(skin,(34,55,49),(8,13,11))]
            if not back:
                pelvis=bell(x-26,13)*bell(y-(306-.47*(x-22)),3.0)
                rgb=[c-pelvis*d for c,d in zip(rgb,(7,11,9))]
            else:
                scapula=bell(y-209,16)*bell(x-(16+.32*(y-209)),2.8)
                rgb=[c-scapula*d for c,d in zip(rgb,(5,8,7))]
            n=(iy*512+ix)*4
            bare[n:n+4]=bytes([max(0,min(255,round(c))) for c in rgb]+[255])
            neck=curve(x,[(0,182 if not back else 168),(11,179 if not back else 165),(21,165),(23,151)])
            collar=y-neck
            tee_coverage=ramp(collar,-.5,.5)*(1-ramp(y,291,292))
            ink('tee',n,(185,177,156),tee_coverage,light*.65-19*bell(collar-1.6,1.5)-11*bell(y-289,1.5))
            stocking_edge=414
            ink('stockings',n,(56,55,65),ramp(y,stocking_edge,stocking_edge+1),3*math.cos(ix*.019)-13*bell(y-418,3)+5*bell(y-423,1.7))
            inner=[(0,215),(5,214.5),(11,210.5),(16,201),(19.8,186)] if not back else [
                   (0,185),(10,184),(16,179),(19.8,173)]
            # Straps cross the shoulder ridge at the same X on both UV islands.
            edge=inner+[(21.3,151),(27,151),(28.3,173),(29.5,183),(31.5,190.5),
                        (34,195.8),(36.5,199.6),(40,201.2),(46,202.5),
                        (53,203.7),(61,204.5),(68,205),(77,205)]
            top=curve(x,edge)
            # Measure across the edge so trim and antialiasing have even width
            # on both the near-vertical strap and the horizontal underarm.
            inset=math.copysign(distance_to_edge(x,y,edge),y-top) if y<222 else y-top
            hem=252-.021*x+1.2*math.cos(x/20)
            waist=311+2.1*math.cos(x/26)
            leg=373.4-.117*x+1.75*math.cos((x-30)/17)
            bra=min(inset,hem-y);short=min(y-waist,leg-y)
            cloth=max(bra,short)
            mix=0.
            if cloth>-1.7:
                facet=5*bell(x-22,18)+2.8*math.cos(x*.12+y*.046)
                grain=1.1*math.sin(ix*.81+iy*.15)*math.cos(iy*.65)
                side_panel=ramp(x,33 if bra>short else 43,47 if bra>short else 60)
                fabric=[base+facet+grain-10*side_panel for base in (109,112,118)]
                if bra>short:
                    if back:
                        facet_change=-3.6*scapula-4.8*blade+1.5*bell(x-23,9)*bell(y-203,13)
                    else:
                        cup_under=bell(x-18,16)*bell(y-(239+.13*(x-18)),6.5)
                        facet_change=1.8*bell(x-20,12)*bell(y-221,10)-4.8*cup_under
                    fabric=[v+facet_change for v in fabric]
                    seam=min(abs(inset),abs(y-hem))
                    band=ramp(y,hem-8.4,hem-7.3)
                    panel=abs(x-(23+(y-210)*.26))
                else:
                    if back:
                        seat=1.8*bell(x-28,18)*bell(y-342,14)-4*bell(x-30,21)*bell(y-(356-.018*(x-28)**2),2.7)
                        fold_y=358-.012*(x-29)**2
                        seat-=4.8*bell(x-29,20)*bell(y-(355-.17*(x-29)),6)
                        seat-=4.6*bell(x-29,18)*bell(y-fold_y,2.2)
                        seat+=1.6*bell(x-29,17)*bell(y-fold_y+3.4,2.2)
                        fabric=[v+seat for v in fabric]
                    else:
                        crease_y=356-.60*x+.002*x*x
                        fold=bell(x-29,22)*bell(y-crease_y,2.8)
                        lift=bell(x-29,19)*bell(y-crease_y+3.8,3.1)
                        fabric=[v-5.8*fold+1.7*lift for v in fabric]
                    seam=min(abs(y-waist),abs(y-leg))
                    band=max(1-ramp(y,waist+7.2,waist+8.4),ramp(y,leg-4.4,leg-3.6))
                    panel=abs(x-(42+(y-322)*.045))
                for c in range(3):fabric[c]-=band*30
                piping=.66*bell(seam-1.1,1.25)+.22*bell(panel,1.2)
                fabric=[v*(1-piping)+t*piping for v,t in zip(fabric,(49,50,56))]
                mix=ramp(cloth,-.75,.85)
                rgb=[v*(1-mix)+f*mix for v,f in zip(rgb,fabric)]
            if y>=384:
                phase=((ix+.5-32)/320-.5)*math.tau
                front=(1+math.cos(phase))*.5
                knee=ramp(bell(y-(466+3*abs(math.sin(phase))),6.8),.14,.74)
                light=(7*bell(y-455,9)-14*knee)*front-10*knee*(1-front)
                skin_leg=[v+light-d*knee for v,d in zip(skin,(1,3,2))]
                # Match a neutral boundary where the shorts panel ends.
                t=ramp(y,384,391)
                rgb=[c*(1-t)+l*t for c,l in zip(rgb,skin_leg)]
                mix*=1-t
            n=(iy*512+ix)*4
            mask[n:n+4]=bytes([round(255*(1-mix)),0,0,255])
            pixels[n:n+4]=bytes([max(0,min(255,round(v))) for v in rgb]+[255])
    write_png(ASSETS/'female_512.png',pixels)
    write_png(ASSETS/'regions.png',mask)
    write_png(ASSETS/'skin_base.png',bare)
    for key,data in layers.items():write_png(ASSETS/(key+'.png'),data)

# Unfold the cup around the rib cage. The two islands meet along the
# underarm meridian at U=68 in panel coordinates. A frontal X projection
# reverses direction on the outer cup, duplicating the armhole piping.
def bilateral(p):
    return tuple(round(v,4) for v in (abs(p[0]),p[1],p[2]))

cup_u={bilateral(body.vertices[k]):u for u,rail in [
    (36.5,[39]), (34,[45,371,49,383,56]), (49,[46,372,50,384,57]),
    (68,[40,373,51,385,60]), (33.4,[41,374,52,386,61])
] for k in rail}

def uvs(m,face,mat,region,k,is_hair):
    x,h,z=m.vertices[k];row=648-h
    if region in ('Ear bowl','Ear fold'):
        inner=round(row,2) in (111,116,124,125) or (abs(x)==34.3 and row==117)
        return (433 if inner else 424 if region=='Ear fold' else 420)/512,72/512
    if is_hair:
        if mat=='Ribbon':return 496/512,74/512
        if mat=='Gloves and ties':return 460/512,74/512
        if m is hair2:
            u=83.0+71*abs(math.atan2(x,z+13))/math.pi
            if mat=='Pigtail':
                u=120+(abs(x)-curve(row,[(64,54),(94,62),(127,69)]))*1.72
            return max(81,min(157,u))/256,max(1,min(93,3+(row-57)*.88))/256
        n=unit(cross(sub(m.vertices[face[1]],m.vertices[face[0]]),sub(m.vertices[face[2]],m.vertices[face[0]])))
        a=x if abs(n[2])>=abs(n[0]) else z
        if 'tail' in region:a=(abs(x)-24)*2.6;row=60+(row-141)*1.18
        return max(81,min(158,119+a*.84))/256,max(1,min(93,3+(row-60)*.96))/256
    face_front=max(648-m.vertices[i][1] for i in face)<155 and min(m.vertices[i][2] for i in face)>14
    if face_front:return (40+x)/256,(row-58.5)/256
    if mat=='Face and arms' and min(abs(m.vertices[i][0]) for i in face)>29 and all(162<648-m.vertices[i][1]<207 for i in face):
        def phase(i):
            a,b,c=m.vertices[i]
            return math.atan2(648-b-(183+.009*(abs(a)-75)),c-1.5)/math.tau%1
        phases=[phase(i) for i in face]
        turn=phase(k)
        if max(phases)-min(phases)>.5 and turn<.5:turn+=1
        return (418+(min(abs(x),207)-30)*.5)/512,(109+63*turn)/512
    if mat in ('Face and arms','Gloves and ties'):
        return (182+max(-20,min(20,z*.7)))/256,max(2,min(90,34+(row-184)*1.7))/256
    if min(648-m.vertices[i][1] for i in face)>=392:
        # One continuous cylinder per leg. Its rear seam has duplicate padding.
        def leg_phase(i):
            px,ph,pz=m.vertices[i]; y=648-ph
            cx=curve(y,[(392,33.5),(459,31.5),(528,30.1),(618,28.4),(648,29)])
            cz=curve(y,[(392,10),(459,12),(528,-5),(618,-6),(648,11)])
            return .5+math.atan2(abs(px)-cx,pz-cz)/math.tau
        phases=[leg_phase(i) for i in face]
        t=leg_phase(k)
        if max(phases)-min(phases)>.5 and t<.5:t+=1
        return (32+320*t)/512,curve(row,v_rows)/512
    back=sum(m.vertices[i][2] for i in face)/len(face)<5
    x=math.copysign(cup_u.get(bilateral(m.vertices[k]),abs(x)),x)
    return ((384 if back else 128)+x*1.69)/512,curve(row,v_rows)/512

def normals(m,positions,is_hair):
    sums=[[0.,0.,0.] for _ in positions];fn=[]
    for f in m.faces:
        rings=[positions[i] for i in f]
        cr=[cross(a,b) for a,b in edges(rings)];n=unit(tuple(map(sum,zip(*cr))));fn.append(n)
        for j,k in enumerate(f):
            p=rings[j];a=unit(sub(rings[j-1],p));b=unit(sub(rings[(j+1)%len(f)],p))
            angle=math.acos(max(-1,min(1,dot(a,b))))
            for d in range(3):sums[k][d]+=n[d]*angle
    smooth=[unit(v) for v in sums];out=[]
    for f,n in zip(m.faces,fn):
        facial=not is_hair and all(m.vertices[k][2]>14 and 648-m.vertices[k][1]<155 for k in f)
        vals=[]
        for k in f:
            proportion=.69 if is_hair else .89
            v=unit(tuple(a*(1-proportion)+b*proportion for a,b in zip(n,smooth[k])))
            if facial:v=unit((v[0]*.76,v[1]*.76,v[2]*.76+.24))
            vals.append(v)
        out.append(vals)
    return out

def write_asset(stem='female_body', models=None, position=base_pos, displacement=target_delta, map_uv=uvs, skip=(), texture='female_512.png'):
    ASSETS.mkdir(parents=True,exist_ok=True)
    if models is None:
        paint()
        from haircuts import haircut
        models=((body,'FemaleBody',False),(hair,'Hair',True),(hair2,'Hair2',True),(haircut(False),'Hair3',True),(haircut(True),'Hair4',True))
    blob=bytearray();views=[];access=[];objects=[]
    def buf(values,fmt,kind,component,target=None,bounds=False):
        blob.extend(bytes(-len(blob)%4));offset=len(blob);fmt='<'+fmt
        for v in values:blob.extend(struct.pack(fmt,*v))
        desc=dict(buffer=0,byteOffset=offset,byteLength=len(blob)-offset)
        if target:desc['target']=target
        views.append(desc);a=dict(bufferView=len(views)-1,componentType=component,count=len(values),type=kind)
        if bounds:
            decoded=list(struct.iter_unpack(fmt,bytes(blob[offset:])))
            a.update(min=list(map(min,zip(*decoded))),max=list(map(max,zip(*decoded))))
        access.append(a);return len(access)-1
    for m,nm,is_hair in models:
        names=['HeightPlus','HeightMinus','CapFit'] if is_hair else NAMES+MOTION+IDLE+list(thickness)+['UpperTorsoPlus','UpperTorsoMinus','ShoulderWidthPlus','ShoulderWidthMinus','CalvesPlus','CalvesMinus','LowerChin']
        names=[name for name in names if name not in skip]
        pos=[position(p,is_hair) for p in m.vertices];base_n=normals(m,pos,is_hair)
        keys=[];indices=[];uv=[];nn=[];lookup={}
        for fi,(f,mat,reg) in enumerate(zip(m.faces,m.materials,m.surface)):
            local={}
            for q,k in enumerate(f):
                t=map_uv(m,f,mat,reg,k,is_hair);n=base_n[fi][q]
                # Face corners also carry their own smooth/facet mix.
                key=(k,t,fi)
                if key not in lookup:
                    lookup[key]=len(keys);keys.append((k,fi,q));uv.append(t);nn.append(n)
                local[k]=lookup[key]
            indices.extend((local[k],) for tri in m.tris(f) for k in tri)
        at=dict(POSITION=buf([pos[k] for k,_,_ in keys],'3f','VEC3',5126,34962,True),
                NORMAL=buf(nn,'3f','VEC3',5126,34962),TEXCOORD_0=buf(uv,'2f','VEC2',5126,34962))
        if not is_hair:
            # Store stature and leg-ratio displacement per vertex in metres.
            # The garment trim uses the fitted surface in a common reference size.
            fit=[(displacement(m.vertices[k],'HeightPlus',False)[1]/.22,
                  displacement(m.vertices[k],'LegRatioPlus',False)[1]) for k,_,_ in keys]
            at['COLOR_0']=buf([(min(1,abs(m.vertices[k][0])/288),(648-m.vertices[k][1])/700,1.0 if m.vertices[k] in arm_vertices else 0.0,1.0) for k,_,_ in keys],'4f','VEC4',5126,34962)
            at['TEXCOORD_1']=buf(fit,'2f','VEC2',5126,34962)
        pr=dict(attributes=at,indices=buf(indices,'H','SCALAR',5123,34963),material=0,targets=[])
        for name in names:
            delta=[displacement(p,name,is_hair) for p in m.vertices]
            ps=[tuple(a+b for a,b in zip(v,d)) for v,d in zip(pos,delta)]
            ns=normals(m,ps,is_hair)
            ds=[delta[k] for k,_,_ in keys];dn=[sub(ns[f][q],base_n[f][q]) for _,f,q in keys]
            pr['targets'].append(dict(POSITION=buf(ds,'3f','VEC3',5126,34962,True),
                                      NORMAL=buf(dn,'3f','VEC3',5126,34962)))
        objects.append(dict(name=nm,primitives=[pr],weights=[0]*len(names),extras=dict(targetNames=names)))
    blob.extend(bytes(-len(blob)%4))
    # Invalidate imported geometry even for UV-only edits in the sidecar.
    g=dict(asset=dict(version='2.0',generator='Body Studio',extras={'buffer_crc':hex(zlib.crc32(blob))}),scene=0,scenes=[dict(nodes=list(range(len(objects))))],
           nodes=[dict(name=o['name'],mesh=i) for i,o in enumerate(objects)],meshes=objects,
           buffers=[dict(uri=stem+'.bin',byteLength=len(blob))],bufferViews=views,accessors=access,
           images=[dict(uri=texture)],samplers=[dict(magFilter=9728,minFilter=9728,wrapS=33071,wrapT=33071)],
           textures=[dict(source=0,sampler=0)],materials=[dict(name='Athletic base',pbrMetallicRoughness=dict(
           baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.94))])
    (ASSETS/(stem+'.bin')).write_bytes(blob)
    (ASSETS/(stem+'.gltf')).write_text(json.dumps(g,separators=(',',':')))
    print('Triangles',sum(len(f)-2 for m in (body,hair) for f in m.faces),'Registered width/depth increments',
          [round(n,2) for n in (cup_width,cup_depth,hip_width,seat_depth,thigh_width)])

if __name__=='__main__':write_asset()
