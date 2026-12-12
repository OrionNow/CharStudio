"""Five compact hair silhouettes for the 1.1.5 wardrobe branch."""
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image
from build_layered_shag import Tresses, smoothed
from transplant_head import read,mesh,emit
from fit_wip_headgear import fade,fit_hair_cap,fit_hair_visor,front_depth

def cap(ob,style):
    # One continuous shell. Its lowest ring controls the silhouette;
    # asymmetry only occurs at the hairline, not a shifted head.
    specs={
        'shag':(.117,.129,1.696,1.402,1.444,1.586),
        'pony':(.111,.121,1.695,1.467,1.442,1.613),
        'maid':(.128,.134,1.695,1.422,1.414,1.578),
        'patrol':(.117,.128,1.693,1.414,1.414,1.621),
        'drill':(.112,.129,1.692,1.437,1.433,1.583)}
    xr,zr,top,rear,side,front=specs[style]
    N=20 if style in {'shag','maid'} else 18
    th=np.linspace(0,np.pi*2,N+1)
    shell=[]
    for k,(y,radius,v) in enumerate([(top-.008,.40,.018),(top-.026,.69,.065),(top-.068,.94,.125),(top-.113,1.,.179),(0,1.,.29),(0,.93,.36)]):
        ring=[]
        for j,a in enumerate(th):
            c=np.cos(a);s=np.sin(a)
            base=side+(front-side)*max(c,0)**3+(rear-side)*max(-c,0)**1.1
            if style in ('maid','drill'):
                # The front ring is authored as broad blunt locks with a
                # small break between eyebrows, not pointed separate cards.
                flat=float(fade(c,.55,.82))
                level=(1.551 + (.013 if style=='maid' else .019)*abs(np.sin(a*5)) + .006*abs(s))
                base=base+(level-base)*flat
            if style=='shag':
                base+=.013*np.cos(a*9)*(.75+.25*max(0,c))
            if style=='patrol':
                base-=.027*max(c,0)*max(-s,0)
                base+=.018*max(c,0)*max(s,0)
                base+=.007*np.cos(a*9)
            if k==4:
                yy=base+.018
                radial=1.0 if style=='maid' else .98
            elif k==5:
                yy=base
                radial=1.00-.095*(1-max(0,c)**4) if style=='maid' else .94+.055*max(0,c)**3
                if style=='shag': radial+=.06*(.45+.55*np.cos(9*a))*(1-max(0,c))
            else:
                yy=max(y,base+.008+(3-k)*.003) if k>=2 else y
                radial=radius
            # The occiput stays close rather than forming a helmet sphere.
            z=.005+zr*radial*c
            x=xr*radial*s
            ring.append(ob.point((x,yy,z),(2.04+.70*j/N,v)))
        shell.append(ring)
    pole=ob.point((0,top,.005),(2.39,.005))
    for j in range(N): ob.f.append((pole,shell[0][j],shell[0][j+1]))
    for a,b in zip(shell,shell[1:]):ob.stripe(a,b)

def lock(ob,profile,turn=0,sides=6,accent=None):
    start=len(ob.uv)
    ob.lock(profile,turn=turn,interval=(.12,.52),v=(.025,.365),sides=sides)
    if accent is not None:
        ob.uv[start:]=[(2+accent,.83+(v-.025)*.20) for _,v in ob.uv[start:]]

