"""Append the stylized Hair 5 to the packed female model."""
from argparse import ArgumentParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import numpy as np
from PIL import Image
from transplant_head import emit, mesh, read, norm
from fit_wip_headgear import fade, fit_hair_cap, fit_hair_visor, front_depth
from build_retro_hair import hair_atlas, CUTS
import build_retro_hair as retro

class Tresses:
    def __init__(self, fuller=False, drape_rear=False):
        self.fuller=fuller
        self.drape_rear=drape_rear
        self.p=[]
        self.uv=[]
        self.ahoge=[]
        self.f=[]
    def point(self,p,uv,a=False):
        self.p.append(p)
        self.uv.append(uv)
        self.ahoge.append(a)
        return len(self.p)-1
    def stripe(self, left, right):
        for j in range(len(left)-1):
            a,b,c,d=left[j],right[j],right[j+1],left[j+1]
            self.f.extend(((a,b,c),(a,c,d)) if j%2==0 else ((a,b,d),(b,c,d)))
    def dome(self):
        # Broad cap of grown hair, uneven along the lower edge. Positive
        # z points toward the face. Only the separately sculpted locks
        # descend into the front opening of this cap.
        theta=np.linspace(0,2*np.pi,25)
        def rear_depth(z,angle,gain):
            # Move the side/rear shell back without moving its front-view
            # outline or the points at the face opening.
            return z-gain*float(self.fuller)*(1-fade(np.cos(angle),-.78,.36))
        rows=[]
        for row,(y,xr,zr,zc,v) in enumerate(((1.690,.032,.040,-.006,.020),
            (1.678,.062,.071,-.002,.060),(1.649,.091,.102,.008,.105),
            (1.608,.111,.126,.010,.157),(1.565,.114,.134,.010,.204))):
            rows.append([self.point((xr*np.sin(a),y+(.003*np.sin(3*a) if row>1 else 0)+(.023*max(np.cos(a),0)**4 if row==4 else 0),rear_depth(zc+zr*np.cos(a),a,(.004,.008,.013,.013,.010)[row])),(2.323+j*.0119,v)) for j,a in enumerate(theta)])
        rows.append([])
        for j,a in enumerate(theta):
            f=np.cos(a)
            ed=1.478+.101*max(f,0)**3+.040*max(0,1-abs(f))
            rr=.103+.009*max(f,0)
            z=rear_depth(.005+(.129 if f>0 else .119)*f,a,.010)
            rows[-1].append(self.point((rr*np.sin(a),ed+.004*np.cos(a*7),z),(2.323+j*.0119,.256)))
        top=self.point((0,1.695,-.006),(2.46,.004))
        for i in range(len(theta)-1): self.f.append((top,rows[0][i],rows[0][i+1]))
        for a,b in zip(rows,rows[1:]): self.stripe(a,b)
    def lock(self, profile, turn=0., interval=(.366,.571), v=(.033,.316), ahoge=False, sides=6, rear_layer=0):
        # Small closed, flattened ribbon volume, with a pointed end.
        # Quaternion-free orientation keeps the angular cross-sections
        # deliberate, instead of simulating tiny noisy strands.
        rear=profile[0][2]<-.075
        rear_side=-.075<=profile[0][2]<-.015
        if self.fuller and (rear or rear_side):
            full=[]
            inner=1-fade(abs(profile[0][0]),.055,.080)
            for j,(xc,yc,zc,width,depth) in enumerate(profile):
                mid=fade(j,0,1.5)*(1-.7*fade(j,len(profile)-2,len(profile)-1))
                if rear:
                    # Give the layered locks more shoulder behind the
                    # skull. Broaden the middle locks only, so the front
                    # silhouette and the location of the tips are retained.
                    width*=1+(.08+.21*inner)*mid
                    depth*=1+.24*mid
                    # Seat the upper root inside the fuller crown so
                    # the shorter layers don't start at a visible shelf.
                    zc+=.014*(1-fade(j,0,1))-.006-.007*mid
                else:
                    # A touch more depth behind the ears, not extra width
                    # at their visible ends.
                    zc-=.008*mid
                full.append((xc,yc,zc,width,depth))
            profile=full
        if self.drape_rear and rear_layer:
            # Tuck only the rear cascade, not the hair around the ears.
            # Seat the separated roots lower in the crown, draw the
            # nape mid-lengths closer, retain sculpted widths, and leave
            # space between the pointed tips and the shoulder plane.
            drape = {
                1: ((.027,.012),(.037,.025),(.023,.024),(.013,.024),(.008,.029)),
                2: ((.028,.012),(.037,.025),(.024,.025),(.015,.029)),
            }[rear_layer]
            assert len(profile)==len(drape)
            profile=[(x,y-dy,z+dz,w,d) for (x,y,z,w,d),(dy,dz) in zip(profile,drape)]
        rr=[]
        n=len(profile)
        theta=np.linspace(0,2*np.pi,sides+1)
        ca,sa=np.cos(turn),np.sin(turn)
        for i,(xc,yc,zc,width,depth) in enumerate(profile[:-1]):
            k=i/(n-1)
            current=[]
            for j,t in enumerate(theta):
                u=(j/sides)
                x=width*np.sin(t)
                z=depth*np.cos(t)
                bx=x*ca+z*sa
                bz=-x*sa+z*ca
                current.append(self.point((xc+bx,yc,zc+bz),(2+interval[0]+(interval[1]-interval[0])*u, v[0]+(v[1]-v[0])*k),ahoge))
            rr.append(current)
        a0=profile[0]; a1=profile[-1]
        t0=self.point(a0[:3],(2+np.mean(interval),v[0]),ahoge)
        t1=self.point(a1[:3],(2+np.mean(interval),v[1]),ahoge)
        direction=1 if a0[1]>a1[1] else -1
        start=len(self.f)
        for j in range(sides):
            self.f.extend(((t0,rr[0][j],rr[0][j+1]),(rr[-1][j],t1,rr[-1][j+1])))
        for u,z in zip(rr,rr[1:]): self.stripe(u,z)
        if direction<0:
            self.f[start:]=[v[::-1] for v in self.f[start:]]


