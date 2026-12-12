"""CharStudio classic Laboratory: full sheath, open coat, independent frames."""
import numpy as np
from PIL import Image, ImageDraw
import w115_casual_maid as base

base.COL.update({'white':'#f2ecef','pink_light':'#fff8f8','apron':'#e3d6df','apron_sh':'#ad9dab',
'dress':'#37313b','dress_hl':'#514450','dress_sh':'#29232e','black':'#25202b','black2':'#171721',
'metal':'#a79aa7','pink_dark':'#938090','black_hl':'#4e414c','pink':'#c5b5c2'})

def R(a,b,v):return base.ramp(a,b,v)
def ink(name):
    coat=name.endswith('_coat')
    normal='white' if coat else 'dress'
    im=Image.new('RGB',(512,512),base.COL[normal]); d=ImageDraw.Draw(im)
    for j,k in enumerate(base.SWATCH):
        x,y=384+32*(j%4),256+64*(j//4)
        d.rectangle((x,y,x+31,y+63),fill=base.COL[k])
    def chart(k):
        x,y=base.PANELS[k];x*=2;y*=2
        def poly(pts,c):d.polygon([(x+int(a*2),y+int(b*2)) for a,b in pts],fill=base.COL.get(c,c))
        def line(pts,c,w=1):d.line([(x+int(a*2),y+int(b*2)) for a,b in pts],fill=base.COL.get(c,c),width=max(1,int(w*2)))
        def rect(a,b,c,d,col):poly([(a,b),(c,b),(c,d),(a,d)],col)
        def dot(a,b,r,col):d.ellipse((x+2*(a-r),y+2*(b-r),x+2*(a+r),y+2*(b+r)),fill=base.COL.get(col,col))
        return poly,line,rect,dot
    if coat:
        for k in (0,1):
            p,l,r,c=chart(k)
            p([(1,12),(18,21),(20,53),(15,84),(19,124),(0,127)],'apron')
            p([(63,12),(46,21),(44,53),(49,84),(45,124),(64,127)],'apron')
            l([(14,17),(20,32),(24,58),(20,84),(23,122)],'apron_sh')
            l([(50,17),(44,32),(40,58),(44,84),(41,122)],'apron_sh')
            if k==1:
                l([(31,0),(32,45),(32,89),(31,127)],'apron_sh')
                l([(6,17),(18,25),(32,26),(47,25),(58,17)],'apron_sh')
                p([(16,104),(48,104),(51,108),(48,112),(16,112),(13,108)],'apron')
                l([(16,112),(48,112)],'apron_sh',1)
                c(18,108,1.5,'metal');c(46,108,1.5,'metal')
            else:
                for i in (13,47):
                    r(i,92,i+9,99,'apron')
                    l([(i,92),(i+9,92),(i+8,99)],'apron_sh')
        for k in (2,3):
            p,l,r,c=chart(k)
            p([(0,10),(18,24),(14,53),(20,84),(15,107),(0,109)],'apron')
            p([(63,10),(45,24),(49,53),(43,84),(48,107),(63,109)],'apron')
            l([(6,39),(17,46),(35,44),(43,48)],'apron_sh')
            p([(0,14),(63,14),(63,26),(22,27),(0,25)],'white')
            l([(0,14),(63,14)],'pink_light',1)
            l([(0,26),(63,26)],'apron_sh',1)
            l([(18,72),(34,74),(53,80)],'apron')
            r(0,105,63,110,'apron_sh')
            r(0,111,63,126,'white')
            l([(0,123),(63,123)],'apron_sh')
            c(40,116,1,'metal')
        for k in (4,5):
            p,l,r,c=chart(k)
            p([(0,0),(7,12),(10,49),(14,128),(0,128)],'apron')
            p([(63,0),(56,12),(53,49),(49,128),(63,128)],'apron')
            l([(19,3),(18,39),(21,84),(18,121)],'apron_sh',.63)
            l([(46,3),(47,39),(44,84),(47,121)],'apron_sh',.63)
            l([(0,120),(63,120)],'apron')
            if k==5:l([(32,1),(32,83),(29,114)],'apron_sh',.75)
            else:
                p([(19,7),(43,7),(41,18),(21,21)],'apron')
                l([(17,8),(43,7)],'apron_sh',1.4)
        p,l,r,c=chart(6)
        r(0,0,63,127,'apron_sh');r(4,5,59,119,'white')
        l([(2,21),(61,21),(60,25)],'metal',2)
        for j,h,col in [(14,48,'#644856'),(28,35,'#738486'),(44,52,'#995459')]:
            r(j,7,j+5,h,col);l([(j+1,10),(j+1,h-2)],'pink_light',1)
        l([(7,65),(55,65)],'apron',3)
        l([(7,114),(55,114)],'pink_light',2)
    elif name.endswith('_dress'):
        for k in (0,1):
            p,l,r,c=chart(k)
            p([(0,0),(6,0),(18,44),(19,68),(21,107),(13,127),(0,127)],'dress_sh')
            p([(63,0),(57,0),(45,44),(44,68),(42,107),(50,127),(63,127)],'dress_sh')
            l([(13,0),(22,29),(23,67),(23,104),(19,124)],'dress_hl',1)
            l([(50,0),(41,29),(40,67),(40,104),(44,124)],'dress_hl',1)
            l([(32,5),(32,127)],'dress_sh',1)
            if k==0:
                c(32,17,1.5,'metal')
                l([(15,46),(28,58),(34,58),(47,47)],'dress_sh')
                l([(15,76),(46,75)],'dress_hl',.8)
        for k in (4,5):
            p,l,r,c=chart(k)
            p([(0,0),(9,0),(10,72),(8,127),(0,127)],'dress_sh')
            p([(63,0),(56,0),(53,72),(55,127),(63,127)],'dress_sh')
            if k==4:
                p([(7,0),(16,5),(45,13),(60,19),(59,28),(44,22),(17,15),(5,13)],'black_hl')
                l([(8,2),(46,14),(59,18)],'metal',.6)
                r(42,14,48,25,'metal');r(43,16,47,23,'dress_sh')
                p([(10,39),(25,45),(32,50),(48,49),(54,45),(51,52),(32,56),(24,51)],'dress_sh')
                l([(48,30),(47,127)],'dress_hl',2)
                l([(47,71),(50,120)],'dress_sh',1)
            else:
                l([(31,0),(31,119),(34,127)],'dress_sh',1)
            l([(0,122),(63,122)],'dress_hl',.75)
    return im

base.texture=ink

def shell(mesh,coat=False,join=None):
    g=base.g;p=base.BODY;f=base.TRI
    raw=base.RAW;x,h,z=raw.T; y=base.ROWS; ax=abs(x)
    if coat:
        split=np.interp(y,[153,174,201,232,258,282,302,331],[10,13,25,30,25,23,30,35])
        edge=np.where(z>1,ax-split,ax+9.)
        low=np.where(ax>63,444,284 if join is not None else 304)
        cuts=(y-153,low-y,222-ax,edge)
        pad=.026+.011*R(68,116,ax)+.010*R(175,210,ax)+.018*R(247,298,y)*(1-R(65,85,ax))
        if join is not None:
            pad+=.021*R(251,280,y)*(1-R(49,63,ax))*(.72+.28*(1-R(-10,20,z)))
            pad+=.011*R(246,266,y)*(1-R(284,296,y))*(1-R(-15,4,z))*(1-R(34,57,ax))
    else:
        low=np.where(ax>58,238,312)
        cuts=(y-149,low-y,70-ax)
        pad=.010+.003*R(245,290,y)
    # Project layered cloth against the live fitted body, not old
    # template depths. Offset morph geometry by its own weld normals.
    ease=np.zeros_like(p)
    if coat:
        ease[:,2]=.022*R(23,43,ax)*(1-R(70,93,ax))*R(160,189,y)*(1-R(225,256,y))*np.clip(z/8,-1,1)
    shell=p+base.BN*pad[:,None]+ease
    ds=np.stack([p+delta+base.smooth_normals(p+delta,f)*pad[:,None]+ease-shell for delta in base.DELTA.values()],axis=1)
    for t in f:
        w=[(1.,0.,0.),(0.,1.,0.),(0.,0.,1.)]
        for cut in cuts:w=g.clip(w,lambda a:float(np.dot(a,cut[t])))
        if len(w)<3:continue
        w=np.array(w); points=w@shell[t];uv=[]
        front=bool(z[t].mean()>1);sl=abs(x[t]).mean()>66
        for q in w@raw[t]:
            tx,hh,tz=q;rr=648-hh
            if sl and coat: uv.append(base.panel_uv(2+int(not front),(tz+21)/52,(abs(tx)-62)/160))
            else: uv.append(base.panel_uv(int(not front),(tx+54)/108,(rr-153)/160))
        morph=np.einsum('ij,jkl->ikl',w,ds[t])
        if coat and join is not None:
            for i,q in enumerate(w@raw[t]):
                if abs(648-q[1]-284)<1e-6 and abs(q[0])<62:
                    join[tuple(np.round(points[i],8))]=(points[i],morph[i])
        mesh.patch(points,uv,[(0,j,j+1) for j in range(1,len(w)-1)],morph)

def append_loft(mesh,levels,coat=False):
    steps=32 if coat else 22;pts=[];uv=[];tri=[];M=steps+1
    for i,(y,xr,zr,cz,gap) in enumerate(levels):
        for j in range(M):
            a=(j/steps)*(2*np.pi-2*gap)+gap
            hem=0
            if coat and i==len(levels)-1:hem=.097*abs(np.sin(a/2))**4
            if coat and i==len(levels)-2:hem=.018*abs(np.sin(a/2))**2
            wave=(.012 if coat else .004)*np.sin(a*8)*(i/(len(levels)-1))
            pts.append(((xr+wave)*np.sin(a),y+hem,cz+(zr+wave)*np.cos(a)))
            u=np.sin(a)*.49+.5
            uv.append(base.panel_uv(4 if np.cos(a)>=0 else 5,u,i/(len(levels)-1)))
    ds=base.sync(pts,'skirt')
    for i in range(len(levels)-1):
        for j in range(steps):
            a=i*M+j;tri.extend([(a,a+M,a+1),(a+1,a+M,a+M+1)])
    mesh.patch(pts,uv,tri,ds)
    if not coat:return
    # Slight inward return and narrower facing at both front edges.
    for e in (0,steps):
        q=[];t=[];c=[]
        for i in range(len(levels)):
            j=i*M+e;p=np.asarray(pts[j])
            q.extend([p,p+[.009*np.sign(p[0]),+.002,-.011]])
            c.extend([base.solid('pink_light'),base.solid('apron_sh')])
        for i in range(len(levels)-1):
            j=i*2;t.extend([(j,j+2,j+1),(j+1,j+2,j+3)])
        mesh.patch(q,c,t,base.sync(q,'skirt'))

def surgical_patch(mesh,loc,chart=None,region='front',swatch='apron',depth=.012):
    # Capture highest front-facing live shell surfaces. The fitted mesh
    # drives the new lapel fold and breast pocket through every morph.
    p=np.asarray(mesh.p); f=np.asarray(mesh.faces);ds=np.asarray(mesh.ds)
    faces=f[(p[f].mean(1)[:,2]>0)&(p[f].mean(1)[:,1]>1.01)&(abs(p[f].mean(1)[:,0])<.18)]
    q=p[faces][:,:,:2]
    mat=np.transpose(q[:,1:]-q[:,:1],(0,2,1))
    v=abs(np.linalg.det(mat))>1e-10;faces=faces[v];q=q[v];iv=np.linalg.inv(mat[v]);pts=[];dst=[]
    for x,y,z in loc:
        w=np.einsum('nij,nj->ni',iv,[x,y]-q[:,0])
        w=np.c_[1-w.sum(1),w]
        legal=np.flatnonzero(w.min(1)>=0.)
        if len(legal):
            axis=(p[faces[legal],2]*w[legal]).sum(1)
            j=legal[np.argmax(axis)];we=w[j]
        else:
            j=int(np.argmin(np.linalg.norm(q.mean(1)-[x,y],axis=1)));we=[1/3]*3
        f3=faces[j]
        pts.append((x,y,(p[f3,2]@we)+z+depth))
        dst.append(np.einsum('i,ijk->jk',we,ds[f3]))
    u=np.asarray(loc)
    if chart is None:
        uv=[base.solid(swatch)]*len(loc)
    else:
        uv=[base.panel_uv(chart,(a-u[:,0].min())/np.ptp(u[:,0]),(u[:,1].max()-b)/np.ptp(u[:,1])) for a,b,c in loc]
    mesh.patch(pts,uv,[(0,j,j+1) for j in range(1,len(loc)-1)],dst)

def collar(mesh,coat):
    rings=[(0,1.414,.004,.055,.061,.0),(0,1.397,.005,.060,.067,.01),(0,1.365,.006,.076,.079,.011)]
    if coat:
        for s in (-1,1):
            surgical_patch(mesh,[(s*.038,1.393,.005),(s*.071,1.373,.012),(s*.094,1.347,.007),
                          (s*.062,1.331,.004),(s*.091,1.301,.011),(s*.075,1.250,.003),(s*.044,1.286,.004)],
                          swatch='pink_light',depth=.010)
            surgical_patch(mesh,[(s*.072,1.350,.001),(s*.098,1.342,.005),(s*.080,1.303,.003),(s*.053,1.316,.0)],
                          swatch='apron',depth=.012)
    else:
        base.loft(mesh,rings,14,lambda i,j,n:base.solid('dress_hl' if i==0 else 'dress_sh'),'head')
        # Policy-safe costume trim, a small neutral metal collar button.
        p=[(0,1.389,.076),(-.004,1.394,.076),(.004,1.394,.076),(.004,1.385,.076),(-.004,1.385,.076)]
        mesh.patch(p,[base.solid('metal')]*len(p),[(0,j,1+(j%4)) for j in range(1,5)],base.sync(p,'head'))

def belt(mesh):
    r=[(0,1.105,.027,.099,.094,.0),(0,1.085,.028,.098,.094,.0),(0,1.067,.027,.104,.100,.0)]
    base.loft(mesh,r,22,lambda i,j,n:base.solid('black_hl' if i==0 else 'black2'),'skirt')
    for c,x1,y1,x2,y2,z in [('metal',-.027,1.111,.027,1.064,.141),('dress_sh',-.021,1.105,.021,1.070,.143)]:
        p=[(x1,y1,z),(x1,y2,z),(x2,y2,z),(x2,y1,z)]
        mesh.patch(p,[base.solid(c)]*4,[(0,1,2),(0,2,3)],base.sync(p,'skirt'))

def glasses(mesh):
    # Refitted to the 1.1.5 Winged-eye center, below the old brow-height
    # rims. Cut-out optics preserve the existing shader and eye color.
    outer=np.array([[.013,1.521],[.020,1.538],[.068,1.538],[.080,1.528],
                    [.077,1.497],[.068,1.488],[.021,1.489],[.014,1.493]])
    inner=outer.mean(0)+(.855,.81)*(outer-outer.mean(0))
    front=lambda x:.130-.020*(x/.080)**1.7
    def mount(points,faces,swatch):
        mesh.patch(points,[base.solid(swatch)]*len(points),faces,base.sync(points,'head'))
    for s in (-1,1):
        p=[(s*x,y,front(x)+depth) for depth in (0.,-.004) for x,y in np.r_[outer,inner]]
        f=[]
        for i in range(8):
            j=(i+1)%8
            f.extend([(i,j,8+i),(j,8+j,8+i),
                      (i,16+i,j),(j,16+i,16+j),
                      (8+i,8+j,24+i),(8+j,24+j,24+i)])
        mount(p,f,'black')
        # Tempered arms follow the head at the temple and turn around the ear,
        # keeping the correct ear height even though the fronts moved down.
        center=[(s*.076,1.526,.113),(s*.084,1.524,.093),
                (s*.090,1.529,.044),(s*.091,1.527,-.005),(s*.088,1.510,-.023)]
        p=[]
        for x,y,z in center:
            p.extend(((x,y+.00215,z),(x,y-.00215,z),(x-s*.003,y+.00215,z),(x-s*.003,y-.00215,z)))
        f=[]
        for i in range(len(center)-1):
            a=i*4;b=a+4
            f.extend(((a,b,a+1),(a+1,b,b+1),(a+2,a+3,b+2),(a+3,b+3,b+2),
                      (a,a+2,b),(a+2,b+2,b),(a+1,b+1,a+3),(a+3,b+1,b+3)))
        mount(p,f,'black2')
    # A low, almost-flat bridge follows the actual nasal root, rather than
    # floating at eyebrow level. The back sits just outside the skin.
    p=[(-.016,1.519,.128),(-.008,1.524,.130),(0,1.525,.132),(.008,1.524,.130),(.016,1.519,.128),
       (-.016,1.514,.128),(-.008,1.519,.130),(0,1.520,.132),(.008,1.519,.130),(.016,1.514,.128)]
    f=[]
    for i in range(4):f.extend(((i,i+5,i+1),(i+1,i+5,i+6)))
    mount(p,f,'black')

def main():
    for type in ('coat','dress','glasses'):
        mesh=base.Garment()
        if type=='coat':
            from w115_classic_lab_join import build_coat
            build_coat(mesh)
        if type=='dress':
            shell(mesh,False)
            collar(mesh,False);belt(mesh)
            append_loft(mesh,[(1.080,.112,.100,.021,0),(1.028,.130,.115,.022,0),(.948,.171,.143,.018,0),
                              (.848,.195,.155,.013,0),(.744,.194,.150,.012,0),(.643,.179,.135,.014,0),(.542,.161,.123,.010,0)])
        if type=='glasses':glasses(mesh)
        mesh.emit(f'w115_classic_lab_{type}')
if __name__=='__main__':main()
