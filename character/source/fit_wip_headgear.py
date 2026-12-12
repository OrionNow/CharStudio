"""Fit the 1.2 WIP female headgear without moving the head or unadorned hair.

Run on a copy of the original Arm Update assets. Requires NumPy.
"""
from pathlib import Path
from sys import argv
import numpy as np
from transplant_head import read, mesh, emit, norm


def fade(x,a,b):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def normals(p,t):
    a,b,c=np.moveaxis(p[t],1,0)
    faces=np.cross(b-a,c-a)
    out=np.zeros_like(p)
    for i in range(3):
        np.add.at(out,t[:,i],faces)
    return norm(out)


def fit_visor(p):
    q=p.copy()
    x,y,z=p.T
    q[:,0]=x*1.245
    q[:,1]=y-.013
    q[:,2]=z+.007+.005*fade(z,.022,.112)
    return q


def front_depth(query,points,triangles):
    """Frontmost z at each (x, y), or -inf outside the projected mesh."""
    a,b,c=np.moveaxis(points[triangles].astype(float),1,0)
    e,f=(b-a).T[:2],(c-a).T[:2]
    den=e[0]*f[1]-e[1]*f[0]
    good=abs(den)>1e-10
    a,b,c,e,f,den=a[good],b[good],c[good],e[:,good],f[:,good],den[good]
    dx=query[:,None,0]-a[:,0]
    dy=query[:,None,1]-a[:,1]
    u=(f[1]*dx-f[0]*dy)/den
    v=(-e[1]*dx+e[0]*dy)/den
    ok=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)
    return np.where(ok, a[:,2]+u*(b[:,2]-a[:,2])+v*(c[:,2]-a[:,2]), -np.inf).max(1)


def fit_cap(p,t):
    q=p.copy()
    x,y,z=p.T
    # Wrap the brim around the longer front of the transplant. Preserve
    # the rear profile, insignia and crown, and settle the cap at the sides.
    front=fade(z,.022,.114)
    band=1-fade(y,1.625,1.684)
    q[:,2]=z+.022*front*band
    q[:,0]=x*(1+.075*band)
    q[:,1]=y-.003+.006*front*band-.010*(1-fade(z,-.098,-.030))*band
    # The final two triangles form the gold badge. Keep its face in
    # front of the newly fitted fabric, rather than sinking into the band.
    q[-6:,2]=front_depth(q[-6:,:2],q,t[:-2])+.002
    return q


def fit_hair_visor(p):
    q=p.copy()
    x,y,z=p.T
    strength=fade(y,1.492,1.515)*(1-fade(y,1.551,1.592))*fade(z,.018,.067)
    # Tuck only the fringe and temples behind the visor; preserve the
    # silhouette above the brow and the portions that hang behind the ear.
    allowance=np.interp(abs(x),[0,.044,.078,.102,.132],[.125,.119,.097,.058,.034])
    q[:,2]-=strength*np.maximum(0,z-allowance)
    q[:,0]*=1-.09*strength*fade(abs(x),.062,.111)*(1-fade(abs(x),.125,.15))
    return q


def fit_hair_cap(p):
    q=p.copy()
    x,y,z=p.T
    # Tuck the part of the hairstyle that enters the cloth band, not the
    # visible locks below it; high twin-tail roots keep their shape outside.
    weight=fade(y,1.599,1.627)*(1-fade(abs(x),.123,.171))
    q[:,0]*=1-.08*weight
    q[:,2]=-.006+(z+.006)*(1-.10*weight)
    return q