def smoothed(p,t):
    _,ids=np.unique(p.round(6),axis=0,return_inverse=True)
    tri=p[t]
    n=norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
    stitched=np.zeros((ids.max()+1,3))
    for j in range(3): np.add.at(stitched,ids[t[:,j]],n)
    return norm(stitched[ids])


def hairstyle(src,base,fuller=False,covered_sides=False,drape_rear=False):
    ob=Tresses(fuller,drape_rear)
    ob.dome()
    # Nape and back: seven separated pointed silhouettes under three
    # shorter overflow layers. Curl outward around the shoulder line.
    for j,x in enumerate((-.100,-.075,-.044,-.004,.034,.071,.098)):
        side=np.sign(x)
        lift=(1.344,1.309,1.287,1.265,1.290,1.318,1.354)[j]
        ob.lock(((x*.68,1.602-abs(x)*.08,-.095,.024,.014),
                 (x*.98,1.515,-.121+.19*abs(x),.029,.017),
                 (x*1.12,1.431,-.130+.25*abs(x),.026,.015),
                 (x*1.17,1.363+(lift-1.265)*.37,-.122+.18*abs(x),.018,.012),
                 (x*1.40+side*.004,lift,-.150+.16*abs(x),0.,0.)),
                 turn=.75*side,interval=(.327+.026*(j%4),.535+.021*(j%4)),v=(.029,.351),rear_layer=1)
    for j,x in enumerate((-.103,-.068,-.024,.021,.066,.100)):
        s=np.sign(x)
        ob.lock(((x*.70,1.645,-.090,.023,.009),(x*.97,1.553,-.119,.026,.014),
                 (x*1.10,1.479,-.130+.18*abs(x),.024,.009),
                 (x*1.40,1.399+.12*abs(x),-.149+.17*abs(x),0.,0.)),
                 turn=.40*s,interval=(.352+.011*j,.492+.013*j),v=(.018,.302),rear_layer=2)
    # Long temple locks frame the jaw, with two outward feather-tip
    # tiers tucked behind each ear, not in front of the eye artwork.
    for sign in [-1,1]:
        shift=.008 if sign>0 else 0
        ob.lock(((sign*.064,1.656,.056,.027,.012),
                 (sign*.096,1.596,.070,.027,.014),
                 (sign*.103,1.530,.058,.024,.012),
                 (sign*.095,1.472,.043,.015,.010),
                 (sign*.076,1.412+shift,.035,0.,0.)),
                 turn=sign*.85,interval=(.354,.555),v=(.023,.319))
        ob.lock(((sign*.099,1.599,-.034,.019,.018),
                 (sign*.111,1.562,-.045,.020,.016),
                 (sign*.129,1.540,-.048,.012,.010),
                 (sign*.160,1.535+shift,-.053,0.,0.)),
                 turn=sign*.85,interval=(.394,.576),v=(.052,.235))
        ob.lock(((sign*.097,1.554,-.064,.022,.016),
                 (sign*.111,1.505,-.073,.024,.014),
                 (sign*.130,1.475,-.072,.013,.010),
                 (sign*.151,1.460+shift,-.081,0.,0.)),
                 turn=sign*.68,interval=(.386,.550),v=(.064,.287))
    # Separate front curtains with broken diagonal tips. The center lock
    # drops only between the eyes; no sheet goes over the iris area.
    for x,x1,tip,yt,iv in ((-.047,-.064,-.079,1.526,(.338,.480)),
                           (-.022,-.041,-.043,1.571,(.392,.516)),
                           (.040,.054,.066,1.551,(.413,.581)),
                           (.059,.077,.082,1.523,(.356,.526))):
        ob.lock(((x,1.672,.049,.021,.012),
                 (x1,1.628,.110,.025,.016),
                 (x1,1.596,.138-abs(x1)*.14,.018,.010),
                 (tip,yt,.144-abs(tip)*.35,0,0)),
                  turn=x*4,interval=iv,v=(.022,.220))
    ob.lock(((-.005,1.692,.014,.016,.012),
             (.002,1.653,.082,.029,.017),
             (.005,1.610,.129,.026,.012),
             (.008,1.575,.143,.017,.008),
             (.012,1.545,.146,0.,0.)),
              turn=.08,interval=(.335,.560),v=(.012,.250))
    # Crown ahoge points toward a soft hook, not a separate accessory.
    ob.lock(((-.007,1.691,-.009,.010,.009),
             (-.015,1.714,-.012,.010,.006),
             (-.011,1.736,-.024,.009,.005),
             (.002,1.751,-.028,.006,.003),
             (.012,1.739,-.014,0.,0.)),
              turn=.29,interval=(.391,.517),v=(.036,.209),ahoge=True,sides=6)
    if covered_sides:
        # Lay a wide, beveled side curtain over each ear plane, between
        # the narrow face-framing lock and the longer rear section. Its
        # thickness runs sideways and its width runs fore-and-aft so
        # that it closes the scalp opening without inflating the fringe.
        for sign in (-1,1):
            ob.lock(((sign*.080,1.615,-.025,.042,.017),
                     (sign*.099,1.568,-.022,.066,.023),
                     (sign*.102,1.518,-.017,.079,.020),
                     (sign*.097,1.474,-.026,.063,.017),
                     (sign*.078,1.426,-.049,0.,0.)),
                    turn=1.57*sign,interval=(.343,.574),v=(.039,.324),sides=8)
    p=np.array(ob.p)
    t=np.array(ob.f)
    n=smoothed(p,t)
    a={}
    for key,r in base[1].items():
        data={'POSITION':p,'NORMAL':n,'TEXCOORD_0':np.array(ob.uv)}.get(key)
        if data is None:
            data=np.zeros((len(p),r.shape[1]))
            if key=='COLOR_0':data[:,3]=1.
            if key=='TEXCOORD_1':data[:,0]=1.
        a[key]=data
    cap=fit_hair_cap(p)
    roots=fade(p[:,1],1.566,1.616)
    cap[:,0]*=1-.22*roots
    cap[:,2]=-.006+(cap[:,2]+.006)*(1-.31*roots)
    # Keep the top inside the rear slope and not just the taller peak.
    brim_height=1.663+.009*fade(cap[:,2],-.038,.066)
    cap[:,1]-=np.maximum(cap[:,1]-brim_height,0)
    tuft=np.array(ob.ahoge)
    cap[tuft,1]=1.662+(.16*(p[tuft,1]-1.69))
    cap[tuft,2]*=.74
    cap[tuft,0]*=.82
    _,hat, ht,_=mesh(read(src,'female_cap'))
    hat=hat['POSITION'][:,(0,2,1)]
    ceiling=front_depth(cap[:,(0,2)],hat,ht[:-2])
    canopy=fade(p[:,1],1.610,1.636)
    cap[:,1]-=canopy*np.maximum(0,cap[:,1]-np.where(np.isfinite(ceiling),ceiling-.003,cap[:,1]))
    visor=fit_hair_visor(p)
    morph={}
    for k,translation in [('HeightPlus',.22),('HeightMinus',-.18)]:
        morph[k]={'POSITION':np.broadcast_to([0,translation,0],p.shape).copy(),'NORMAL':np.zeros_like(n)}
    for k,q in [('CapFit',cap),('VisorFit',visor)]:
        morph[k]={'POSITION':q-p,'NORMAL':smoothed(q,t)-n}
    return 'Hair5',a,t,morph