def build_shape(style):
    ob=Tresses();cap(ob,style)
    if style=='shag':
        # Short crown plates, a compact shoulder-skimming nape and one
        # leaf-shaped flyaway. Back hem teeth come from the cap shell.
        lock(ob,[(0,1.685,-.006,.011,.012),(-.008,1.719,-.014,.015,.010),(-.017,1.762,-.024,0,0)],sides=5)
        for s in (-1,1):
            lock(ob,[(s*.069,1.639,-.059,.029,.022),(s*.103,1.574,-.074,.026,.020),(s*.138,1.545,-.084,0,0)],turn=s*.6)
            lock(ob,[(s*.069,1.523,-.084,.025,.021),(s*.108,1.466,-.095,.020,.018),(s*.123,1.399,-.071,0,0)],turn=s*.7)
        lock(ob,[(0,1.681,.046,.032,.022),(.003,1.630,.105,.047,.022),(.010,1.587,.137,.031,.011),(.010,1.544,.146,0,0)])
        for s in (-1,1):
            lock(ob,[(s*.041,1.669,.057,.026,.014),(s*.063,1.620,.103,.033,.020),(s*.067,1.566,.107,0,0)],turn=s*.55)
    if style in ('pony','patrol'):
        wide=style=='pony'
        lock(ob,[(.029,1.682,.048,.029,.018),(-.013,1.641,.104,.043,.023),(-.044,1.582,.138,.045,.020),(-.067,1.504 if wide else 1.526,.117,0,0)],
            turn=-.38,sides=7)
        for s in [-1,1]:
            lock(ob,[(s*.052,1.647,.071,.028,.013),(s*.091,1.581,.078,.025,.015),(s*.095,1.513,.057,.019,.016),
               (s*.072,1.401 if wide else 1.424,.049,0,0)],turn=s*.47,sides=5)
    if style=='pony':
        lock(ob,[(.010,1.658,-.092,.034,.021),(.021,1.691,-.128,.051,.036),(.022,1.647,-.180,.061,.040),
            (.026,1.483,-.187,.065,.052),(.051,1.318,-.219,.078,.044),(.065,1.212,-.236,.036,.039),(.050,1.169,-.184,0,0)],sides=7)
        lock(ob,[(.011,1.672,-.107,.043,.026),(.017,1.650,-.118,.044,.029),(.020,1.638,-.124,.039,.026)],sides=8,accent=.78)
    if style=='maid':
        # The surface of the crown/blunt hem is enough. Two cheek bevels
        # preserve the side silhouette while the face remains unobscured.
        for s in [-1,1]:
            lock(ob,[(s*.083,1.634,.065,.024,.015),(s*.109,1.569,.070,.024,.015),(s*.105,1.485,.063,.019,.014),(s*.090,1.416,.044,0,0)],turn=s*.75,sides=5)
    if style=='drill':
        for s in (-1,1):
            # A broad turning ribbon creates the drill silhouette with six
            # cross-sections and an intact volume; no stacked noisy curls.
            profile=[(s*.087,1.641,-.033,.046,.034),(s*.168,1.646,-.056,.061,.047),
                (s*.194,1.599,-.068,.062,.052),(s*.162,1.540,-.048,.053,.049),
                (s*.184,1.490,-.073,.040,.037),(s*.150,1.439,-.060,.026,.027),(s*.174,1.385,-.048,0,0)]
            start=len(ob.p)
            lock(ob,profile,turn=s*.32,sides=6)
            for k,(xc,yc,zc,w,d) in enumerate(profile[:-1]):
                for j in range(7):
                    i=start+7*k+j
                    x,y,z=ob.p[i]
                    ang=s*(.75*k+.25)
                    ob.p[i]=(xc+np.cos(ang)*(x-xc)+np.sin(ang)*(z-zc),y,zc+np.cos(ang)*(z-zc)-np.sin(ang)*(x-xc))
            lock(ob,[(s*.084,1.652,-.045,.031,.024),(s*.133,1.660,-.049,.040,.032),(s*.160,1.646,-.048,0,0)],accent=.91,sides=5)
            lock(ob,[(s*.105,1.642,-.053,.023,.018),(s*.121,1.686,-.052,.021,.014),(s*.131,1.718,-.047,0,0)],accent=.91,sides=5)
    return ob

def texture(path,seed):
    y,x=np.indices((256,256))
    streak=np.sin(x*.95+.21*np.sin(y*.13))+1.4*np.sin(x*.31+.13*np.sin(y*.22))
    sheen=13*np.exp(-((y-(28+4*np.cos(x/30)))/11)**2)
    illum=np.clip(.85+.019*streak+sheen*.009-.23*(y/106)**2,.62,1.07)
    color=np.array((176,161,121))
    data=np.full((256,256,4),255,np.uint8)
    data[:,:,:3]=(color*illum[...,None]).astype(np.uint8)
    data[190:,178:217,:3]=[150,116,64]
    data[190:,217:,:3]=[51,43,49]
    data[190:,178:,3]=24
    data[190:,178:,:3]=np.clip(data[190:,178:,:3].astype(float)*(1+.025*np.sin(x[190:,178:])[...,None]),0,255)
    Image.fromarray(data).save(path,optimize=True)

