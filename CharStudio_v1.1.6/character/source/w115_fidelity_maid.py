"""Reference-fit Maid Uniform refresh. Run from source; outputs only Maid assets."""
import math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.spatial import cKDTree
import w115_casual_maid as m

COL=m.COL
COL.update({'dress':'#302c39','dress_sh':'#211e29','dress_hl':'#423b4b','apron':'#e7d1d9',
'apron_hl':'#faeef0','apron_sh':'#baa1ae','black':'#332b37','black2':'#1d1922',
'sock':'#e6d4dc','sock_hl':'#f6e9ed','sock_sh':'#c6b1be','metal':'#8e7989'})

def paint(stem):
 style=stem.split('_')[-1]
 # Paint at 512 using legacy normalized UV rectangles, with subtle
 # weave and separate baked planes rather than added seam geometry.
 im=Texture(style)
 return im.img

class Texture:
 def __init__(self,style):
  bg='dress' if style in ('dress','headband') else 'black' if style=='shoes' else 'sock'
  self.img=Image.new('RGB',(512,512),COL[bg]); self.d=ImageDraw.Draw(self.img)
  for j,key in enumerate(m.SWATCH):
   x,y=384+32*(j%4),256+64*(j//4)
   self.d.rectangle((x,y,x+31,y+63),fill=COL[key])
  if style=='dress':
   for k in [0,1]:
    p,l,r,c=self.chart(k)
    p([(0,13),(10,20),(18,48),(16,83),(24,108),(21,126),(0,126)],'dress_sh')
    p([(63,13),(53,20),(45,48),(47,83),(39,108),(42,126),(63,126)],'dress_sh')
    l([(13,18),(19,40),(21,70),(20,93),(24,111)],'dress_hl',1)
    l([(50,18),(44,40),(42,70),(43,93),(39,111)],'dress_hl',1)
    r(0,100,64,112,'black2');l([(0,101),(63,101)],'dress_hl',1)
    if k==0:
     r(28,99,36,113,'metal');r(30,101,34,111,'dress_hl')
     l([(27,3),(26,20),(17,36)],'dress_hl',1)
     l([(37,3),(38,20),(47,36)],'dress_hl',1)
    else:
     l([(17,14),(47,97)],'apron_sh',3)
     l([(47,14),(17,97)],'apron',3)
     l([(32,18),(31,96)],'dress_sh',1)
   for k in [2,3]:
    p,l,r,c=self.chart(k)
    p([(0,0),(13,2),(10,40),(14,60),(10,85),(17,110),(0,116)],'dress_sh')
    p([(63,0),(50,2),(53,40),(49,60),(54,85),(47,110),(63,116)],'dress_sh')
    l([(11,41),(24,53),(36,47),(47,49)],'dress_hl',1)
    l([(3,81),(21,85),(36,92),(60,89)],'dress_sh',1)
    r(0,105,63,127,'apron');r(0,105,63,108,'apron_sh');l([(0,123),(63,123)],'apron_hl',2)
    c(44,114,2,'metal')
   # Cream bib / apron front and pleated black skirt. Detail scales
   # with the art's panel shapes, not the body's skin UV.
   p,l,r,c=self.chart(4)
   r(0,0,64,128,'apron')
   p([(0,0),(8,0),(7,58),(12,103),(18,127),(0,127)],'apron_sh')
   p([(64,0),(56,0),(57,58),(52,103),(46,127),(64,127)],'apron_sh')
   p([(11,5),(42,2),(54,15),(48,37),(18,52),(11,89),(10,62)],'apron_hl')
   l([(7,3),(8,52),(9,91),(13,115),(17,122),(48,122),(53,104),(55,56),(56,3)],'apron_sh',1)
   for x in (14,49):
    for y in (30,60,91):
     c(x,y,3,'metal');c(x-1,y-1,1,'apron_hl')
   p,l,r,c=self.chart(5)
   for x in range(3,63,9):
    p([(x,0),(x+1,5),(x+4,127),(x-2,127)],'dress_sh')
    p([(x+1,26),(x+2,13),(x+7,123),(x+5,127)],'dress_hl')
   l([(0,116),(63,116)],'dress_hl',1);l([(0,123),(63,123)],'dress_sh',2)
   # Separate bib chart as its narrowed waist should remain solid pale.
   p,l,r,c=self.chart(6)
   r(0,0,64,128,'apron')
   p([(0,0),(12,1),(8,47),(12,94),(21,127),(0,127)],'apron_sh')
   p([(64,0),(53,1),(56,47),(52,94),(43,127),(64,127)],'apron_sh')
   p([(15,4),(36,3),(54,20),(46,39),(16,62),(14,97),(10,62)],'apron_hl')
   l([(3,7),(4,59),(9,97),(15,120),(49,120),(55,96),(60,58),(61,6)],'apron_hl',2)
   for x in (13,50):
    for y in (27,55,81,105):
     c(x,y,3,'metal');c(x-1,y-1,1,'apron_hl')
  elif style=='stockings':
   for k in range(4):
    p,l,r,c=self.chart(k)
    r(0,0,63,127,'sock')
    p([(0,0),(10,0),(15,28),(12,56),(17,102),(21,127),(0,127)],'sock_sh')
    p([(63,0),(53,0),(48,25),(51,51),(47,97),(42,127),(63,127)],'sock_sh')
    p([(26,16),(31,25),(30,47),(33,64),(30,93),(27,118),(25,88),(27,53)],'sock_hl')
    r(0,0,63,9,'apron_sh')
    l([(1,10),(63,10)],'apron_hl',1)
    l([(7,109),(16,112),(50,112),(58,108)],'sock_sh',1)
  elif style=='shoes':
   for k in range(4):
    p,l,r,c=self.chart(k)
    r(0,0,63,127,'black')
    # Two leather straps over stocking through a cut-like inset.
    p([(11,10),(52,10),(55,55),(49,66),(14,66),(8,55)],'sock_sh')
    p([(13,14),(51,14),(52,51),(46,63),(18,63),(12,51)],'sock')
    r(9,22,54,29,'black2');r(10,44,53,50,'black2')
    r(44,21,50,29,'metal'); r(45,23,49,27,'black')
    l([(12,65),(23,69),(43,69),(51,65)],'dress_hl',2)
    l([(11,76),(28,72),(54,76)],'dress_hl',1)
    r(0,107,63,127,'black2')
 def chart(self,k):
  x,y=m.PANELS[k];x*=2;y*=2
  def poly(pts,c):self.d.polygon([(x+int(a*2),y+int(b*2)) for a,b in pts],fill=COL.get(c,c))
  def line(pts,c,w=1):self.d.line([(x+int(a*2),y+int(b*2)) for a,b in pts],fill=COL.get(c,c),width=max(1,int(w*2)))
  def rect(a,b,c,d,key):poly([(a,b),(c,b),(c,d),(a,d)],key)
  def circle(a,b,r,c):self.d.ellipse([x+2*(a-r),y+2*(b-r),x+2*(a+r),y+2*(b+r)],fill=COL.get(c,c))
  return poly,line,rect,circle

m.texture=paint
base_pad=m.pads
base_rules=m.rules
def pads(style,x,r,z):
    if style=='dress':
        ax=abs(x)
        puff=.037*m.ramp(55,78,ax)*(1-m.ramp(112,150,ax))*m.ramp(153,167,r)*(1-m.ramp(204,227,r))
        cuff=.009*m.ramp(194,216,ax)
        return base_pad(style,x,r,z)+puff+cuff
    return base_pad(style,x,r,z)
m.pads=pads

def draw_grid(mesh,rows,cols,source,col_fn,offset_region):
  pts=[];uv=[];t=[]
  for i in range(rows):
   for j in range(cols):
    pts.append(source(i,j));uv.append(col_fn(i,j))
  for i in range(rows-1):
   for j in range(cols-1):
    a=i*cols+j;t.extend(((a,a+cols,a+1),(a+1,a+cols,a+cols+1)))
  mesh.patch(pts,uv,t,m.sync(pts,offset_region))

def skirt(mesh):
    rings=[(0,1.053,.016,.114,.097,.012),(0,1.011,.018,.144,.113,.014),
           (0,.946,.012,.177,.132,.035),(0,.862,.008,.207,.149,.046),
           (0,.762,.008,.235,.166,.052),(0,.662,.012,.256,.184,.047)]
    def uv(i,j,n):
        a=j/n
        return m.panel_uv(5,(a*2)%1 if j!=n else 1,i/(len(rings)-1))
    m.loft(mesh,rings,28,uv,'skirt')
    # A lightweight waistband defines the waist and hides the seam between
    # body-following bib and independent skirt loft.
    belt=[(0,1.071,.021,.117,.094,.003),(0,1.057,.021,.118,.096,.002),(0,1.039,.021,.120,.097,.003)]
    m.loft(mesh,belt,18,lambda i,j,n:m.solid('dress_hl' if i==0 else 'black2'),'skirt')
    q=np.array([[-.026,1.072,.122],[.026,1.072,.122],[.026,1.033,.124],[-.026,1.033,.124],
                [-.021,1.067,.125],[.021,1.067,.125],[.021,1.038,.126],[-.021,1.038,.126]])
    for i in range(4):
      j=(i+1)%4; idx=[i,j,4+j,4+i]
      poly=q[idx]
      mesh.patch(poly,[m.solid('metal')]*4,[(0,1,2),(0,2,3)],m.sync(poly,'skirt'))
    petticoat=[(0,.676,.012,.249,.177,.047),(0,.646,.012,.257,.182,.054),(0,.622,.014,.254,.174,.060)]
    m.loft(mesh,petticoat,28,lambda i,j,n:m.solid('apron' if (j//2)%2==0 else 'apron_sh'),'skirt',offset=-.019)
    # Curved apron lies off the skirt, with the original taper and
    # white scalloped hem. The top continues naturally below the belt.
    series=[(1.045,.050,.117),(.992,.062,.142),(.925,.074,.156),(.855,.099,.175),(.767,.119,.195),(.706,.133,.205),(.683,.143,.201)]
    def point(i,j):
       y,w,z=series[i]; q=(j-5)/5
       return (q*w,y+(.020*(j%2) if i==len(series)-1 else 0),z-.028*q*q)
    draw_grid(mesh,len(series),11,point,lambda i,j:m.panel_uv(4,j/10,i/(len(series)-1)),'skirt')
    # A small bow of folded apron ties on the back.
    for s in (-1,1):
       q=np.array([[0,1.028,-.097],[s*.085,1.055,-.10],[s*.095,1.008,-.105],[s*.016,1.0,-.116],
                    [s*.042,1.016,-.132],[s*.080,.720,-.187],[s*.053,.749,-.178]])
       t=[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(3,5,6),(3,4,5)]
       mesh.patch(q,[m.solid('apron_sh' if i in (3,6) else 'apron') for i in range(len(q))],t,m.sync(q,'skirt'))

def projected_panel(mesh):
    # Project the separate pale bib directly onto the original live
    # body carriers, with enough clearance to follow the full Bust fit.
    p=np.asarray(mesh.p); f=np.asarray(mesh.faces)
    all_ds=np.asarray(mesh.ds)
    cent=p[f].mean(1)
    good=f[(cent[:,2]>.019)&(abs(cent[:,0])<.13)&(cent[:,1]>1.052)]
    xy=p[good][:,:,:2]
    mat=np.transpose(xy[:,1:]-xy[:,:1],(0,2,1))
    ok=abs(np.linalg.det(mat))>1e-10
    xy,good,inv=xy[ok],good[ok],np.linalg.inv(mat[ok])
    out=[];ds=[];uv=[];t=[]
    levels=[(1.365,.067),(1.350,.077),(1.328,.080),(1.303,.083),(1.274,.085),(1.249,.084),
            (1.225,.082),(1.201,.080),(1.173,.072),(1.149,.068),(1.122,.063),(1.093,.061),(1.072,.060)]
    xs=np.linspace(-1,1,11)
    for i,(y,w) in enumerate(levels):
      for j,xn in enumerate(xs):
       x=w*xn
       w2=np.einsum('nij,nj->ni',inv,[x,y]-xy[:,0])
       ws=np.c_[1-w2.sum(1),w2]
       visible=np.flatnonzero(ws.min(axis=1)>=-.0005)
       if len(visible):
        z=np.einsum('ni,ni->n',ws[visible],p[good[visible],2])
        ix=visible[int(z.argmax())];v=ws[ix];f3=good[ix]
       else:
        f3=good[int(np.argmin(np.linalg.norm(xy.mean(1)-[x,y],axis=1)))];v=np.full(3,1/3)
       z=(p[f3,2]@v)+.014+.006*(1-xn*xn)
       out.append((x,y,z));uv.append(m.panel_uv(6,j/10,i/(len(levels)-1)))
       ds.append(np.einsum('i,ijk->jk',v,all_ds[f3]))
    for i in range(len(levels)-1):
     for j in range(10):
      a=i*11+j;t.extend([(a,a+11,a+1),(a+1,a+11,a+12)])
    mesh.patch(out,uv,t,ds)

def new_ruffles(mesh):
    for s in (-1,1):
     for layer in range(2):
      pts=[]; t=[]; uv=[]
      for r in range(3):
       for j in range(9):
        a=(j/8-.5)*math.pi*.94
        wave=(.006 if r==2 and j%2 else 0)
        x=s*(.086+.025*layer+.027*r+wave)
        y=1.338+.050*math.cos(a)-.019*r-.016*layer
        z=.004+(.088+.005*r)*math.sin(a)
        pts.append((x,y,z))
        uv.append(m.solid('apron' if r==2 or not j%2 else 'apron_sh'))
      for i in range(2):
       for j in range(8):
        a=i*9+j;t.extend([(a,a+9,a+1),(a+1,a+9,a+10)])
      mesh.patch(pts,uv,t,m.sync(pts,'shoulder'))

def stand_collar(mesh):
    # Short band at the neck like the original; the side seam folds
    # read through plane and tone without extra button geometry.
    collar=[(0,1.417,.004,.057,.060,.001),(0,1.407,.004,.057,.061,.001),
            (0,1.390,.004,.060,.064,.006),(0,1.363,.004,.071,.078,.010)]
    m.loft(mesh,collar,18,lambda i,j,n:m.solid('dress_hl' if i==0 else 'black2' if i==1 else 'dress'),'head')
    for s in (-1,1):
        pts=[]
        for j in range(7):
            theta=2*np.pi*j/6
            pts.append((s*.014+.0042*np.sin(theta),1.395+.0046*np.cos(theta),.070))
        mesh.patch(pts,[m.solid('metal')]*7,[(0,j,j+1) for j in range(1,6)],m.sync(pts,'head'))

def new_headband(mesh):
    # One narrow dark support band and a larger sculpted fan of pale trim.
    for edge in (False,True):
      def pos(i,j):
       a=(j-10)*math.pi/24
       x=(.092+.020*i+(.005 if i==2 and j%2 else 0))*math.sin(a)
       y=1.574+(.120+.019*i+(.005 if i==2 and j%2 else 0))*math.cos(a)
       z=.060+.014*math.cos(a)-(.021*i if edge else -.005*i)
       return x,y,z
      draw_grid(mesh,3 if edge else 2,21,pos,lambda i,j:m.solid(('apron' if i==2 and j%2 else 'apron_sh') if edge else 'dress_hl'),'head')

def cuff_and_shoe(mesh,style):
    for s in (-1,1):
        if style=='stockings':
            rings=[(s*.081,.157,-.026,.036,.044),(s*.081,.151,-.026,.039,.047),
                   (s*.082,.127,-.024,.039,.047),(s*.082,.121,-.024,.036,.044)]
            m.loft(mesh,rings,12,lambda i,j,n:m.solid('apron_sh' if i==3 else 'apron' if i>0 else 'sock'),'shoe')
            continue
        # Mary Jane sole: a beveled sidewall with an inset mid-foot, so
        # the heel remains separate in side view without a second shoe mesh.
        pts=[];uv=[];t=[]
        for i,(y,rx,rz) in enumerate([(.038,.043,.114),(.026,.047,.119),(.005,.047,.118)]):
            for j in range(17):
                a=2*np.pi*j/16
                z=.036+rz*np.cos(a)
                arch=.013*np.exp(-((z+.016)/.029)**2) if i==2 else 0
                pts.append((s*.087+rx*np.sin(a),y+arch,z))
                uv.append(m.solid('dress_hl' if i==0 else 'black2'))
        for i in range(2):
            for j in range(16):
                a=i*17+j;t.extend([(a,a+17,a+1),(a+1,a+17,a+18)])
        mesh.patch(pts,uv,t,m.sync(pts,'shoe'))

def main():
    for style in ('dress','stockings','shoes','headband'):
        mesh=m.Garment()
        if style!='headband':m.clipped_shell(mesh,style)
        if style=='dress':
            projected_panel(mesh);skirt(mesh);new_ruffles(mesh);stand_collar(mesh)
        if style in ('stockings','shoes'):cuff_and_shoe(mesh,style)
        if style=='headband':new_headband(mesh)
        mesh.emit(f'w115_maid_{style}')

if __name__=='__main__':main()
