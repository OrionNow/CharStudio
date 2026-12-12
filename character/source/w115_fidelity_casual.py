"""Fitted Casual Hoodie refinements for the 1.1.5 wardrobe. No runtime edits."""
from pathlib import Path
import math
import numpy as np
from PIL import Image,ImageDraw
import w115_casual_maid as c

# Private module process: reuse pinned live fit, cuts, sampler, and material export.
BASE_SHELL=c.clipped_shell
# Cache actual projected points before cutting mesh seams.
BASE_PAD=c.pads
PI=math.pi

def pads(style,x,r,z):
    result=BASE_PAD(style,x,r,z)
    a=abs(x)
    if style=="hoodie":
        # Room between the fleece and forearm, taper back into the rib cuff.
        result+=.011*c.ramp(79,123,a)*(1-c.ramp(189,230,a))
        result+=.005*c.ramp(266,285,r)*(1-c.ramp(302,314,r))*(1-c.ramp(95,130,a))
    if style=='shorts':
        result+=.002*c.ramp(340,368,r)
    return result

c.pads=pads

def fabric(stem):
    style=stem.rsplit('_',1)[1]
    palette={
        "hoodie":((225,119,171),(14,12,12)),
        "shorts":((45,46,56),(7,7,9)),
        "bra":((94,171,218),(8,11,13)),
        "panties":((94,171,218),(8,11,13)),
        "socks":((243,239,240),(7,8,8)),
        "sneakers":((34,35,42),(7,8,10)),
    }
    base,amp=map(np.asarray,palette[style])
    im=Image.new('RGB',(512,512))
    for panel,(ox,oy) in enumerate(c.PANELS):
        x,y=np.meshgrid(np.linspace(-1,1,128),np.linspace(0,1,256))
        q=(.45-.89*x*x+.18*np.cos(y*8+.21*x)) if panel not in (4,5,6) else .20-.55*x*x+.25*np.cos(y*12)
        # Pixel-cluster cloth grain, not a speckled noise filter.
        grain=((np.floor((x+1)*32)+np.floor(y*64))%2)*1.4-.7
        rgb=np.clip(base[None,None,:]+q[:,:,None]*amp+grain[:,:,None],0,255)
        im.paste(Image.fromarray(rgb.astype(np.uint8)),(2*ox,2*oy))
    D=ImageDraw.Draw(im)
    def painter(k):
        ox,oy=c.PANELS[k]
        def xy(points):return [(round((ox+x)*2),round((oy+y)*2)) for x,y in points]
        def poly(points,col):D.polygon(xy(points),fill=col)
        def line(points,col,w=1):D.line(xy(points),fill=col,width=max(1,round(w*2)),joint='curve')
        def rect(x,y,a,b,col):D.rectangle(xy([(x,y),(a,b)]),fill=col)
        def circle(x,y,r,col):D.ellipse(xy([(x-r,y-r),(x+r,y+r)]),fill=col)
        return poly,line,rect,circle
    if style=='hoodie':
        for k in (0,1,2,3):
            p,l,r,d=painter(k)
            seam=(190,94,139); hl=(240,145,190)
            n=((0,29),(10,37),(12,65),(8,80),(12,103)) if k<2 else ((0,25),(16,37),(28,49),(40,51))
            l(n,seam,.8);l([(63-x,y) for x,y in n],seam,.8) if k<2 else None
            v=110 if k<2 else 109
            r(0,v,63,127,(197,91,142))
            for x in range(0,64,2):
                l([(x,v+2),(x+.75,127)],(229,118,165),.6)
            l([(0,v),(63,v)],(234,136,181),1)
            l([(0,v+2),(63,v+2)],(170,76,119),.5)
            if k==0:
                # Blunt white collegiate graphic, compact instead of text.
                w=(255,235,242); pale=(247,198,220)
                for x in (23,41):
                    d(x,25,1.15,(174,75,125))
                    dx=-1 if x<32 else 1
                    l([(x,26),(x+dx,36),(x,42)],(238,152,192),1.2)
                    l([(x,41),(x+.5,45)],(250,205,222),.8)
                p([(17,37),(47,37),(49,40),(15,40)],pale)
                p([(15,43),(49,43),(52,47),(12,47)],w)
                p([(13,49),(22,49),(21,51),(20,52),(24,56),(20,59),(18,56),(14,57),(12,55),(17,52)],w)
                p([(51,49),(42,49),(43,51),(44,52),(40,56),(44,59),(46,56),(50,57),(52,55),(47,52)],w)
                d(32,53,3.2,w)
                p([(28,56),(36,56),(38,59),(26,59)],pale)
                r(13,61,51,63,w)
                l([(1,100),(13,97),(17,98)],hl,.8)
                l([(47,98),(52,97),(62,100)],hl,.8)
            elif k==1:
                l([(16,11),(20,25),(30,35),(33,35),(43,26),(47,11)],seam,1.3)
                l([(6,91),(18,87),(26,90)],hl,.65)
                l([(37,90),(47,87),(59,91)],hl,.65)
            else:
                l([(4,81),(19,77),(33,81),(51,80)],seam,1)
                l([(8,88),(22,86),(37,89),(45,88)],hl,.6)
        # 4 is kangaroo pocket; 5 is outer hood; 6 is rolled hood lining.
        p,l,r,d=painter(4)
        l([(2,117),(16,123),(47,123),(62,117)],(182,83,130),1.5)
        l([(2,114),(16,119),(47,119),(62,114)],(246,150,192),.75)
        l([(18,3),(45,3)],(240,145,185),.75)
        for k in (5,6):
            p,l,r,d=painter(k)
            if k==5:
                l([(0,37),(12,48),(21,54),(33,56),(46,54),(55,47),(63,34)],(188,85,130),2)
                l([(3,41),(18,55),(32,58),(46,56),(59,42)],(246,154,193),1)
                l([(32,13),(31,35),(32,57),(31,79),(32,118)],(178,77,121),.7)
                l([(7,76),(19,82),(32,86),(47,84),(57,78)],(194,86,136),.9)
                l([(8,75),(21,80),(32,83),(46,82),(57,76)],(239,143,187),.68)
            else:
                r(0,0,63,127,(169,75,121))
                l([(0,19),(15,22),(30,24),(46,23),(63,19)],(223,112,161),3)
    elif style in ('bra','panties','shorts','socks','sneakers'):
        for k in (0,1,2,3):
            p,l,r,d=painter(k)
            if style in ('bra','panties'):
                for yy in range(-9,128,29):
                    r(0,max(0,yy),63,min(127,yy+13),(232,244,251))
                    if yy+13<=127:l([(0,yy+13),(63,yy+13)],(183,211,232),.65)
                r(0,0,63,4,(123,180,218))
                w=120 if style=='bra' else 97
                r(0,w,63,127,(151,196,223))
                for xx in range(1,64,2):
                    l([(xx,w+1),(xx,127)],(203,227,238),.55)
            elif style=='shorts':
                r(0,0,63,11,(29,30,37)); l([(0,11),(63,11)],(62,62,73),.75)
                r(0,111,63,127,(35,35,43)); l([(0,111),(63,111)],(66,66,78),.75)
                l([(31,12),(31,45),(29,60)],(24,25,31),1)
                for sign in (-1,1):
                    q=[(32+sign*x,y) for x,y in [(11,16),(14,25),(19,38),(22,40)]]
                    l(q,(22,23,30),1.35);l([(x-sign*.9,y+1) for x,y in q],(66,66,78),.6)
                    if k==1:
                        q=[(32+sign*x,y) for x,y in [(8,34),(23,34),(20,65),(13,67),(8,55),(8,34)]]
                        l(q,(29,30,36),1)
            elif style=='socks':
                r(0,0,63,12,(225,222,225))
                for xx in range(0,64,2):l([(xx,2),(xx,10)],(249,244,248),.6)
                l([(0,12),(63,12)],(205,201,209),.75)
                l([(15,105),(27,99),(41,100),(48,105)],(215,211,217),.7)
            else:
                # Canvas upper follows sole edge. The front view gets pale
                # toe bumpers and diagonal laces, rear gets heel tape.
                r(0,109,63,127,(235,231,223))
                l([(0,109),(63,109)],(80,76,77),.9)
                if k==0:
                    p([(7,97),(18,83),(47,83),(56,96),(61,110),(0,110)],(240,236,227))
                    l([(10,99),(20,91),(43,91),(53,99)],(204,199,195),.75)
                    for y in (38,46,54,62,70,78):
                        l([(21,y+2),(44,y-2)],(231,226,219),1.9)
                        d(20,y+2,1.35,(124,122,123));d(45,y-2,1.35,(124,122,123))
                else:
                    l([(15,25),(15,104)],(57,58,67),1.25)
                    l([(48,24),(48,104)],(57,58,67),1.25)
                    p([(27,27),(36,27),(39,37),(25,37)],(96,96,106))
    # Keep the source layer's fixed material slots for small solid shell cells.
    for j,key in enumerate(c.SWATCH):
        x,y=192+16*(j%4),128+32*(j//4)
        D.rectangle((2*x,2*y,2*x+31,2*y+63),fill=c.COL[key])
    return im
c.texture=fabric

BODY,BN,RAW,ROWS,KEYS,TRI,DELTA=(getattr(c,k) for k in ('BODY','BN','RAW','ROWS','KEYS','TRI','DELTA'))
ramp,rules,smooth_normals=c.ramp,c.rules,c.smooth_normals

def hoodie_shell(mesh,style):
    # Corner provenance is cached per clipped poly; interpolate exact source
    # transforms then apply garment ease normal to the deforming skin.
    basepad=np.array([pads(style,x,648-h,z) for x,h,z in RAW])
    ease=np.zeros_like(BODY)
    if style in ('hoodie','dress'):
        ax=abs(RAW[:,0]);r=ROWS
        amount=ramp(19,33,ax)*(1-ramp(79,115,ax))*ramp(165,186,r)*(1-ramp(221,242,r))
        z=RAW[:,2]
        # Keep rear and front panels clear at concave arm roots as
        # weighted triangle normals point across the underarm crease.
        ease[:,2]=.026*amount*np.clip(z/7,-1,1)
        ease[:,0]=.009*amount*np.sign(RAW[:,0])*ramp(30,50,ax)
        # Heavy cloth softens the separate breast apex shapes.
        if style=='hoodie':ease[:,2]+=.017*(1-ramp(7,34,ax))*ramp(145,183,r)*(1-ramp(230,263,r))*ramp(7,20,z)
    p0=BODY+BN*basepad[:,None]+ease
    shell=[]
    for k in KEYS:
        pos=BODY+DELTA[k]
        # Seam normals are recomputed for armpit and high bust shapes.
        shell.append(pos+smooth_normals(pos,TRI)*basepad[:,None]+ease-p0)
    shell=np.stack(shell,axis=1)
    for ids in TRI:
        q=RAW[ids]; rows=648-q[:,1]
        # Do not collect fingers/soles outside this garment's local cut.
        per=np.array([rules(style,r) for r in q])
        poly=[(1.,0.,0.),(0.,1.,0.),(0.,0.,1.)]
        for j in range(per.shape[1]): poly=c.g.clip(poly,lambda w:float(np.dot(w,per[:,j])))
        if len(poly)<3:continue
        mix=np.array(poly);pts=mix@p0[ids]
        # Side test is raw anatomical depth (positive forward).
        n=np.cross(p0[ids][1]-p0[ids][0],p0[ids][2]-p0[ids][0])
        front=bool(q[:,2].mean()>=1 and (n[2]>.15*np.linalg.norm(n) or abs(q[:,0]).mean()>65))
        sleeve=bool(abs(q[:,0]).mean()>65)
        uv=[c.shell_uv(style,v,front,sleeve) for v in mix@q]
        mesh.patch(pts,uv,[(0,j,j+1) for j in range(1,len(pts)-1)],np.einsum('ij,jkl->ikl',mix,shell[ids]))

def attach_patch(mesh, outline):
    """Project each pocket knot onto the finished front shell; interpolate its morphs."""
    body=np.array(mesh.p)
    tri=np.array(mesh.faces)
    delta=np.array(mesh.ds)
    vec=body[tri][:,:,:2]
    mat=np.swapaxes(vec[:,1:]-vec[:,:1],1,2)
    good=(np.abs(np.linalg.det(mat))>1.e-11)&(np.abs(body[tri][:,:,0]).max(1)<.23)
    mt=np.linalg.inv(mat[good])
    ix=tri[good]
    rows=[];D=[]
    for x,y,off in outline:
        u=np.einsum('ijk,ik->ij',mt,np.array([x,y])-vec[good,0])
        w=np.c_[1-u.sum(1),u]
        has=np.flatnonzero(np.min(w,axis=1)>-1.e-5)
        if not len(has):raise RuntimeError(f"pocket falls outside hoodie: {x,y}")
        depth=np.einsum('ij,ij->i',w[has],body[ix[has],2])
        j=has[depth.argmax()]
        rows.append((x,y,depth.max()+off));D.append(np.einsum('i,ijk->jk',w[j],delta[ix[j]]))
    return np.array(rows),np.array(D)

def pocket(mesh):
    outline=[]
    n=7
    for i,(y,width) in enumerate(((1.131,.052),(1.104,.069),(1.076,.083),(1.044,.075))):
        for j in range(n):
            u=2*j/(n-1)-1
            outline.append((width*u,y+.006*u*u,.0028+(.010 if i in (1,2) else .003)*(1-u*u)))
    p,d=attach_patch(mesh,outline)
    t=[]
    for i in range(3):
        for j in range(n-1):
            a=i*n+j;t.extend([(a,a+n,a+1),(a+1,a+n,a+n+1)])
    uv=[c.panel_uv(4,j/(n-1),i/3) for i in range(4) for j in range(n)]
    mesh.patch(p,uv,t,d)
    # Lip thickness registers as silhouette only at close angles, one strip per hand opening.
    for side in (0,n-1):
        pp=[];dd=[];uu=[]
        for i in range(3):
            a=i*n+side;b=a+(1 if side==0 else -1)
            pp.extend([p[a]+[0,0,.0005],p[a]*.78+p[b]*.22+[0,0,.003]])
            dd.extend([d[a],d[a]*.78+d[b]*.22])
            uu.extend([c.solid('pink_dark'),c.solid('pink_dark')])
        mesh.patch(pp,uu,[(0,2,1),(1,2,3),(2,4,3),(3,4,5)],dd)

def draped_hood(mesh):
    points=[]; uv=[]
    N=14
    for row in range(6):
        for j in range(N+1):
            a=PI*(j/N-.5); t=abs(math.sin(a)); f=math.cos(a)
            y0=(1.419,1.392,1.345,1.305,1.273,1.266)[row]
            yedge=(1.383,1.386,1.371,1.350,1.340,1.334)[row]
            x=math.sin(a)*(.078,.101,.108,.099,.084,.071)[row]
            z=(.026,.025,.012,.004,-.001,-.001)[row]-(.076,.117,.126,.145,.140,.089)[row]*f
            y=y0+(yedge-y0)*t**1.5
            points.append((x,y,z))
            uv.append(c.panel_uv(5,j/N,row/5))
    faces=[]
    for k in range(5):
        for j in range(N):
            a=k*(N+1)+j;b=a+N+1
            faces.extend([(a,a+1,b),(a+1,b+1,b)])
    mesh.patch(points,uv,faces,c.sync(points,'hood'))
    # Soft rounded lip and dark interior strip leave the opening visually distinct.
    p=np.array(points[:N+1]); d=c.sync(p,'hood')
    bulge=p+np.column_stack((.006*np.sign(p[:,0]),np.full(N+1,.005),np.full(N+1,-.005)))
    inset=p+np.column_stack((-.009*np.sign(p[:,0]),np.full(N+1,-.003),np.full(N+1,.016)))
    pp=np.concatenate([p,bulge,inset]); dd=np.tile(d,(3,1,1)); tt=[]
    for j in range(N):
        for i in range(2):
            a=j+i*(N+1);b=a+(N+1)
            tt.extend([(a,a+1,b),(a+1,b+1,b)])
    mesh.patch(pp,[c.panel_uv(6,j/N,yy) for yy in (.06,.19,.60) for j in range(N+1)],tt,dd)

def canvas_shoe(mesh):
    # Complete one watertight user-facing shoe surface instead of laying a
    # rubber hoop over a body-derived foot (intersecting sidewall).
    bottom=np.array([[-.026,-.094],[.027,-.091],[.041,-.057],[.054,.053],
                     [.038,.125],[.024,.151],[-.039,.163],[-.061,.128],
                     [-.064,.048],[-.045,-.047]])
    arch=np.array([[-.026,-.082],[.026,-.080],[.034,-.042],[.045,.032],
                   [.032,.111],[.019,.129],[-.034,.146],[-.055,.118],
                   [-.053,.041],[-.032,-.048]])
    collar=np.array([[-.027,-.072],[.026,-.073],[.036,-.048],[.039,.008],
                     [.028,.033],[.018,.043],[-.019,.043],[-.036,.028],
                     [-.040,.004],[-.038,-.047]])
    for sign in (-1,1):
        n=len(bottom)
        rings=[(bottom*np.array([.96,1]),.006),(bottom,.016),(bottom*.997,.040),
               (arch,.053),(collar*1.06,.104),(collar*.99,.116),(collar*.81,.116)]
        data=[]
        for xz,y in rings:
            data.extend([(sign*(.086+x),y,z) for x,z in xz])
        ds=c.sync(data,'shoe')
        # The rolled ankle opening sits higher than the sole's original
        # samples. Retain the small leg-ratio motion at the opening only.
        p=np.asarray(data)
        candidates=np.flatnonzero((BODY[:,0]*sign>0)&(BODY[:,1]<.18))
        for ii in np.flatnonzero(p[:,1]>=.10):
            dist=np.linalg.norm(BODY[candidates]-p[ii],axis=1)
            take=np.argsort(dist)[:4]
            w=1/np.maximum(dist[take],.004)**3;w/=w.sum()
            for k in ('LegRatioPlus','LegRatioMinus'):
                ds[ii,KEYS.index(k)]=w@DELTA[k][candidates[take]]
        for i in range(len(rings)-1):
            for j in range(n):
                a=i*n+j;b=i*n+(j+1)%n; ids=[a,b,b+n,a+n]
                q=np.asarray(data)[ids]
                # Independent toe bumper and outsole rings are clean mesh
                # bands. The laces and heel seam stay painted on canvas.
                if i==0:uv=[c.solid('sock')]*4
                elif i==1 or (i==2 and j in (4,5,6)):uv=[c.solid('white')]*4
                elif i>=5:uv=[c.solid('black2')]*4
                else:
                    u=q[:,0]*sign-.086
                    z=q[:,2]
                    if j in (3,4,5,6,7):
                        uv=[c.panel_uv(0,np.clip(.5+xx/.102,0,1),np.clip((zz+.050)/.22,.25,.77))
                            for xx,zz in zip(u,z)]
                    else:
                        uv=[c.panel_uv(1,np.clip(.5+xx/.112,0,1),np.clip((.12-yy)/.105,.07,.77))
                            for xx,yy in zip(u,q[:,1])]
                faces=[(0,1,3),(1,2,3)] if sign<0 else [(0,3,1),(1,3,2)]
                mesh.patch(q,uv,faces,ds[ids])
        pts=np.asarray(data[:n]);d=ds[:n]
        t=[(0,j+1,j) if sign<0 else (0,j,j+1) for j in range(1,n-1)]
        mesh.patch(pts,[c.solid('sock')]*n,t,d)

def main():
    for style in ('hoodie','shorts','socks','sneakers','bra','panties'):
        model=c.Garment()
        if style=='hoodie':hoodie_shell(model,style)
        elif style!='sneakers':BASE_SHELL(model,style)
        if style=='hoodie':
            pocket(model)
            draped_hood(model)
        if style=='sneakers':canvas_shoe(model)
        model.emit('w115_casual_'+style)

if __name__=='__main__':main()
