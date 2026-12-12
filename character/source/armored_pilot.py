"""The Armored Pilot outfit master, fit to the female and male bases."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
import w115_charcoal as rig
import cloaked_operator_female as geo
from cloaked_operator_refit import Anchored, fitted_normals, surface_pairs, verify
from transplant_head import emit, mesh, read

ASSETS=Path(__file__).resolve().parents[1]/'assets'
SHARED=ASSETS/'armored_pilot_shared'
PAINT='pilot_atlas.png'
COL={'flight':(53,48,55),'shade':(43,38,45),'fold':(46,41,48),'steel':(89,81,90),
     'shine':(112,99,106),'edge':(56,48,56),'dark':(39,34,41),'red':(103,51,61),
     'redhi':(130,67,74),'redlo':(79,44,54),'strap':(62,52,61),'steel2':(129,110,114),
     'case':(55,48,55),'lid':(73,62,69),'knee':(81,72,78),'wear':(139,111,106)}
TILES=['flight','flight','flight','flight','flight','flight','steel','red','case','strap','redlo','knee','flight','shade','edge','flight']

def paint():
    im=Image.new('RGB',(512,512)); d=ImageDraw.Draw(im); rng=np.random.default_rng(8934)
    for i,bg in enumerate(TILES):
        x,y=i%4*128,i//4*128
        for j in range(0,128,8):
            for k in range(0,128,8):
                c=np.array(COL[bg])+rng.integers(-2,3)
                d.rectangle((x+j,y+k,x+j+7,y+k+7),fill=tuple(map(int,c)))
        def poly(p,c):d.polygon([(x+a,y+b) for a,b in p],fill=COL[c])
        def line(p,c,w=2):d.line([(x+a,y+b) for a,b in p],fill=COL[c],width=w,joint='curve')
        def r(a,b,e,f,c):d.rectangle((x+a,y+b,x+e,y+f),fill=COL[c])
        if i in (0,1):
            for side in (False,True):
                def mx(p):return [(127-a,b) if side else (a,b) for a,b in p]
                poly(mx([(0,5),(31,20),(37,48),(50,72),(49,128),(0,128)]),'shade')
                line(mx([(33,5),(37,35),(42,61),(46,89),(43,128)]),'red',3)
                line(mx([(32,0),(36,35),(41,60),(45,90),(42,122)]),'redlo',1)
                line(mx([(27,91),(47,97),(51,106)]),'fold',3)
            if i==0:
                line([(64,0),(64,127)],'redlo',3); line([(66,4),(66,124)],'edge',1)
                r(61,5,68,12,'steel')
            else:
                poly([(38,10),(51,14),(78,14),(91,10),(92,28),(79,39),(48,39),(35,29)],'shade')
                line([(42,13),(49,30),(79,30),(87,13)],'edge',2)
        if i in (2,3,4,5):
            for n in range(4):
                row=20+n*28; offset=int(rng.integers(-7,8))
                poly([(0,row),(29,row+5),(57,row-3),(92,row+offset),(127,row),(127,row+6),
                      (86,row+8),(54,row+2),(25,row+11),(0,row+7)],'fold')
            if i in (2,3):
                line([(35,0),(39,31),(43,58),(41,77),(39,99),(41,127)],'red',4)
                line([(37,0),(41,31),(45,58),(43,77),(41,99),(43,127)],'redhi',1)
                r(0,119,127,127,'redlo')
            else:
                for way in (-1,1):
                    line([(64+way*40,3),(64+way*38,39),(64+way*34,70),(64+way*35,117)],'red',3)
                    line([(64+way*38,3),(64+way*36,39),(64+way*32,70),(64+way*33,117)],'redlo',2)
        if i==6:
            poly([(0,7),(27,6),(39,13),(89,13),(101,6),(127,7),(127,29),(102,31),
                  (73,29),(51,29),(28,31),(0,29)],'shine')
            poly([(0,70),(20,90),(36,90),(52,69),(76,69),(92,90),(108,90),(127,70),
                  (127,128),(0,128)],'edge')
            line([(11,42),(29,49),(99,49),(116,42)],'edge',2)
            for xx in (18,108):r(xx-2,31,xx+2,35,'wear')
        if i==7:
            poly([(0,0),(128,0),(128,28),(88,25),(40,25),(0,28)],'redhi')
            poly([(0,92),(41,87),(66,99),(96,88),(128,99),(128,128),(0,128)],'redlo')
            line([(19,98),(28,45),(62,30),(101,46),(111,92)],'redlo',3)
            line([(36,77),(65,62),(92,76)],'redhi',5)
        if i==8:
            poly([(0,3),(127,3),(127,30),(106,40),(16,39),(0,30)],'lid')
            line([(4,32),(17,41),(104,42),(124,34)],'redlo',4)
            line([(9,47),(11,111),(116,110),(118,45)],'edge',2)
            r(56,29,70,59,'strap');r(55,38,71,44,'wear');r(57,40,69,42,'shade')
        if i==9:
            r(0,4,127,17,'edge');r(0,110,127,125,'redlo')
            line([(10,18),(10,107)],'shine',2);line([(117,18),(117,107)],'shine',2)
        if i==11:
            poly([(10,8),(110,8),(118,28),(115,93),(91,120),(34,120),(10,98),(5,32)],'red')
            poly([(18,12),(105,12),(110,30),(105,89),(86,112),(40,112),(17,94),(13,35)],'knee')
            poly([(18,13),(104,13),(111,28),(88,35),(39,38),(14,31)],'steel')
            line([(23,42),(28,84),(49,104),(77,104),(100,82)],'edge',3)
        if i==15:
            colors={'suit':'flight','dark':'dark','seam':'shade','trim':'red',
              'plate':'steel','highlight':'shine','bevel':'edge','edge':'redlo',
              'strap':'strap','steel':'steel2','cloth':'lid','sole':'dark','pouch':'case','pouchlight':'wear'}
            for j,name in enumerate(rig.SWATCH):
                a,b=j%4*28,j//4*28;r(a,b,a+27,b+27,colors[name])
            for j,name in enumerate(geo.CHIPS):
                a=12*j;r(a,112,a+10,125,'red' if name=='burgundy' else 'redlo')
    im.save(SHARED/PAINT,optimize=True)

def flight_shell(o,dist,pad):
    """Use full-length sleeve UV coordinates without clamping the forearms."""
    b=o.b;dist=np.asarray(dist)
    baked=b.p+pad*b.normal
    for f in b.t:
        if np.any(np.all(dist[:,f]<-1.e-7,axis=1)):continue
        w=np.eye(3)
        for cut in dist[:,f]:
            w=rig.clip(w,cut)
            if len(w)<3:break
        if len(w)<3:continue
        w=np.asarray(w)
        rest=w@b.p[f]
        back=int(np.mean(rest[:,2])<.010)
        if np.mean(b.raw[f])>65 and np.mean(np.abs(rest[:,0]))>.151:
            u=.5+(rest[:,2]-.01)*8
            v=(w@b.raw[f]-64)/132
            chart=2+back
        else:
            u=.5+rest[:,0]/.47
            v=(1.42-rest[:,1])/.42
            chart=back
        o.append(w@baked[f], rig.tile_uv(chart,u,v), rig.fan(len(w)),
                 np.tile(f,(len(w),1)),w,np.full(len(w),pad))

def top(o):
    b=o.b;r=b.raw;y=b.y;x=b.x;z=b.z
    arms=rig.smooth(r,52,85)
    flight_shell(o,(np.maximum(y-1.008,(arms-.47)*.30),1.419-y,195-r),.009)
    for lo,hi,col in ((180,193,10),(190,196,9)):
        geo.cloth_shell(o,(r-lo,hi-r,abs(x)-.244),.014,tile=col,plate_wrap=(lo,hi))
    # Narrow upright collar, not a hood. Empty center leaves the throat clear.
    th=np.linspace(-np.pi,np.pi,13)
    rows=np.array([[(rx*np.sin(a),yy,zc+rz*np.cos(a)) for a in th]
                   for yy,zc,rx,rz in [(1.390,.006,.052,.062),(1.430,.008,.055,.061),
                                        (1.459,.009,.050,.055)]])
    geo.strip(o,rows,9,'torso',reverse=False)

def bottom(o):
    b=o.b;x,y=b.x,b.y
    geo.cloth_shell(o,(y-.196,1.036-y,.220-abs(x)),.010+.004*rig.smooth(y,.63,.83),tile=4)

def chest(o):
    outline=np.array([(-.108,1.259),(-.081,1.290),(-.036,1.277),(0,1.270),
                     (.036,1.277),(.081,1.290),(.108,1.259),(.111,1.210),
                     (.089,1.179),(.068,1.187),(.040,1.216),(-.040,1.216),
                     (-.068,1.187),(-.089,1.179),(-.111,1.210)])
    # Side lobes and raised center remain close to the approved torso profile.
    first=len(o.p)
    o.panel(outline,'torso',6,gap=.010,rise=.010,wall=.008,bevel=.88,soft=.003)
    last=len(o.p)
    # Take the depth envelope separately on each anatomy. It bridges the
    # sternum without borrowing the female bust projection on the male fit.
    # Arc the shell between modest center and thinner lateral clearance.
    for pos,body,morph_bank in ((o.p,o.b,o.d),(o.fit_p,o.male,o.fit_d)):
        xyz=np.asarray(pos[first:last]).copy()
        select=(abs(body.x)<.119)&(body.y>1.147)&(body.y<1.333)&(body.z>.021)
        t=body.p[select]
        py=xyz[:,1]
        rg=np.linspace(1.162,1.313,14)
        def envelope(t):
            return np.asarray([np.max(t[:,2]-1.25*abs(t[:,1]-y)) for y in rg])
        front=envelope(t)
        dy=np.interp(py,rg,front)
        # First row is the underlying edge, exterior ring is built proud.
        n=len(outline)
        min_depth=np.tile([-.003,-.003,.007,.007,.007,.007,.011,.011,.011,.011,.012],n)
        central=abs(xyz[:,0])<.117
        xyz[central,2]=np.maximum(xyz[central,2],(dy+min_depth)[central])
        pos[first:last]=list(xyz)
        for k,dat in body.s.items():
            if not k.startswith(('Bust','ChestUp','ChestDown')):continue
            new=envelope(t+dat['POSITION'][select])
            shift=np.interp(py,rg,new)-dy
            mv=np.asarray(morph_bank[k][first:last]).copy()
            mv[:,2]=.22*mv[:,2]+.78*shift
            morph_bank[k][first:last]=list(mv)
    for s in (-1,1):
        for back in (False,True):
            xy=np.array([(.072,1.371),(.093,1.369),(.094,1.301),(.074,1.294)])
            xy[:,0]*=s
            o.panel(xy,'torso',9,gap=.009,rise=.005,wall=.003,bevel=.96,back=back)
        o.panel(rig.octagon(s*.081,1.318,.029,.022,.13,lean=s*.009),
                'torso',9,gap=.014,rise=.006,wall=.003,bevel=.94)

def shoulders(o):
    b=o.b;x,y,r=b.x,b.y,b.raw
    # Paint the strike panel across a cropped cap of the shoulder, not a
    # separate floating plate. Padding tapers around the armpit and sleeve.
    absx=abs(x)
    lo=1.249-(np.minimum(.201,absx)-.17)*.26
    pad=.010+.011*rig.smooth(absx,.130,.183)
    geo.cloth_shell(o,(y-lo,1.38-y,absx-.151,94-r,r-46),pad,tile=7,plate_wrap=(45,94))

def case(o,s):
    # Eight corners retain the narrow square silhouette in side view.
    yz=rig.octagon(.031,.726,.112,.169,.10)
    outer=np.c_[s*(.198+.13*(yz[:,1]-.72)-.12*(yz[:,0]-.031)),yz[:,1],yz[:,0]]
    inner=outer.mean(0)+(outer-outer.mean(0))*.93
    under=outer.copy();under[:,0]-=s*.035
    uv=rig.tile_uv(8,(yz[:,0]-yz[:,0].min())/np.ptp(yz[:,0]),(yz[:,1].max()-yz[:,1])/np.ptp(yz[:,1]))
    o.patch(inner,rig.fan(8),uv,'legs',(s,0,0))
    for j in range(8):
        k=(j+1)%8
        for a,b,col in ((outer,inner,'pouchlight'),(outer,under,'pouch')):
            hint=a[[j,k]].mean(0)-outer.mean(0);hint[0]=.08*s if col=='pouchlight' else 0
            o.patch(np.array([a[j],a[k],b[j],b[k]]),[(0,1,2),(1,3,2)],col,'legs',hint)

def legs(o):
    b=o.b;x,y=b.x,b.y
    for low,high in ((.717,.748),(.671,.706),(.491,.522)):
        geo.cloth_shell(o,(y-low,high-y,abs(x)-.027,.201-abs(x)),.014,
                        tile=9,plate_wrap=(10,65))
    for s in (-1,1):
        case(o,s)
        o.panel(rig.octagon(s*.099,.506,.095,.150,.22,lean=s*.012),
                'legs',11,rise=.021,wall=.012,gap=.011,bevel=.80,guard=True)

PARTS=dict(top=top,bottom=bottom,chest_armor=chest,shoulders=shoulders,legs=legs)

def build(f,m,pair,slot,make):
    obj=Anchored(f,m,pair,slot)
    make(obj)
    _,a,tri,morph=obj.finish()
    cols=np.column_stack([*a.values(),*(d['POSITION'] for d in morph.values())])
    _,at,inv=np.unique(np.round(cols,6),axis=0,return_index=True,return_inverse=True)
    attr={k:v[at].astype(np.float32) for k,v in a.items()}
    faces=inv[tri]
    valid=np.all(np.diff(np.sort(faces,axis=1),axis=1)>0,axis=1)
    faces=faces[valid]
    p=np.asarray(obj.fit_p)[at]
    if slot=='top':
        # The bodies have separately repaired collar islands; blend a little
        # of the source geometry back into the last neck ring rather than
        # carrying repeated male UV anchor positions into a collapsed fan.
        rest=attr['POSITION']
        reg=.22*rig.smooth(rest[:,1],1.351,1.400)*(1-rig.smooth(abs(rest[:,0]),.071,.113))
        p=p+(rest-p)*reg[:,None]
    male={**attr,'POSITION':p.astype(np.float32),'NORMAL':fitted_normals(p,faces,attr['NORMAL']).astype(np.float32)}
    fm={k:{'POSITION':v['POSITION'][at]} for k,v in morph.items() if np.max(abs(v['POSITION'][at]))>4e-5}
    mm={k:{'POSITION':np.asarray(v)[at]} for k,v in obj.fit_d.items() if np.max(abs(np.asarray(v)[at]))>4e-5}
    for model,ag,sh in (('female',attr,fm),('male',male,mm)):
        out=ASSETS/('armored_pilot_'+model);out.mkdir(exist_ok=True)
        emit(out,slot,[(slot,ag,faces,sh)],atlas=True)
        path=out/(slot+'.gltf')
        d=json.loads(path.read_text())
        d['asset']['generator']='CharStudio Armored Pilot shared fitted master'
        d['images'][0]['uri']='../armored_pilot_shared/'+PAINT
        d['textures'][0]['sampler']=0
        d['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
        d['materials'][0]['name']='Armored Pilot: charcoal and burgundy flight gear'
        d['materials'][0]['doubleSided']=True
        path.write_text(json.dumps(d,separators=(',',':'))+'\n')
    verify(*(mesh(read(ASSETS/('armored_pilot_'+g),slot)) for g in ('female','male')),slot)
    print(slot,len(faces),len(fm),len(mm))

def main():
    SHARED.mkdir(exist_ok=True)
    paint()
    f,m=(rig.Body(mesh(read(ASSETS,g+'_body'))) for g in ('female','male'))
    pair=surface_pairs(f,m)
    for slot,make in PARTS.items():build(f,m,pair,slot,make)

if __name__=='__main__':main()