def dye_texture(assets):
    # Same short-texel stripe treatment as the first four. Leave every
    # existing atlas intact; only the new cut gets its own sheen progression.
    src=Image.open(assets/'retro_hair_1.png').convert('RGBA')
    atlas=np.asarray(src,dtype=float)
    mask=np.zeros_like(atlas)
    mask[:,:,1]=np.where(atlas[:,:,3]>200,255,0)
    retro.CUTS=CUTS+((78,(5,4,7,6,6,4,7,5,5,4,6,5,7,6,5,7),16.,38.,-2.5),)
    hair_atlas(atlas,mask,4).save(assets/'retro_hair_5.png',optimize=True)


def build(assets):
    doc=read(assets,'female_body')
    parts=[mesh(doc,i) for i in range(len(doc[0]['meshes']))]
    assert [i[0] for i in parts[:5]]==['FemaleBody','Hair','Hair2','Hair3','Hair4']
    parts=parts[:5]
    original=hairstyle(assets,parts[1],covered_sides=True)
    name,attrs,t,targets=hairstyle(assets,parts[1],fuller=True,covered_sides=True,drape_rear=True)
    assert np.array_equal(original[2],t)
    assert np.array_equal(original[1]['TEXCOORD_0'],attrs['TEXCOORD_0'])
    # Keep the former tucked shape at and above the band, where even a
    # small gain in volume can poke through. Fade into the added volume
    # under the cap rather than erasing the change around the nape.
    p=attrs['POSITION']
    old_p=original[1]['POSITION']
    old_fit=old_p+original[3]['CapFit']['POSITION']
    fit=p+targets['CapFit']['POSITION']
    weight=fade(old_p[:,1],1.537,1.579)
    kept=fit+(old_fit-fit)*weight[:,None]
    targets['CapFit']['POSITION']=kept-p
    targets['CapFit']['NORMAL']=smoothed(kept,t)-attrs['NORMAL']
    parts.append((name,attrs,t,targets))
    with TemporaryDirectory(prefix='layered-shag-') as temp:
        temp=Path(temp)
        emit(temp,'female_body',parts,atlas=True)
        out=temp/'female_body.gltf'
        desc=json.loads(out.read_text())
        for k in ('images','textures','materials'):desc[k]=doc[0][k]
        out.write_text(json.dumps(desc,separators=(',',':'))+'\n')
        for k in ('female_body.gltf','female_body.bin'):shutil.copyfile(temp/k,assets/k)
    if not (assets/'retro_hair_5.png').exists():
        dye_texture(assets)

if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('assets',type=Path)
    build(parser.parse_args().assets)
