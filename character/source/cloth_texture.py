"""Paint the front and back garment panels in their reference-space UV coordinates."""
from math import sin, cos, exp, floor
from make_body import ASSETS, write_png

def bell(x):return exp(-min(x*x,60))
def fold(x,y,cx,cy,width,slope,depth):
    d=y-cy-slope*(x-cx)-.008*(x-cx)**2
    return bell((x-cx)/width)*(depth*.55*bell((d+3)/3.3)-depth*bell(d/3.0))

def pocket(x,y,cx,cy,w,h,palette):
    u,v=x-cx,y-cy
    if abs(u)>w or abs(v)>h:return None
    flap=-h+6+.22*(w-abs(u))
    value=5*cos(u/w*1.9)-7*abs(u/w)**3-8*bell((v-flap-2)/2)
    if v<=flap:value+=8
    if min(w-abs(u),h-abs(v))<1.3:value-=12
    if abs(u)<1.6 and abs(v-flap+2)<1.6:return (156,143,112)
    return tuple(c+value for c in palette)

def tint(color,amount):
    return tuple(c+amount for c in color)

def mechanic_trim(x,y,front,base,rgb):
    a=abs(x)
    # A broad turned facing tapers to the zipper stop at the waist.
    if front and 156<y<255:
        opening=abs(x-3)-max(0,24-(y-183)*.35)
        width=4+7*bell((y-192)/30)
        if 0<=opening<width:
            base=tint((177,164,145),8*cos(opening/width*2.7)-16*bell((opening-width+1)/1.2))
        if -35<x<-22 and 180<y<189:
            rim=min(x+35,-22-x,y-180,189-y)
            base=(121,100,74) if rim<1 else (197,158,92)
    if 98<a<112 and y<205:
        base=tint((147,136,122),8*cos((a-99)*.43)-11*bell((a-100)/1.4))
    # Two tapered belt ends, broad folds gathered into a small central knot.
    belt_y=280+.095*a
    if abs(y-belt_y)<6.8:
        base=tint((145,130,110),12*cos((y-belt_y)*.61+.10*x))
    if front:
        for direction,length,width in [(-1,29,7.5),(1,38,6.8)]:
            t=y-281
            center=direction*(4+.38*t)
            u=x-center
            if 0<t<length+.27*u and abs(u)<width-.065*t:
                base=tint((163,148,128),10*cos(u*.55)-13*bell((abs(u)-width+.065*t+1)/1.1))
        if (abs(x)/7.3)**1.5+(abs(y-281)/6.4)**1.5<1:
            base=tint((148,134,115),11*cos((x+.72*(y-281))*.48))
    if y>315 and y<594:
        side=abs(a-(50-.047*(y-350)))
        if side<1.9 and not rgb:base=tint(base,-15 if side<.95 else 5)
        if x>8 and abs(y-353-.08*x)<4.1 and not rgb:
            base=tint((66,62,57),5*cos(y*1.6))
    if front and rgb:
        cx,cy,w,h=(-35,359,13,21) if x<0 else ((35,504,11,13) if y>420 else (36,355,13,20))
        u,v=x-cx,y-cy
        if abs(abs(u)-(w-2))<.72 or abs(v-h+2)<.72:
            rgb=tint(rgb,18 if int(v+u)%4<2 else 2)
        rgb=tint(rgb,6*bell((u+3)/4)*bell((v-4)/14)-9*bell((u-w+4)/2)*bell(v/16))
    return base,rgb

