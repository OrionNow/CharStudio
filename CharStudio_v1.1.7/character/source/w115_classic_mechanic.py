"""Fit reference-guided Mechanic coveralls, tank and work boots to 1.1.5."""
import sys
import numpy as np
from PIL import Image,ImageDraw
import w115_casual_maid as c
from w115_fidelity_casual import attach_patch
from garments import clip
RAW,BODY,TRI,ROWS,KEYS,DELTA=c.RAW,c.BODY,c.TRI,c.ROWS,c.KEYS,c.DELTA
ramp=c.ramp
B='w115_classic_mechanic_'

# Beige canvas palette doubles as sprite-sheet swatches. Highlight and fold
# breakup is drawn in UV space rather than increasing body polygon count.
sw={'canvas':'#aaa097','shade':'#746f68','mid':'#958a80','light':'#c4b7a7','char':'#353239',
    'char_l':'#4b474c','char_d':'#25232a','ochre':'#c3a05d','ochre_d':'#856b42',
    'ochre_l':'#ddba78','metal':'#beb1a1','seam':'#6f655b'}
def solid(k):return c.solid(k)
def atlas(stem):
    boot=stem.endswith('boots')
    im=Image.new('RGB',(512,512),sw['char' if boot else 'canvas']);d=ImageDraw.Draw(im)
    for j,k in enumerate(sw):
        x,y=384+32*(j%4),256+64*(j//4);d.rectangle((x,y,x+31,y+63),fill=sw[k])
    def chart(n):
        bx,by=c.PANELS[n]
        def poly(pts,k):d.polygon([(bx*2+x,by*2+y) for x,y in pts], fill=sw.get(k,k))
        def line(pts,k,w=1):d.line([(bx*2+x,by*2+y) for x,y in pts], fill=sw.get(k,k),width=w)
        def rect(box,k):
            x,y,a,b=box;poly([(x,y),(a,y),(a,b),(x,b)],k)
        return poly,line,rect
    if boot:
        p,l,r=chart(0)
        p([(18,35),(109,41),(93,194),(25,189)],'char_l')
        l([(20,58),(26,77),(30,186),(44,219)],'char_d',4)
        l([(108,60),(100,86),(95,188),(84,218)],'char_d',4)
        for y in (78,97,116,135,154):
            r((33,y-1,37,y+2),'metal');r((91,y,95,y+3),'metal')
            l([(36,y),(63,y+3),(94,y+1)],'#8d8380',3)
            l([(35,y+11),(64,y+3),(93,y+13)],'#6a6060',2)
        p([(18,185),(108,182),(123,214),(112,233),(21,237),(7,210)],'ochre')
        l([(10,210),(22,189),(103,188),(118,209)],'ochre_l',3)
        p,l,r=chart(1)
        r((0,10,127,46),'char_l');r((0,10,127,15),'char_d')
        p([(0,116),(43,106),(66,142),(64,166),(0,198)],'char_d')
        l([(0,116),(43,106),(66,142),(64,166),(0,198)],'char_l',3)
        l([(77,45),(77,202)],'char_l',4);l([(83,52),(83,201)],'char_d',2)
        p([(55,63),(98,64),(97,91),(54,91)],'ochre_d')
        l([(55,65),(96,65),(96,88),(55,88),(55,65)],'ochre',2)
        return im
    for i in (0,1):
        p,l,r=chart(i)
        p([(0,20),(32,50),(30,112),(47,161),(43,188),(10,246),(0,242)],'mid')
        p([(127,19),(101,38),(110,98),(90,159),(88,200),(117,243),(127,241)],'mid')
        p([(0,108),(31,102),(41,146),(15,133),(0,137)],'light')
        p([(126,148),(94,164),(84,193),(111,171),(127,168)],'shade')
        l([(16,180),(41,196),(33,217)],'shade',2);l([(15,182),(38,197)],'light',3)
        if i==0:
            l([(63,150),(63,194),(65,231)],'shade',3);l([(67,158),(67,196),(70,224)],'light',2)
            p([(21,105),(42,104),(43,145),(20,146)],'ochre_d')
            p([(23,109),(39,108),(40,141),(23,142)],'ochre')
            l([(24,117),(38,117)],'ochre_l',2)
        else:
            l([(8,70),(31,84),(68,87),(92,84),(118,68)],'shade',3)
            l([(8,74),(34,87),(69,90),(95,87),(118,72)],'light',2)
            l([(63,91),(64,201),(62,243)],'mid',2)
    p,l,r=chart(2)
    # Dress-cut asymmetric jacket opening edges remap to this sleeve chart.
    p([(0,0),(28,25),(45,104),(48,188),(0,213)],'mid')
    p([(127,0),(99,18),(82,119),(108,188),(127,188)],'shade')
    p([(14,137),(70,153),(106,140),(87,181),(26,177)],'light')
    r((0,201,127,255),'shade');r((0,208,127,247),'mid')
    l([(0,217),(40,212),(85,216),(127,211)],'light',3)
    l([(0,246),(40,243),(85,245),(127,242)],'light',1)
    for i in (3,4):
        p,l,r=chart(i)
        # Subtle uninterrupted swatches for deep geometry folds; the
        # knee and ankle creases need long triangular facets.
        p([(0,0),(14,0),(23,73),(17,107),(44,138),(16,169),(21,224),(26,256),(0,256)],'mid')
        p([(127,0),(106,0),(102,68),(109,101),(77,116),(92,145),(127,159)],'mid')
        p([(2,124),(41,114),(84,114),(105,122),(67,114),(32,131)],'light')
        p([(0,148),(52,129),(67,136),(19,158),(0,159)],'#948c81')
        p([(17,169),(55,161),(89,176),(55,171),(34,180)],'#b9afa4')
        p([(127,201),(86,191),(60,197),(77,209),(127,209)],'#90877c')
        p([(0,225),(45,211),(88,220),(127,215),(127,228),(86,235),(26,230)],'light')
        p([(0,232),(48,227),(84,235),(127,231),(127,241),(36,237)],'mid')
        for x in (13,114):
            l([(x,0),(x,62),(x-3,123),(x+2,189),(x,227)],'seam',1)
        l([(0,250),(127,250)],'shade',3);l([(0,247),(127,247)],'light',1)
        if i==4:
            l([(27,29),(45,17),(91,30)],'shade',3)
            l([(29,31),(48,21),(89,32)],'light',2)
    p,l,r=chart(5)
    r((0,0,127,255),'char')
    p([(0,12),(25,37),(36,112),(19,188),(34,256),(0,256)],'char_d')
    p([(127,14),(102,33),(88,100),(101,139),(90,204),(127,256)],'#413c41')
    l([(7,33),(30,42),(57,43),(96,36),(127,20)],'#575158',3)
    l([(12,110),(39,130),(76,122),(98,126)],'char_l',4)
    l([(30,168),(68,159),(98,170)],'char_d',5)
    p,l,r=chart(6)
    # Raised pockets and pouches use solids for depth and this patch chart.
    r((0,0,127,255),'ochre_d');r((5,5,122,245),'ochre')
    l([(13,18),(17,230),(109,224),(112,17)],'ochre_l',3)
    p([(4,3),(122,5),(115,66),(23,77),(8,63)],'#cfad70')
    l([(4,66),(24,77),(113,68),(121,54)],'ochre_d',4)
    l([(12,59),(28,67),(101,61),(117,47)],'ochre_l',2)
    return im

def rule(which,x,h,z):
    ax=abs(x);r=648-h
    face=ramp(-10,15,z)
    # The left collar remains near the neck; the right rolls off the arm.
    if which=='tank':
        neck=156+(35+5*face)*(1-ramp(13,27,ax))
        return [r-neck,315-r,35-ax]
    if which=='torso':
        opening=155+face*(104*(1-ramp(1,30,ax)))
        opening+=((49 if x>0 else 0)*ramp(20,42,ax)*(1-ramp(53,82,ax)))
        return [r-opening,329-r,113-ax]
    if which=='legs':return [r-305,612-r]
    if which=='cuffs':return [ax-83,117-ax,r-(158+(26 if x>0 else 0))]
    if which=='gloves':return [ax-203,245-ax]
    raise KeyError(which)

def shell(mesh,which):
    x,h,z=RAW.T;ax=abs(x);R=ROWS
    pad=np.full(len(x),{'tank':.009,'torso':.019,'legs':.019,'cuffs':.025,'gloves':.009}[which])
    ease=np.zeros_like(BODY)
    if which=='torso':
        ease[:,2]=(.010*(1-ramp(8,37,ax))*ramp(193,208,R)*ramp(1,18,z)+.021*ramp(43,76,ax)*(1-ramp(95,118,ax))*np.clip(z/8,-1,1))
        ease[:,1]=-.009*ramp(69,85,ax)
    if which=='cuffs':ease[:,2]=.010*np.clip(z/8,-1,1)
    if which=='legs':
        # Straight-cut work trousers: retain the waist/hip fit and cuff
        # break, but remove the ballooning through the thighs and calves.
        # Maintain positive, morph-normalled clearance around the body.
        C=np.interp(R,[300,352,407,460,525,574,612],[29,33,33,31,31,28,29])
        pad-=.004*ramp(348,444,R)*(1-ramp(582,612,R))
        vol=np.interp(R,[303,352,375,410,450,470,493,526,552,578,598,612],[.007,.012,.013,.013,.009,.013,.009,.014,.013,.011,.011,.006])
        rise=ramp(348,379,R)
        ease[:,0]=np.sign(x)*np.clip((ax-C)/12,-.64,1)*vol*rise
        zc=np.interp(R,[349,420,456,533,580],[6,13,12,0,-6])
        ease[:,2]=np.clip((z-zc)/19,-1,1)*vol*(.35+.65*rise)
        # Subtle back-of-knee slack from the non-cylindrical back shell.
        ease[:,2]-=.0045*ramp(410,449,R)*(1-ramp(449,495,R))*(1-ramp(-10,2,z))
    p0=BODY+c.BN*pad[:,None]+ease
    targets=np.stack([BODY+DELTA[k]+c.smooth_normals(BODY+DELTA[k],TRI)*pad[:,None]+ease-p0 for k in KEYS],axis=1)
    for ids in TRI:
        q=RAW[ids];ax0=abs(q[:,0]).mean()
        if which in ('cuffs','gloves') and np.max(abs(q[:,0]))<70:continue
        if which in ('tank','torso') and (648-q[:,1]).max()<143:continue
        cuts=np.array([rule(which,*a) for a in q])
        poly=[(1.,0.,0.),(0.,1.,0.),(0.,0.,1.)]
        for j in range(cuts.shape[1]):poly=clip(poly,lambda w:float(np.dot(w,cuts[:,j])))
        if len(poly)<3:continue
        mix=np.array(poly);pts=mix@p0[ids];raw=mix@q;x,h,z=raw.T;rr=648-h
        front=q[:,2].mean()>=2
        if which=='tank': uv=[c.panel_uv(5,u,v) for u,v in zip(.5+x/70,(rr-152)/155)]
        elif which=='gloves':
            uv=[solid('char_l' if ax0<224 else 'char_d')]*len(x)
        elif which=='cuffs' or (which=='torso' and ax0>67):
            uv=[c.panel_uv(2,u,v) for u,v in zip((z+17)/33,(abs(x)-65)/52)]
        elif which=='torso':
            uv=[c.panel_uv(0 if front else 1,u,v) for u,v in zip(.5+x/95,(rr-156)/171)]
        else:
            xx=np.where(rr<350,x/2.1,np.abs(x)-33)
            uv=[c.panel_uv(3 if front else 4,u,v) for u,v in zip(.5+xx/64,(rr-304)/310)]
        mesh.patch(pts,uv,[(0,j,j+1) for j in range(1,len(pts)-1)],np.einsum('ij,jkl->ikl',mix,targets[ids]))

def snap(mesh,p,depth=1):
    """Inherit all morphs directly from the fabric underneath."""
    if depth==1:return attach_patch(mesh,p)
    # Project onto the rear-facing triangles by inverting the sample depth.
    shadow=c.Garment(); shadow.p=np.array(mesh.p)*[1,1,-1];shadow.faces=mesh.faces;shadow.ds=np.array(mesh.ds)*[1,1,-1]
    a,b=attach_patch(shadow,p)
    return a*[1,1,-1],b*[1,1,-1]

def patch_panel(dest,cloth,outline,swatches=None,depth=1):
    # A 4x4 pinned patch follows compound cloth curvature rather than cutting
    # through the underlying thigh or chest at slider extremes.
    corners=np.array(outline)
    points=[]
    for i in range(4):
        v=i/3
        for j in range(4):
            u=j/3
            pts=(1-v)*((1-u)*corners[0]+u*corners[1])+v*((1-u)*corners[3]+u*corners[2])
            pts[2]+=.003*(1-abs(2*u-1))*(1-abs(2*v-1));points.append(pts)
    pp,dd=snap(cloth,points,depth)
    for i in range(3):
        for j in range(3):
            a=i*4+j
            ids=[a,a+1,a+5,a+4]
            if swatches:
                uv=[solid(swatches[i])] * 4
            else: uv=[c.panel_uv(6,(k%4)/3,(k//4)/3) for k in ids]
            faces=[(0,1,2),(0,2,3)]
            if depth<0:faces=[(0,2,1),(0,3,2)]
            dest.patch(pp[ids],uv,faces,dd[ids])

def decorations(dest,cloth):
    # Contrasting canvas rolled lapels frame the open suit over the tank.
    for levels in (
      [(-.066,1.386,-.042),(-.101,1.355,-.056),(-.104,1.324,-.043),(-.071,1.234,-.025),(-.052,1.165,-.011)],
      [(.090,1.320,.073),(.090,1.274,.063),(.090,1.253,.045),(.066,1.206,.030),(.047,1.163,.012)]):
        pp,dd=snap(cloth,[(x,y,.012 if i else .005) for X,y,E in levels for i,x in enumerate((X,E))])
        for i in range(len(levels)-1):
            ids=[2*i,2*i+1,2*i+3,2*i+2]
            dest.patch(pp[ids], [solid(('light','canvas','mid','canvas')[i])]*4,[(0,1,2),(0,2,3)],dd[ids])

    # Waist tie is two flattening fabric ends knotted above layered folds.
    p=[(-.112,1.026,.006),(-.056,1.045,.017),(-.010,1.055,.027),(.021,1.049,.023),(.107,1.021,.006),
       (-.092,.987,.010),(-.029,1.010,.017),(.028,1.010,.015),(.084,.982,.009),
       (-.053,.899,.008),(-.015,.894,.017),(.039,.917,.009),(-.004,.985,.029)]
    t=[(0,1,5),(1,6,5),(1,2,6),(2,3,7),(2,7,6),(3,4,8),(3,8,7),(6,7,12),
       (6,12,9),(12,10,9),(12,7,11),(12,11,10)]
    pp,dd=snap(cloth,[(x,y,z+.012) for x,y,z in p])
    for tri,k in zip(t,['mid','light','canvas','light','shade','canvas','shade','light','mid','light','shade','canvas']):
        ids=list(tri);dest.patch(pp[ids],[solid(k)]*3,[(0,1,2)],dd[ids])
    pp,dd=snap(cloth,[(-.022,1.045,.032),(.015,1.049,.025),(.024,1.020,.029),
        (.008,.991,.032),(-.025,1.013,.035),(-.014,1.025,.044)])
    for k,ids in zip(('canvas','mid','light','canvas','shade'),((0,1,5),(5,1,2),(5,2,3),(5,3,4),(0,5,4))):
        ids=list(ids);dest.patch(pp[ids],[solid(k)]*3,[(0,1,2)],dd[ids])
    # Webbing suspends the thigh holster from the tied-waist seam.
    holster=[(.101,1.011,.008),(.129,1.006,.010),(.135,.902,.010),(.112,.898,.008)]
    patch_panel(dest,cloth,holster,('char_d','char_l','char'))
    # Dark thigh belt and tool pouch, yellow opposing field pocket and knee patch.
    for points,t,colors in [
     ([(-.152,.907,.005),(-.076,.912,.004),(-.070,.888,.005),(-.150,.880,.005)],[(0,1,2),(0,2,3)],['char','char_d']),
     ([(-.158,.957,.003),(-.097,.958,.005),(-.087,.935,.019),(-.078,.810,.018),(-.152,.807,.020),(-.163,.827,.012),(-.154,.930,.026),(-.092,.927,.019)],[(0,1,6),(6,1,7),(0,6,5),(6,4,5),(6,7,4),(4,7,3),(7,2,3)],['char_l','char','char_d','char_d','char','char_l','char_d']),
     ([(.090,.932,.012),(.158,.922,.010),(.157,.814,.010),(.094,.805,.011)],[(0,1,2),(0,2,3)],[((0,0),(1,0),(1,1)),((0,0),(1,1),(0,1))]),
     ([(-.129,.526,.008),(-.069,.538,.008),(-.059,.477,.009),(-.127,.459,.009)],[(0,1,2),(0,2,3)],[((0,0),(1,0),(1,1)),((0,0),(1,1),(0,1))])]:
        points=[(-x,y,z) for x,y,z in points]
        if not isinstance(colors[0],str):
            patch_panel(dest,cloth,points)
            continue
        pp,dd=snap(cloth,[(x,y,max(z,.016)) for x,y,z in points])
        for tri,k in zip(t,colors):
            ids=list(tri);uv=[solid(k)]*3 if isinstance(k,str) else [c.panel_uv(6,*v) for v in k]
            dest.patch(pp[ids],uv,[(0,1,2)],dd[ids])
    # Tiny pocket fastener and rear utility pocket stapled in mesh space.
    for center in [(.123,.929),(.118,.905)]:
        x,y=center
        pp,dd=snap(cloth,[(x-.005,y,.029),(x,y+.004,.029),(x+.005,y,.029),(x,y-.004,.029)])
        dest.patch(pp,[solid('metal')]*4,[(0,1,2),(0,2,3)],dd)
    rear=[(.046,.983,.003),(.157,.973,.003),(.145,.873,.006),(.114,.861,.008),(.050,.875,.005),(.049,.951,.011),(.154,.947,.011)]
    pp,dd=snap(cloth,rear,-1)
    for tri,k in zip([(0,1,5),(5,1,6),(5,6,3),(5,3,4),(6,2,3)],['light','mid','canvas','mid','shade']):
        ids=list(tri);dest.patch(pp[ids],[solid(k)]*3,[(0,2,1)],dd[ids])

def boots(mesh):
    # Fully closed workboot soles, shank, toe bumper and raised ankle cuff.
    sole=np.array([[-.029,-.093],[.028,-.093],[.048,-.061],[.056,.050],[.041,.126],[.027,.154],[-.037,.166],[-.061,.135],[-.065,.056],[-.051,-.047]])
    instep=np.array([[-.028,-.084],[.026,-.082],[.042,-.053],[.048,.047],[.033,.113],[.024,.138],[-.033,.150],[-.054,.127],[-.055,.050],[-.04,-.047]])
    ankle=np.array([[-.028,-.071],[.028,-.069],[.039,-.045],[.044,.010],[.033,.044],[.020,.052],[-.022,.053],[-.041,.037],[-.045,.008],[-.039,-.042]])
    for s in (-1,1):
        rings=[(sole*.973,.004),(sole,.012),(sole,.030),(instep,.046),(ankle*1.02,.093),(ankle*.98,.133),(ankle*1.08,.168),(ankle*1.09,.184),(ankle*.87,.181)]
        pts=np.array([(s*(.087+x),y,z) for X,y in rings for x,z in X])
        n=len(sole);D=c.sync(pts,'shoe')
        for i,P in enumerate(pts):
            if P[1]<.13: continue
            cand=np.flatnonzero((BODY[:,0]*s>0)&(ROWS>569)&(ROWS<611))
            ds=np.linalg.norm(P-BODY[cand],axis=1); ix=np.argsort(ds)[:4]; w=1/np.maximum(ds[ix],.004)**3;w/=sum(w)
            for k in ('LegRatioPlus','LegRatioMinus','CalvesPlus','CalvesMinus'):D[i,KEYS.index(k)]=w@DELTA[k][cand[ix]]
        for i in range(len(rings)-1):
            for j in range(n):
                ids=[i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j];p=pts[ids]
                if i<2:uv=[solid('char_d' if i==0 or not j%2 else 'char_l')]*4
                elif i==2 and j in (4,5,6):uv=[solid('ochre_d')]*4
                elif i==3 and j in (4,5,6):uv=[solid('ochre')]*4
                elif i>=7:uv=[solid('char_d')]*4
                elif j in (3,4,5,6,7):
                    uv=[c.panel_uv(0,(x*s-.087)/.128+.5, (.177-y)/.166 if y>.086 else .52+z*.60+(0 if i>3 else .12)) for x,y,z in p]
                else:uv=[c.panel_uv(1,u,(.191-y)/.182) for u,y in zip([j/n,(j+1)/n,(j+1)/n,j/n],p[:,1])]
                mesh.patch(p,uv,[(0,1,3),(1,2,3)] if s<0 else [(0,3,1),(1,3,2)],D[ids])
        mesh.patch(pts[:n],[solid('char_d')]*n,[(0,j+1,j) if s<0 else (0,j,j+1) for j in range(1,n-1)],D[:n])

def main():
    c.SWATCH=list(sw)
    c.texture=atlas
    outfit=c.Garment()
    for part in ('tank','torso','cuffs','legs','gloves'):shell(outfit,part)
    front=c.Garment()
    decorations(front,outfit)
    outfit.patch(front.p,front.uv,front.faces,front.ds)
    outfit.emit(B+'coveralls')
    if '--coveralls-only' not in sys.argv:
        shoes=c.Garment();boots(shoes);shoes.emit(B+'boots')

if __name__=='__main__':main()