def main(source, out):
    assert source.resolve()!=out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    for stem,fn in [('female_visor',fit_visor),('female_cap',fit_cap)]:
        n,a,t,m=mesh(read(source,stem))
        p=a['POSITION']
        q=fn(p,t) if stem=='female_cap' else fn(p)
        a['NORMAL']=norm(a['NORMAL']+normals(q,t)-normals(p,t))
        a['POSITION']=q
        emit(out,stem,[(n,a,t,m)])
    _, cap_attrs, cap_tri, _=mesh(read(out,'female_cap'))
    cap_surface=cap_attrs['POSITION']
    d=read(source,'female_body')
    parts=[mesh(d)]
    head=parts[0][1]['POSITION']
    head_t=parts[0][2]
    head_t=head_t[np.min(head[head_t,1],axis=1)>1.43]
    for i in range(1,len(d[0]['meshes'])):
        item=mesh(d,i)
        _,a,t,m=item
        p=a['POSITION']
        cap=m['CapFit']
        v=p+cap['POSITION']
        fitted=fit_hair_cap(v)
        # Leave the visible rear hair against the back of the head below
        # the band; the old tuck ran too far down the first hairstyle.
        back=1-fade(p[:,2],-.029,.013)
        fringe=back*(1-fade(p[:,1],1.563,1.616))
        fitted+=(p-fitted)*(fringe[:,None]*.94)
        if i == 1:
            # Restore a thin layer of hair over the rounded rear scalp just
            # below the cap, where this hairstyle has a particularly sparse
            # strip of triangles.
            shield=fade(p[:,1],1.555,1.575)*(1-fade(p[:,1],1.602,1.623))
            fitted[:,2]-=.007*shield*back
            # Keep the corner above each ear out of the scalp. Let the
            # transition move under the side of the hat, not through it.
            x,y,z=p.T
            temple=fade(abs(x),.082,.109)*fade(y,1.515,1.544)*(1-fade(y,1.605,1.642))
            temple*=fade(z,-.099,-.073)*(1-fade(z,.042,.075))
            offset=np.maximum(0,abs(x)+.003-abs(fitted[:,0]))*temple
            fitted[:,0]+=np.sign(x)*offset
            fitted[:,1]-=.028*temple*fade(y,1.56,1.602)
        # Keep the original sweep below the brim. Angle the visible portion
        # back toward the forehead, then join it to the tucked crown higher
        # up rather than pushing the fringe into the skull.
        x,y,z=p.T
        bangs=fade(z,.054,.110)*fade(y,1.504,1.546)*(1-fade(y,1.615,1.656))
        target=p.copy()
        target[:,2]-=.005
        target[:,0]*=.98
        brimline=1.579-.006*fade(abs(x),.04,.099)
        if i==2:
            brimline-=.015*(1-fade(abs(x),.045,.091))
        if i==3:
            # The fuller side sweep needs a little more room under the peak.
            brimline-=.007*fade(abs(x),.032,.075)
            target[:,0]*=1-.025*fade(abs(x),.03,.080)
        target[:,1]=np.minimum(y,brimline)
        depth=front_depth(target[:,:2],head,head_t)
        target[:,2]=np.maximum(target[:,2],depth+.004)
        fitted+=(target-fitted)*bangs[:,None]
        if i==3:
            # Seat the upper edge of the side sweep behind the black band;
            # the visible tips beneath the band keep their previous fit.
            u,level,w=fitted.T
            tuck=fade(level,1.583,1.602)*(1-fade(level,1.634,1.661))*fade(w,.029,.073)
            fitted[:,0]=u*(1-.09*tuck)
            fitted[:,2]=w-.011*tuck
        if i in (2,3):
            # Remove isolated scalp triangles where the roots of the bangs
            # cross the forehead. Support the root between the scalp and
            # inner cap, while leaving the uneven lower edge of each fringe.
            vx,vy,vz=fitted.T
            coverage=fade(p[:,2],.067,.105)*fade(p[:,1],1.568,1.590)
            coverage*=1-fade(p[:,1],1.650,1.666)
            coverage*=1-fade(abs(vx),.066,.097)
            skull_z=front_depth(fitted[:,:2],head,head_t)
            skirt_z=front_depth(fitted[:,:2],cap_surface,cap_tri[:174])
            skirt_z=np.where(np.isfinite(skirt_z),skirt_z-.006,np.inf)
            desired=np.maximum(vz,np.minimum(skull_z+.012,skirt_z))
            fitted[:,2]+=(desired-vz)*coverage
        if i in (1,4):
            # A lower viewing angle reveals the upper fringe against the
            # underside of the cap. Fill the root in that narrow strip only.
            vx,vy,vz=fitted.T
            footprint=fade(p[:,2],.056,.098)*(1-fade(abs(vx),.085,.109))
            footprint*=fade(p[:,1],1.570,1.591)*(1-fade(p[:,1],1.653,1.697))
            skull_z=front_depth(fitted[:,:2],head,head_t)
            band_z=front_depth(fitted[:,:2],cap_surface,cap_tri[:174])
            upper=np.where(np.isfinite(band_z),band_z-.004,np.inf)
            preferred=np.minimum(skull_z+.014,upper)
            fitted[:,2]+=np.maximum(preferred-vz,0)*footprint
        cap['POSITION']=fitted-p
        cap['NORMAL']+=normals(fitted,t)-normals(v,t)
        visor=fit_hair_visor(p)
        m['VisorFit']={'POSITION':visor-p,'NORMAL':normals(visor,t)-normals(p,t)}
        parts.append(item)
    emit(out,'female_body',parts,True)


if __name__=='__main__':
    main(*(Path(p) for p in argv[1:]))