def medic_trim(x,y,front,base,rgb):
    a=abs(x)
    # Piped shoulder yoke and separate tabs; the centre closure stays legible
    # across the light coat and disappears beneath the utility belt.
    yoke=184+.15*a if front else 189-.12*a
    base=tint(base,-10*bell((y-yoke)/1.15)+4*bell((y-yoke+2)/1.6))
    if 29<a<51 and y<173:
        base=(77,75,74) if y>170 or a>49 else (93,92,89)
        if (a-33)**2+(y-166)**2<3.8:base=(178,169,153)
    if front and a<2.9 and not 275<y<289:
        base=(116,111,103) if a>1.5 else ((155,149,135) if int(y)//2%2 else (91,89,85))
    if front and abs(x-1.2)<1.5 and 166<y<176:base=(173,165,147)
    if front and 15<x<29 and 188<y<193:
        base=(147,116,85) if y<191.6 else (108,94,83)
    if 275<y<289:
        base=tint(base,-12*bell((abs(y-282)-6)/.8)+4*cos(x*1.5))
        if a>12 and a<15:base=tint((100,94,83),6*cos(a*2))
        if front and a<8 and abs(y-282)<5.4:
            base=(185,174,151) if a>5.8 or abs(y-282)>3.3 else (66,62,58)
    if 80<x<105 and y<207:
        edge=min(x-80,105-x)
        if 1.6<edge<3.7:base=(173,165,151)
        if 3.7<edge<4.6 and int(y)%4<2:base=(230,221,205)
    if front and rgb:
        if x<0:
            if abs(x+31)<2.3 and 291<y<310:rgb=(92,88,77)
            if abs(x+31)<3.1 and abs(y-307)<2.1:rgb=(145,138,119)
        elif abs(x-29)<5.2 and abs(y-299)<4.6:
            rgb=(219,210,192)
            if abs(x-29)<1.2 or abs(y-299)<1.1:rgb=(150,66,67)
    if y>294:
        vent=abs(a-(21+.10*(y-305)))
        base=tint(base,-10*bell(vent/1.2)+4*bell((vent-2)/1.5))
    return base,rgb

def paint(style):
    pixels=bytearray(512*512*4)
    for iy in range(512):
        y=iy+134
        for ix in range(512):
            x=ix%256-128; a=abs(x);front=ix<256
            suit=style=='suit'
            base=(164,150,132) if suit else (205,195,183)
            # Side roll, shoulder yoke, compressed waist and sleeve folds.
            value=5*cos((x-12)*.082)-4*cos(y*.055+x*.046)
            value+=fold(a,y,30,247,22,-.36,18)+fold(a,y,28,269,19,.29,14)
            value+=fold(a,y,82,177,29,.14,13)+fold(a,y,83,192,24,-.24,19)
            value+=4*bell((a-19)/15)*bell((y-216)/18)
            if not front:value+=fold(a,y,24,210,22,-.45,15)
            seam=abs(a-(29+.045*(y-214)))
            value-=6*bell(seam/1.1)*bell((y-226)/50)
            rgb=None
            if style=='field':
                base=(109,111,81)
                if front:
                    strap=abs(a-(22+.055*(y-187)))
                    if strap<4.5 and y<281:base=(58,62,52)
                    if 244<y<252 and a<35:base=(67,72,59)
                    if a<1.6:base=(65,69,56)
                    rgb=pocket(x,y,-33,287,9,12,(58,59,60)) or pocket(x,y,32,287,9,12,(64,64,64))
                if 274<y<282:base=(53,56,49)
                if 61<a<79 and 172<y<190:base=(160,151,123)
                if a>120:base=(65,68,55)
                value+=fold(a,y,84,185,27,-.28,19)
            elif style=='cargo':
                base=(112,113,83)
                for cy,k in [(388,-.4),(449,.45),(470,-.56),(523,.47),(574,-.48),(592,.29)]:
                    value+=fold(a,y,32,cy,20,k,22)
                if front:
                    rgb=pocket(x,y,-42,375,12,20,(103,104,77)) or pocket(x,y,43,375,12,20,(108,110,82))
                    guard=((a-31)/12)**4+((y-468)/17)**4
                    if guard<1:base=(69,70,64);value+=9*(1-guard)
                if y>593:base=(80,82,64)
            elif style=='officer':
                base=(203,193,196)
                navy=(55,58,79);gold=(197,164,101)
                shoulder=186+.17*a
                if y<shoulder or a>111 and a<119:base=navy
                if abs(y-shoulder)<1.6 or 119<a<120.5:base=gold
                if front:
                    if a<1.5:base=gold
                    if 12<x<27 and 191<y<194:base=(145,69,66)
                    if y>303 and a>29+.25*(337-y):base=navy
                    if y>303 and abs(a-29-.25*(337-y))<1.2:base=gold
                    value+=fold(a,y,31,312,18,-.45,13)
                if 275<y<285:base=(78,71,72)
                if front and a<7 and 275<y<285:base=gold if a>5 or abs(y-280)>3 else navy
                if y>334:base=gold
            if style=='field':
                # Raised zipper tape and alternating teeth hold up at texel scale.
                if front:
                    if a<2.8:base=(57,60,53)
                    if a<1.4:base=(157,153,129) if (int(y)//2)%2 else (101,103,90)
                    if abs(x-1)<1.5 and 172<y<181:base=(187,180,153)
                rail=a-(22+.055*(y-187)) if front else a-(10+.15*abs(y-211))
                if abs(rail)<5.6 and y<282:
                    base=(54,58,48)
                    value+=10*cos(rail*.55)+7*bell((abs(rail)-4.2)/.72)*(1 if int(y)%4<2 else .25)
                    if abs(y-209)<4 and (abs(rail)>3.2 or abs(y-209)>2):base=(152,150,133)
                if 242<y<253 and a<38 or 273<y<286:
                    base=(59,62,56);value+=8*cos(y*1.6)+5*cos(x*.9)
                    if front and a<8 and y>273:
                        base=(169,165,147) if a>5.3 or abs(y-279.5)>3.3 else (63,66,60)
                if 60<a<80 and 171<y<192:
                    base=(151,150,140);value+=9*cos((a-70)*.28)
                    if min(a-60,80-a,y-171,192-y)<1.7:base=(91,93,85)
                    if abs(y-181-.23*(a-70))<1.4:base=(110,113,104)
                value-=9*bell((a-37)/1.15)*bell((y-252)/40)
                value+=fold(a,y,27,263,14,.58,18)
            if style=='cargo':
                if front:
                    g=((a-31)/12)**4+((y-468)/17)**4
                    if g<1:
                        base=(116,119,112) if g<.65 else (74,79,73)
                        value+=9*bell((a-29)/7)-10*bell((y-470-.23*(a-31))/1.9)
                value-=11*bell((a-45)/1.0)*bell((y-444)/95)
                value+=fold(a,y,21,456,10,.76,22)+fold(a,y,42,567,13,-.6,18)
            if style=='officer':
                # Bound yoke, gilt epaulettes, chest braid and a ribbon bar.
                yoke=186+.17*a
                value-=12*bell((y-yoke-2.8)/1.4)
                if 28<a<49 and y<174:
                    base=(178,145,91) if y<169 or a>46 else (81,78,89)
                if front:
                    if abs(a-2.2)<.85:base=(131,108,83)
                    if a<1.25:base=(218,182,114)
                    for row in (204,226,247,268):
                        rad=(x-5.5)**2+(y-row)**2
                        if rad<3.9:base=(222,191,129) if y<row+.4 else (137,112,74)
                    if 11<x<28 and 190<y<195:
                        base=[(162,71,74),(205,178,114),(93,123,139)][min(2,int((x-11)//6))]
                    if 12<a<30 and abs(y-201-.085*a)<1.3:base=(147,128,124)
                    if 297<y<334:
                        value-=10*bell((a-19-.14*(y-297))/1.5)
                if 274<y<286:
                    if a<7 and front:base=(200,171,114) if a>5 or abs(y-280)>3 else (72,64,65)
                    elif abs(y-280)>4:base=(109,94,94)
                if a>119 and y<210:
                    base=(211,201,194)
                    if a<120.6 or a>123.2:base=(187,156,98)
                value+=fold(a,y,26,261,16,.35,16)+fold(a,y,27,309,17,-.69,15)
            if suit:
                for cy,slope,depth in [(332,-.48,17),(378,.27,15),(450,-.53,20),(471,.32,28),(504,-.75,19),(562,.48,23),(585,-.24,22)]:
                    # Short folds gather against the inside knee and cuff.
                    offset=(2 if x>0 else -3)+(0 if front else 8)
                    value+=fold(a,y,32,cy+offset,19,slope,depth*1.35)
                if 375<y<600:
                    for cx,cy,width,slope,depth in [(43,393,12,-.68,18),(23,447,10,.8,22),
                            (40,466,13,-.55,25),(26,481,12,.55,21),(38,548,11,-.64,16),
                            (25,577,12,-.65,23),(35,590,10,.32,17)]:
                        value+=fold(a,y,cx,cy+offset,width,slope if front else -slope,depth)
                    value-=6*bell((a-(29+.13*(y-400)))/2.8)*bell((y-415)/22)
                if front and y<258:
                    lapel=abs(x-3)-(24-(y-183)*.35)
                    value+=13*bell((lapel-3.5)/3)-17*bell((lapel-8)/2.4)
                knee_bias=4.0 if x<0 else -2.0
                value-=9*bell((y-467-knee_bias+.62*(a-30))/9)*bell((a-34)/13)
                if 274<y<288 or y>594:
                    base=(128,115,99);value+=6*cos((y-277)*.65)
                if front:
                    rgb=pocket(x,y,-35,359,13,21,(163,126,64)) or pocket(x,y,36,355,13,20,(70,62,58)) or pocket(x,y,35,504,11,13,(168,132,71))
                    if 282<y<311 and abs(x-.30*(y-284))<6:
                        base=(151,136,116);value-=7
                    if -34<x<-22 and 186<y<192:base=(180,144,79)
            elif style=="coat":
                value+=fold(a,y,22,301,15,.48,13)+fold(a,y,33,353,15,-.45,13)
                if y>365:value-=9*bell((y-368)/1.3)
                if front:
                    # Two inset chest pockets with a raised lip and a soft shadow.
                    pocket_weight=bell((a-22)/10)
                    hem=196+.14*(a-20)
                    value+=pocket_weight*(7*bell((y-hem+2)/2)-16*bell((y-hem-2)/3))
                    value-=5*bell((a-32)/1.5)*bell((y-209)/12)
                    value+=5*bell((a-22)/10)*bell((y-207)/10)
                value-=8*bell((y-163)/1.8)
                if front and a<2:base=(117,107,99)
                if 275<y<289:
                    base=(82,74,68)
                    if front and a<7:base=(154,144,127) if a>5 or abs(y-282)>4 else (68,60,57)
                if front:
                    rgb=pocket(x,y,-31,306,11,16,(77,71,65)) or pocket(x,y,29,302,10,12,(166,152,135))
                    if 12<a<29 and abs(y-194-.12*a)<1.8:base=(141,128,116)
                if 80<x<105 and y<207:
                    base=(220,212,198)
                    if min(x-80,105-x)<2:base=(151,137,127)
                    if (abs(x-92)<3 and abs(y-184)<9) or (abs(x-92)<8 and abs(y-184)<3):base=(150,55,62)
            if suit:base,rgb=mechanic_trim(x,y,front,base,rgb)
            elif style=="coat":base,rgb=medic_trim(x,y,front,base,rgb)
            if style=='field':
                if y>=315:
                    rgb=None
                    base=(60,64,48) if y>320 else (86,90,67) if y>317 else (146,145,112)
                    value*=.28
                if front and y<178 and a<18:
                    lapel=abs(a-(177-y)*.45)
                    base=tint((95,98,72),11*cos(lapel*.27)-12*bell((lapel-5)/1.1))
            if style=='cargo' and 302<=y<315:
                base=(66,64,50)
                value=5*cos(x*.31)
                if abs(y-304)<1 or abs(y-313)<1:base=(100,99,79)
                if front and a<8:base=(141,137,115) if a>5.8 or abs(y-308)>3.2 else (56,57,49)
                if 21<a<25:base=(100,103,77)
            if style=='combat':
                u=a-29
                base=(56,56,62)
                value=7*cos(u*.16)-12*bell((abs(u)-10)/1.3)
                if y<552 or y>640:base=(37,37,41)
                if front and 556<y<606:
                    value+=7*bell((abs(u)-6)/1.2)-5*bell(u/4.0)
                value+=fold(u,y,0,608,15,.2,16)+fold(u,y,0,617,16,-.26,11)
                if y>628:value+=7*bell((y-631)/2.4)
            if style=='parade_pants':
                base=(63,64,83)
                value=.55*value+8*bell((a-30)/7)-8*bell((a-34)/1.3)
                if y<312:base=(56,51,60) if a>7 or not front else (164,144,103)
                value+=fold(a,y,32,465,16,.34,12)
            if style=='parade_boots':
                base=(183,177,180) if y<639 else (58,55,65)
                value=.6*value+7*cos(a*.18)-12*bell((a-39)/1.6)
                if y<551:base=(112,102,108) if y<549 else (194,163,104)
                value+=fold(a,y,32,611,16,.18,13)
            if style=='pumps':
                base=(57,51,60) if y<642 else (36,34,39)
                value*=.45
            if style=='lab':
                base=(198,188,196)
                seam=a-(16+.22*abs(y-268))
                value-=10*bell(seam/1.5)
                if front and y<227 and a<33:
                    edge=23+.10*(y-185) if y>183 else 29-.37*(183-y)
                    if a<edge:base=(225,213,218)
                    value-=22*bell((a-edge)/1.3)
                if front and 23<x<39 and 192<y<214:
                    base=(88,79,88) if x<25 or x>37 or y<195 or y>211 else (202,194,202)
                    if y<202 and (26<x<28 or 30<x<32 or 34<x<36):base=(63,59,69)
                if a>115:base=(178,167,178);value-=17*bell((a-116)/1.1)
                if y>295:value+=7*cos(a*.31)-7*bell((a-37)/2.5)
            if style=='dress':
                base=(70,62,72)
                value*=.68
                if front:
                    value-=9*bell((a-20-.065*(y-226))/1.2)
                    if a<1.4 and y<277:base=(49,43,53)
                belt=abs(y-274)<5 or abs(y-(292+.20*x))<4
                if belt:
                    base=(48,43,49)
                    if front and (a<6 and y<282 or 11<x<20 and y>282):
                        base=(154,146,151)
                if y>344:base=(53,46,57)
            grain=1.4*sin(ix*2.3+iy*.26)+1.1*cos(iy*1.5-ix*.46)
            n=4*(iy*512+ix)
            pixels[n:n+4]=bytes([max(0,min(255,round(c+grain+value*(.35 if rgb else 1)))) for c in (rgb or base)]+[255])
    write_png(ASSETS/(style+'_cloth.png'),pixels)

if __name__=='__main__':
    for key in ('suit','coat','field','cargo','officer','lab','dress','combat','pumps'):paint(key)
