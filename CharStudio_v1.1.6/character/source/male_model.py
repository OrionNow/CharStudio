"""Male base and service uniform in the shared reference coordinates."""
import math,struct,zlib
import make_body as m
from model import Mesh
from cloth_texture import fold,bell,pocket

def position(p,hair):
    ox,h,depth=p
    row=648-h
    x,y,z=(p if hair else tuple(v/m.S for v in m.base_pos(p,False)))
    if hair:
        # Fit the fringe over the forehead and taper the rear locks into the nape.
        depth_scale=.98 if z>=0 else m.curve(row,[(52,.96),(79,.89),(110,.84),(137,.79)])
        return (x*.91*m.S,(498+(y-498)*.91)*m.S,(z*depth_scale-.6)*m.S)
    if row<150:
        jaw=m.ramp(row,116,144)
        return (x*(.91+.11*jaw)*m.S,(498+(y-498)*.91)*m.S,(z*(1.12 if z>=0 else 1.23)+2*jaw-1)*m.S)
    arm=(p in m.arm_vertices or abs(ox)>65) and abs(ox)>30 and 154<row<210
    if arm:
        x+=math.copysign(13*m.ramp(abs(ox),28,58),ox)
    elif 181<row<310:
        # Reconstruct each chest ring around a single rib cage. The side
        # contour tapers continuously through the pectorals and obliques.
        original_width=m.curve(row,[(182,40),(205,38),(225,42),(240,39),(246,30),(264,28),(289,40),(306,48)])
        original_front=m.curve(row,[(182,33),(205,49),(225,58),(241,46),(246,34),(264,33),(289,36),(306,38)])
        angle=math.atan2(ox/original_width,(depth-7)/(original_front-7 if depth>7 else 25))
        width=m.curve(row,[(182,52),(205,55),(224,52),(245,46),(264,42),(289,40),(310,43)])
        radius=m.curve(row,[(182,24),(205,29),(224,29),(245,26),(264,24),(290,24),(310,27)])
        blend=m.ramp(row,181,204)*(1-m.ramp(row,289,310))
        x=x*m.curve(row,[(182,1.22),(289,1.0),(310,.92)])*(1-blend)+width*math.sin(angle)*blend
        z=z*(1-blend)+(4+radius*math.cos(angle))*blend
    else:
        x*=m.curve(row,[(150,1.12),(177,1.32),(182,1.22),(305,.92),(326,.91),(360,.85),(398,.94),(465,.95),(510,1.05),(600,1)])
    return (x*m.S,y*m.S,z*m.S)

def displacement(p,key,hair):
    if hair and key=='CapFit':
        x,y,z=position(p,True)
        tuck=1-m.ramp(648-p[1],87,112)
        return (-.16*x*tuck,-max(0,y-(648-75)*m.S)*.91,-.14*z*tuck)
    if key in m.MOTION or key.startswith('Bust'):return (0,0,0)
    x,h,z=p
    row=648-h
    if not hair and key.startswith('UpperTorso'):
        gain=1 if key.endswith('Plus') else -1
        band=m.curve(row,[(150,0),(174,.8),(203,1),(231,.92),(264,.38),(290,0)])
        lateral=math.copysign(13,x) if abs(x)>52 and 154<row<210 else position(p,False)[0]/m.S*.28*band
        return (gain*lateral*m.S,0,gain*(z-5)*.16*band*m.S if abs(x)<50 else 0)
    if not hair and key=='LowerChin':
        weight=m.ramp(row,115,136)*(1-m.ramp(row,147,154))
        return (x*.22*weight*m.S,-4*weight*m.S,2*weight*m.S)
    if not hair and key.startswith('ShoulderWidth') and abs(x)>65 and 154<row<210:
        return (math.copysign(18.15*m.S,x)*(1 if key.endswith('Plus') else -1),0,0)
    d=m.target_delta(p,key,hair)
    strength=2.4 if key.endswith(('ThicknessPlus','ThicknessMinus')) else 1.65 if key.startswith(('Calves','Thighs','ShoulderWidth')) else 1
    return tuple(v*strength for v in d)
neutral_body=[position(p,False) for p in m.body.vertices]

def short_hair(swept=False):
    mesh=Mesh('Tousled crop')
    rings=[]
    for level,(w,d,y) in enumerate([(13,16,53),(35,37,60),(43,45,79),(39,40,102)]):
        ring=[]
        for i in range(16):
            t=math.tau*i/16
            front=max(0,math.cos(t))
            row=y+(14*(1-front)+[3,-8,5,-3][i%4] if level==3 else 2*math.sin(3*t))
            if swept and level==3:row+=9*math.sin(t)+5*(1-front)
            ring.append(mesh.vertex(w*math.sin(t)+(2 if level<2 else 0),row,d*math.cos(t)-3))
        rings.append(ring)
    mesh.face(*rings[0])
    for a,b in zip(rings,rings[1:]):mesh.strip(a,b,True)
    mesh.face(*reversed(rings[-1]))
    mesh.orient()

    # Overlapping, tapered locks break the fringe and side silhouette.
    for i in range(14):
        t=math.tau*i/14
        lock=Mesh("Lock")
        def pt(angle,w,d,row):
            return lock.vertex(w*math.sin(angle),row,d*math.cos(angle)-3)
        f=max(0,math.cos(t))
        top=pt(t-.23,33,35,62+i%5) if not swept and i%2==0 else pt(t-.1,36,39,66+i%3)
        left=pt(t-.26,43,45,85)
        right=pt(t+.22,42,45,81+i%4)
        ridge=pt(t,46 if swept else 49,48,88)
        if swept:
            tip=pt(t+.38,43+i%3,47,119+13*math.sin(t)-9*f)
        else:
            tip=pt(t-.21,45+(i%3)*3,48,105-6*f+[5,-7,3][i%3])


        for tri in [(top,left,ridge),(top,ridge,right),(left,tip,ridge),(ridge,tip,right),(top,right,tip),(top,tip,left)]:lock.face(*tri)
        lock.orient()
        ids=[mesh.vertex(x,648-h,z) for x,h,z in lock.vertices]
        for face in lock.faces:mesh.face(*(ids[i] for i in face))
    return mesh