def armor_pose(p):
    helmet=p.copy(); y=p[:,1]
    # Keep the helmet-facing crown beneath its actual rim/scalp ellipsoid.
    # Jaw-length hems stay in place. Oversize ties tuck in under headgear.
    helm_x=np.interp(y,[1.49,1.55,1.60,1.66,1.70,1.725],[.112,.113,.108,.083,.053,.01])
    helm_z=np.interp(y,[1.49,1.55,1.60,1.66,1.70,1.725],[.131,.134,.125,.101,.070,.01])
    stretch=np.sqrt((p[:,0]/helm_x)**2+((p[:,2]-.012)/helm_z)**2)
    brim=1.510+.039*fade(p[:,2],-.005,.097)-.025*fade(-p[:,2],.025,.102)
    upper=fade(y-brim,-.008,.032)
    frac=1-upper*(1-np.minimum(1,1/np.maximum(stretch,1e-4)))
    helmet[:,0]*=frac
    helmet[:,2]=.012+(p[:,2]-.012)*frac
    helmet[:,1]-=np.maximum(0,y-1.695)*.95
    return helmet

def emit_style(name,ob,template,assets):
    p=np.asarray(ob.p); t=np.asarray(ob.f)
    n=smoothed(p,t)
    attrs={}
    for key,old in template[1].items():
        a={'POSITION':p,'NORMAL':n,'TEXCOORD_0':np.asarray(ob.uv)}.get(key)
        if a is None:
            a=np.zeros((len(p),old.shape[1]))
            if key=='COLOR_0':a[:,3]=1
            if key=='TEXCOORD_1':a[:,0]=1
        attrs[key]=a
    cap_p=fit_hair_cap(p)
    _,hat,ht,_=mesh(read(assets,'female_cap'))
    ceiling=front_depth(cap_p[:,(0,2)],hat['POSITION'][:,(0,2,1)],ht[:-2])
    conceal=fade(p[:,1],1.58,1.625)
    cap_p[:,1]-=conceal*np.maximum(0,cap_p[:,1]-np.where(np.isfinite(ceiling),ceiling-.004,1.658))
    visor=fit_hair_visor(p)
    helmet=armor_pose(p)
    morph={}
    for key,d in [('HeightPlus',.22),('HeightMinus',-.18)]:
        morph[key]={'POSITION':np.broadcast_to([0,d,0],p.shape).copy(),'NORMAL':np.zeros_like(n)}
    for key,q in [('CapFit',cap_p),('VisorFit',visor),('ArmorFit',helmet)]:
        morph[key]={'POSITION':q-p,'NORMAL':smoothed(q,t)-n}
    return name,attrs,t,morph

def main(assets):
    source=read(assets,'female_body')
    orig=[mesh(source,i) for i in range(len(source[0]['meshes']))]
    for _,a,t,m in orig[1:5]:
        p=a['POSITION']
        q=armor_pose(p)
        m['ArmorFit']={'POSITION':q-p,'NORMAL':smoothed(q,t)-a['NORMAL']}
    for i,name in enumerate(('shag','pony','maid','patrol','drill'),5):
        label=f'Hair{i}'
        item=emit_style(label,build_shape(name),orig[1],assets)
        print(label,name,len(item[2]))
        if i==5:
            orig=orig[:5]+[item]
        else:
            orig.append(item)
        texture(assets/f'retro_hair_{i}.png',i)
    emit(assets,'female_body',orig,atlas=True)
    f=assets/'female_body.gltf'
    out=json.loads(f.read_text())
    for k in ('images','textures','materials','samplers'):
        if k in source[0]:out[k]=source[0][k]
    f.write_text(json.dumps(out,separators=(',',':'))+'\n')

if __name__=='__main__':main(Path(sys.argv[1]))