def read_pixels(name):
    data=(m.ASSETS/name).read_bytes();pos=8;parts=[]
    while pos<len(data):
        n,tag=struct.unpack_from('>I4s',data,pos)
        if tag==b'IDAT':parts.append(data[pos+8:pos+8+n])
        pos+=n+12
    raw=zlib.decompress(b''.join(parts))
    return bytearray(b''.join(raw[i+1:i+2049] for i in range(0,len(raw),2049)))

def paint():
    atlas=read_pixels('female_512.png');mask=read_pixels('regions.png')
    for iy in range(192,431):
        row=m.curve(iy+.5,m.row_at_v)
        for ix in range(512):
            n=4*(iy*512+ix);front=ix<256;a=abs((ix%256-128)/1.69)
            tone=1.8*math.cos(a*.12)
            if front:
                tone-=23*bell((row-229+.014*(a-19)**2)/3.2)*bell((a-19)/18)
                tone-=8*bell((row-278)/2.5)*bell(a/2.8)
                tone-=4*bell(a/2.2)*bell((row-252)/32)
                tone-=6*bell((row-179+.37*a)/2.4)*bell((a-16)/10)
                for level in (248,263):tone-=8*bell((row-level-.014*a*a)/2.8)*bell((a-9)/8)
            else:tone-=8*bell((a-17-.23*(row-207))/4)*bell((row-205)/16)
            base=(235,207,185);cloth=m.ramp(row,303+.025*a,305+.025*a)*(1-m.ramp(row,382-.065*a,384-.065*a))
            fabric=5*math.cos((a-25)*.09)-12*bell((row-308)/3)-7*bell((row-380+.065*a)/2)
            fabric-=8*bell((a-44+.13*(row-335))/1.5)
            if front:fabric-=6*bell((row-348-.3*a)/3)*bell((a-18)/12)
            atlas[n:n+4]=bytes([round((c+tone)*(1-cloth)+(v+fabric)*cloth) for c,v in zip(base,(78,76,83))]+[255])
            mask[n:n+4]=bytes([round(255*(1-cloth)),0,0,255])
    m.write_png(m.ASSETS/'male_512.png',atlas);m.write_png(m.ASSETS/'male_regions.png',mask)
    for item in ('cadet_field','cadet_cargo'):
        pic=bytearray(512*512*4)
        for iy in range(512):
            y=iy+134
            for ix in range(512):
                x=ix%256-128;a=abs(x);front=ix<256
                base=(184,171,158);shade=4*math.cos(a*.11)
                if item=='cadet_field':
                    border=183+.32*a
                    on_yoke=y<border and a<66
                    if on_yoke or a>118:base=(125,68,70)
                    if (a<66 and abs(y-border)<1.3) or (65<a<66.5 and y<border) or 118<a<119.5:base=(196,158,99)
                    if front and a<2.3:base=(56,52,59)
                    if front and 12<x<30 and 188<y<193:base=(93,59,63)
                    if 275<y<287:
                        base=(61,58,60)
                        if front and a<8:base=(188,152,99) if a>5.6 or abs(y-281)>4 else (91,84,77)
                    if y>305:base=(70,63,67)
                    shade+=fold(a,y,25,264,18,.38,16)+fold(a,y,82,186,28,-.33,19)
                else:
                    shade-=9*bell((a-32+.025*(y-395))/1.2)
                    for cy,k in [(351,-.4),(449,.5),(475,-.66),(568,.42)]:shade+=fold(a,y,30,cy,19,k,19)
                    if y>530:base=(68,62,72)
                    if 529<y<536:base=(46,43,52)
                n=(iy*512+ix)*4;pic[n:n+4]=bytes([round(c+shade+math.sin(ix*2.2+iy*.32)) for c in base]+[255])
        m.write_png(m.ASSETS/(item+'_cloth.png'),pic)

if __name__=='__main__':
    m.write_asset('male_body',[(m.body,'MaleBody',False),(short_hair(),'Hair',True),(short_hair(True),'Hair2',True)],position,displacement,skip=m.MOTION+['BustPlus','BustMinus'],texture='male_512.png')
    paint()
    from cloth_texture import paint as paint_cloth
    for fabric in ("parade_pants","parade_boots"):paint_cloth(fabric)
    import garments
    for item in ('cadet_field','cadet_cargo','cadet_boots','cadet_fatigues','cadet_fatigues_pants','cadet_combat','cadet_officer','cadet_parade_pants'):garments.build(item)
