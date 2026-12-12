"""Morph-fitted layered charcoal sci-fi costume for CharStudio 1.1.5.

All panels are cosmetic meshes. The fabric and armor can be toggled independently.
"""
from argparse import ArgumentParser
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw
from transplant_head import read,mesh,emit,norm

PREFIX='w115_charcoal_'
NAMES=('under_top','under_legs','plate_top','plate_legs','boots')
RES=512
CELL=128
PALETTE={'suit':(48,45,52),'dark':(38,36,42),'seam':(37,34,42),'trim':(65,61,69),
         'plate':(113,108,115),'highlight':(149,143,151),'bevel':(98,92,100),
         'edge':(62,58,65),'strap':(51,48,54),'steel':(159,153,157),'cloth':(82,77,84),
         'sole':(34,33,38),'pouch':(57,52,61),'pouchlight':(74,68,76)}
SWATCH=('suit','dark','seam','trim','plate','highlight','bevel','edge','strap','steel','cloth','sole','pouch','pouchlight')

def rgb(tag):return PALETTE[tag] if isinstance(tag,str) else tag

def tile_uv(tile,u,v):
 x=(tile%4)*CELL+4; y=(tile//4)*CELL+4
 return np.stack(((x+np.clip(u,0,1)*119)/RES,(y+np.clip(v,0,1)*119)/RES),axis=-1)
def flat(tag,n):
 i=SWATCH.index(tag)
 q=((384+16+(i%4)*28)/512,(384+16+(i//4)*28)/512)
 return np.tile(q,(n,1))
def smooth(v,a,b):
 s=np.clip((v-a)/(b-a),0,1)
 return s*s*(3-2*s)
def clip(w,d):
 out=[]
 for a,b in zip(w,np.roll(w,-1,axis=0)):
  da,db=a@d,b@d
  if da>=-1e-7:out.append(a)
  if da*db<-1e-16:out.append(a+(b-a)*(da/(da-db)))
 return out
def fan(n):
 return [(0,j,j+1) for j in range(1,n-1)]

def octagon(cx,cy,w,h, bevel=.19, lean=0):
 x,y=np.array([[-.50+bevel,.50],[.50-bevel,.50],[.50,.50-bevel],[.50,-.50+bevel],
               [.50-bevel,-.50],[-.50+bevel,-.50],[-.50,-.50+bevel],[-.50,.50-bevel]]).T
 return np.column_stack((cx+x*w+y*lean,cy+y*h))

def normalize_n(n):
 m=np.linalg.norm(n,axis=1,keepdims=True)
 return n/np.maximum(1e-8,m)

class Body:
 def __init__(self,record):
  _,self.a,self.t,self.s=record
  self.p=self.a['POSITION'].astype(float)
  self.n=self.a['NORMAL'].astype(float)
  self.x,self.y,self.z=self.p.T
  self.raw=self.a['COLOR_0'][:,0]*288
  self.row=self.a['COLOR_0'][:,1]*700
  _,self.copies=np.unique(self.p.round(6),return_inverse=True,axis=0)
  def welded(values):
   n=np.zeros((self.copies.max()+1,3))
   np.add.at(n,self.copies,values)
   return normalize_n(n)[self.copies]
  self.normal=welded(self.n)
  self.normal_delta={key:welded(self.n+d['NORMAL'])-self.normal for key,d in self.s.items()}
  self.proj={}
 def anchors(self,coords,zone,back=False):
  key=zone,back
  if key not in self.proj:
   xf,yf,zf=(self.p[self.t]).mean(axis=1).T
   raw=self.raw[self.t].mean(axis=1)
   ar=np.abs(xf)
   choices={'torso':(raw<68)&(yf>1.00)&(yf<1.405),
            'legs':(ar<.235)&(yf<1.078)&(yf>-.020),
            'shoulder':(raw>=54)&(raw<112)&(yf>1.11),
            'arms':(raw>=112)&(raw<232)&(yf<1.19)}[zone]
   faces=self.t[choices]
   eps=np.cross(self.p[faces[:,1]]-self.p[faces[:,0]],self.p[faces[:,2]]-self.p[faces[:,0]])
   faces=faces[(eps[:,2]*(-1 if back else 1))>1e-8]
   f=self.p[faces][:,:,:2]
   mats=np.transpose(f[:,1:]-f[:,:1],(0,2,1)); valid=abs(np.linalg.det(mats))>1e-10
   self.proj[key]=(faces[valid],f[valid],np.linalg.inv(mats[valid]))
  faces,f,im=self.proj[key]
  result=[]
  for q in coords:
   w23=np.einsum('nij,nj->ni',im,q-f[:,0])
   w=np.column_stack((1-w23.sum(axis=1),w23))
   seen=np.where(w.min(axis=1)>-1e-8)[0]
   if len(seen):
    depths=np.sum(w[seen]*self.p[faces[seen],2],axis=1)
    j=seen[np.argmin(depths) if back else np.argmax(depths)]
    result.append((faces[j],w[j]))
   else:
    # Free part of a plate overhangs its nearest carrier edge instead
    # of snapping to a different piece of anatomy at an idle extreme.
    best=None
    for i,j in ((0,1),(1,2),(2,0)):
     delta=f[:,j]-f[:,i]
     t=np.clip(((q-f[:,i])*delta).sum(axis=-1)/(np.square(delta).sum(axis=-1)+1e-12),0,1)
     ds=np.square(f[:,i]+t[:,None]*delta-q).sum(axis=-1)
     k=int(ds.argmin())
     if best is None or ds[k]<best[0]:
      ww=np.eye(3)[i]*(1-t[k])+np.eye(3)[j]*t[k]
      best=(ds[k],faces[k],ww)
    result.append((best[1],best[2]))
  return result

class Builder:
 def __init__(self,body,name):
  self.name=PREFIX+name
  self.b=body
  self.p=[];self.u=[];self.tri=[];self.d={key:[] for key in body.s}
 def append(self,xyz,uvs,tri,f,w,offsets,drivers=None):
  n=len(self.p)
  self.p.extend(xyz);self.u.extend(uvs);self.tri.extend((np.asarray(tri)+n).tolist())
  for k,d in self.b.s.items():
   v=np.einsum('ij,ijv->iv',w,d['POSITION'][f])
   v+=np.einsum('ij,ijv->iv',w,self.b.normal_delta[k][f])*offsets[:,None]
   if drivers and k in drivers: v[:,2]=drivers[k]
   self.d[k].extend(v)
 def shell(self,dist,offset,tile=0,arm_mapped=False,plate_wrap=None):
  b=self.b
  off=np.broadcast_to(offset,(len(b.p),))
  lo,hi=np.asarray(b.y)[np.all(np.asarray(dist)>=0,axis=0)].min(),np.asarray(b.y)[np.all(np.asarray(dist)>=0,axis=0)].max()
  for f in b.t:
   w=np.eye(3)
   for cut in dist:
    w=clip(w,np.asarray(cut)[f])
    if len(w)<3:break
   if len(w)<3:continue
   w=np.asarray(w); rest=w@b.p[f];lift=w@off[f]
   q=w@(b.p+b.normal*off[:,None])[f]
   use_arm=arm_mapped and np.mean(b.raw[f])>65
   if plate_wrap is not None:
    low,high=plate_wrap
    mean_front=np.mean(rest[:,2])>.007
    center_d=(min(rest[:,2])+max(rest[:,2]))*.5
    u=.5+(rest[:,2]-center_d)*9.
    v=np.clip((w@b.raw[f]-low)/(high-low),0,1)
    tex=tile+int(not mean_front)
   elif use_arm:
    s=abs(rest[:,0])
    u=.5+(rest[:,2]-.013)*7
    v=(w@b.raw[f]-63)/149
    tex=2+int(np.mean(rest[:,2])<.010)
   else:
    u=.5+rest[:,0]/.49
    v=(hi-rest[:,1])/max(hi-lo,.08)
    tex=tile+int(np.mean(rest[:,2])<.006)
   self.append(q,tile_uv(tex,u,v),fan(len(q)),np.tile(f,(len(q),1)),w,lift)
 def panel(self,outline,zone,tile,rise=.017,wall=.012,back=False,gap=.010,bevel=.78,soft=0,breastplate=False,guard=False):
  p=np.asarray(outline)
  area=np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))
  if (area>0)==back:p=p[::-1]
  ctr=p.mean(axis=0)
  inner=ctr+(p-ctr)*bevel
  n=len(p);h=1 if not back else -1
  chamber=np.r_[p,p,inner,ctr[None]]
  source=self.b.anchors(chamber,zone,back)
  f=np.asarray([t for t,_ in source]); w=np.asarray([v for _,v in source])
  original=np.einsum('ij,ijv->iv',w,self.b.p[f])
  d=np.r_[np.full(n,gap),np.full(n,gap+rise-wall),np.full(n,gap+rise),gap+rise+soft]
  xyz=np.c_[chamber,original[:,2]+h*d]
  drivers=None
  if breastplate:
   # The rigid face of the plate bridges across the breasts, rather
   # than using a fan from the sternum's recess (which exposes fabric).
   q=self.b
   support=(abs(q.x)<.114)&(q.y>1.155)&(q.y<1.31)&(q.z>.06)
   front=q.z[support].max()
   v=chamber[:,1]-ctr[1]
   xyz[n:2*n,2]=front+.018+.20*v[n:2*n]
   xyz[2*n:,2]=front+.026+.18*v[2*n:]
   # Offset all anchoring rows uniformly in projection on the chest
   # slider so the upper chest does not poke through the rigid plate.
   drivers={}
   for k,t in q.s.items():
    if not k.startswith(('Bust','ChestDown','ChestUp')):continue
    sq=t['POSITION'][support,2]
    drivers[k]=(q.z[support]+sq).max()-front
  if guard:
   # This is a flat plate over a curved cloth shell. A front depth
   # sampled over its footprint keeps that shell out of the plate.
   q=self.b
   support=(q.x*np.sign(ctr[0])>0)&(abs(q.x-ctr[0])<np.ptp(p[:,0])*.59)&(abs(q.y-ctr[1])<np.ptp(p[:,1])*.60)&(q.z>0)
   if not support.any():raise ValueError("empty cosmetic guard footprint")
   front=q.z[support].max()
   ring=chamber[:,1]-ctr[1]
   xyz[n:2*n,2]=np.maximum(xyz[n:2*n,2],front+.012+.10*ring[n:2*n])
   xyz[2*n:,2]=np.maximum(xyz[2*n:,2],front+.020+.10*ring[2*n:])
   # Keep the plate coherent as each leg changes shape independently.
   drivers={}
   for k,t in q.s.items():
    sq=t['POSITION'][support,2]
    drivers[k]=(q.z[support]+sq).max()-front
  tu=(chamber[:,0]-p[:,0].min())/max(1e-7,np.ptp(p[:,0]))
  tv=(p[:,1].max()-chamber[:,1])/max(1e-7,np.ptp(p[:,1]))
  uv=tile_uv(tile,tu,tv)
  for i in range(n):
   j=(i+1)%n
   bodyface=[i,j,n+j,n+i]
   bevel=[n+i,n+j,2*n+j,2*n+i]
   skin=[2*n+i,2*n+j,3*n]
   for indices,tex in [(bodyface,flat('bevel' if breastplate else 'edge',4)),(bevel,uv[bevel]),(skin,uv[skin])]:
    self.append(xyz[indices],tex,fan(len(indices)),f[indices],w[indices],np.zeros(len(indices)),drivers)
 def finish(self):
  p=np.asarray(self.p);tri=np.asarray(self.tri)
  def get_norm(q):
   ps=q[tri]
   fn=np.cross(ps[:,1]-ps[:,0],ps[:,2]-ps[:,0])
   n=np.zeros_like(q)
   for c in tri.T:np.add.at(n,c,fn)
   return normalize_n(n)
  q=p[tri]
  active=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)>1e-10
  tri=tri[active]
  N=get_norm(p)
  shape={}
  for k,vals in self.d.items():
   d=np.asarray(vals)
   if np.max(abs(d))>1e-7:shape[k]={'POSITION':d,'NORMAL':get_norm(p+d)-N}
  return self.name,{'POSITION':p,'NORMAL':N,'TEXCOORD_0':np.asarray(self.u)},tri,shape

def art(name,out):
 img=Image.new('RGB',(512,512),rgb('suit'))
 draw=ImageDraw.Draw(img)
 for j,c in enumerate(SWATCH):
  x=384+(j%4)*28;y=384+(j//4)*28
  draw.rectangle((x,y,x+27,y+27),fill=rgb(c))
 def painter(tile):
  dx=tile%4*128;dy=tile//4*128
  def xy(p):
   return [(dx+x,dy+y) for x,y in p]
  def poly(p,c):draw.polygon(xy(p),fill=rgb(c))
  def line(p,c,width=1):draw.line(xy(p),fill=rgb(c),width=width,joint='curve')
  def rect(x,y,w,h,c):poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c)
  def dot(x,y,r,c):draw.ellipse((dx+x-r,dy+y-r,dx+x+r,dy+y+r),fill=rgb(c))
  return poly,line,rect,dot
 if name.startswith('under'):
  for k in range(4):
   p,l,r,d=painter(k)
   r(0,0,127,127,'suit')
   if name=='under_top':
    if k<2:
     l([(64,0),(64,47),(63,91),(62,127)],'seam',2)
     l([(55,11),(37,26),(42,57),(39,86),(45,126)],'dark',2)
     l([(73,11),(91,26),(86,57),(89,86),(83,126)],'dark',2)
     l([(48,3),(64,7),(80,3)],'trim',2)
     l([(49,7),(64,12),(79,7)],'seam',2)
     l([(36,45),(51,50),(64,49),(82,51),(95,44)],'trim')
     l([(49,115),(51,126)],'dark')
     if k==0:
      for y in range(16,116,4):l([(64,y),(65,y)],'trim')
    else:
     l([(24,0),(36,39),(30,67),(29,102),(45,127)],'dark',2)
     l([(97,0),(93,39),(101,67),(105,102),(92,127)],'dark',2)
     l([(8,47),(52,43),(81,43),(120,49)],'trim',1)
     l([(2,116),(122,117)],'dark',2)
   else:
    p([(36,4),(38,40),(51,72),(48,104),(51,127),(58,127),(53,103),(56,70),(44,36),(45,4)],'dark')
    p([(92,4),(91,40),(77,72),(81,104),(78,127),(71,127),(76,103),(72,70),(85,36),(83,4)],'dark')
    l([(64,0),(64,27),(63,33)],'seam',2)
    l([(36,50),(46,60),(49,68)],'trim')
    l([(92,50),(82,60),(79,68)],'trim')
    l([(63,0),(64,8)],'trim')
 elif name=='boots':
  for k in range(2):
   p,l,r,d=painter(k)
   r(0,0,127,127,'dark')
   r(0,3,127,16,'strap');l([(0,16),(127,16)],'trim',3)
   r(0,103,127,24,'sole');l([(0,104),(127,104)],'trim',2)
   if k==0:
    for x in (43,84):
     p([(x-9,22),(x+9,22),(x+11,71),(x+10,90),(x-10,90),(x-11,71)],'suit')
     l([(x-7,25),(x+7,25)],'trim',2)
     l([(x-11,41),(x+11,41)],'dark',2)
     r(x-12,51,24,10,'dark');l([(x-12,53),(x+12,53)],'trim',2)
 else:
  for k in range(15):
   p,l,r,d=painter(k)
   r(0,0,127,127,'edge')
   if k in (0,1,2,3,4,5,6):
    r(10,7,107,113,'bevel')
    p([(16,13),(110,12),(119,30),(116,91),(103,109),(26,111),(12,93),(9,29)],'plate')
    p([(16,13),(112,14),(118,30),(113,43),(13,42),(9,29)],'highlight')
    l([(14,43),(113,43)],'bevel',1)
    l([(25,108),(98,108)],'edge',2)
    if k in (0,2,3,5,6):
     for x in (21,106):
      for y in (26,96):
       d(x,y,3,'edge');d(x-1,y-1,1,'highlight')
    if k==1:
     l([(63,23),(63,94)],'bevel',2)
     for y in (38,48,58):l([(45,y),(82,y)],'edge',2)
    if k==3:
     l([(6,20),(117,20)],'edge',3)
     l([(8,105),(115,105)],'highlight',2)
   elif k in (7,8,9,10,11):
    r(0,1,127,126,'edge');r(9,12,110,101,'pouch')
    r(9,12,110,34,'pouchlight')
    l([(10,44),(115,44)],'dark',4)
    r(55,35,19,29,'dark')
    l([(10,16),(10,105),(116,105),(116,15)],'trim',2)
    d(64,54,4,'steel')
    if k==10:
     r(0,0,127,127,'strap');r(9,7,109,110,'steel');r(22,20,83,84,'bevel');r(37,30,57,61,'edge')
   else:
    silver=name=='plate_legs' and k in (13,14)
    r(0,0,127,127,'cloth' if silver else 'strap')
    l([(0,12),(127,12)],'steel' if silver else 'trim',2)
    l([(0,115),(127,115)],'dark',4)
    for x in range(7,127,19 if silver else 29):l([(x,17),(x,111)],'bevel' if silver else 'trim')
 img.save(out/(PREFIX+name+'.png'),optimize=True)

def sculpt(B,name):
 obj=Builder(B,name)
 x,y,z,r=B.x,B.y,B.z,B.raw; a=np.abs(x)
 if name=='under_top':
  arm=smooth(r,52,78)
  obj.shell((np.maximum(y-1.034,(arm-.50)*.28),1.418-y,210-r),
            .009+.002*smooth(y,1.337,1.378),arm_mapped=True)
 elif name=='under_legs':
  obj.shell((y-.135,1.061-y,.223-a),.009)
 elif name=='boots':
  pad=.014+.015*(1-smooth(y,.009,.059))+.010*smooth(y,.14,.175)
  obj.shell((.205-y,.218-a),pad)
 elif name=='plate_top':
  # Two torso pieces: visibly separate upper shell and a lower bridge.
  obj.panel(octagon(0,1.220,.213,.150,.16), 'torso',0,.024,.014,gap=.012,bevel=.90,soft=.008,breastplate=True)
  obj.panel(octagon(0,1.144,.129,.062,.17),'torso',4,.015,.011,gap=.014,bevel=.83)
  # Back carrier under the side harness, with one central slim panel.
  obj.panel(octagon(0,1.226,.158,.153,.2),'torso',11,.009,.006,back=True,gap=.013,bevel=.90,soft=.002)
  # These shaped rings wrap the entire upper arm and move with both
  # standing postures instead of floating in front of the deltoid.
  obj.shell((r-43.,93.-r,y-1.222),.029+.019*smooth(y,1.232,1.292),tile=2,plate_wrap=(43,93))
  obj.shell((r-145.,205.-r,1.13-y,y-.856),.029+.010*smooth(r,151,172),tile=2,plate_wrap=(145,205))
  for side in (-1,1):
   obj.panel(octagon(side*.180,1.303,.105,.113,.15,side*-.032),'shoulder',2,.021,.012,gap=.036,bevel=.80,soft=.004)
   obj.panel(octagon(side*.175,1.306,.105,.103,.14,side*-.034),'shoulder',2,.019,.012,back=True,gap=.032,bevel=.80,soft=.004)
   obj.panel(octagon(side*.078,1.333,.050,.127,.10,side*.032),'torso',11,.010,.006,gap=.015,bevel=.9)
   obj.panel(octagon(side*.085,1.347,.048,.047,.16,side*.012),'torso',10,.015,.010,gap=.021,bevel=.92)
   obj.panel(octagon(side*.091,1.155,.049,.101,.10,side*.003),'torso',11,.008,.006,gap=.014,bevel=.91)
   obj.panel(octagon(side*.082,1.321,.044,.104,.12,-side*.020),'torso',11,.010,.006,back=True,gap=.017,bevel=.90)
 elif name=='plate_legs':
  obj.shell((y-1.003,1.058-y,.220-a),.023,tile=12)
  obj.shell((y-.778,.819-y,.212-a),.020,tile=13)
  obj.shell((y-.514,.564-y,.188-a),.016,tile=12)
  obj.panel(octagon(.0,1.030,.061,.055,.07),'legs',10,.017,.010,gap=.026,bevel=.86)
  obj.panel(octagon(.0,1.030,.136,.054,.10),'legs',9,.013,.009,back=True,gap=.024,bevel=.86)
  for side in (-1,1):
   obj.panel(octagon(side*.127,.766,.075,.146,.11,side*.009),'legs',7,.029,.015,gap=.020,bevel=.90)
   obj.panel(octagon(side*.092,.957,.073,.117,.13,-side*.025),'legs',8,.023,.014,gap=.020,bevel=.90)
   obj.panel(octagon(side*.091,.540,.108,.141,.22,side*.006),'legs',5,.025,.013,gap=.015,bevel=.85,soft=.009,guard=True)
   obj.panel(octagon(side*.085,.091,.084,.082,.16,side*.002),'legs',6,.019,.013,gap=.033,bevel=.87,guard=True)
   obj.panel(octagon(side*.081,.221,.092,.133,.15,side*.002),'legs',6,.023,.014,gap=.019,bevel=.89,guard=True)
   obj.panel(octagon(side*.085,1.017,.057,.063,.14,side*.003),'legs',9,.016,.010,back=True,gap=.023,bevel=.83)
 return obj.finish()

def build(assets,out):
 out.mkdir(parents=True,exist_ok=True)
 B=Body(mesh(read(assets,'female_body')))
 for name in NAMES:
  art(name,out)
  m=sculpt(B,name)
  a=m[0]
  emit(out,a,[m],True)
  f=out/(a+'.gltf')
  doc=json.loads(f.read_text())
  doc['images']=[{'uri':a+'.png'}]
  doc['textures']=[{'source':0,'sampler':0}]
  doc['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
  doc['materials'][0]['name']='Charcoal costume'
  f.write_text(json.dumps(doc,separators=(',',':'))+'\n')
  print(f'{a}: {len(m[2])} triangles; {len(m[3])} relevant morphs')

if __name__=='__main__':
 p=ArgumentParser(description=__doc__)
 p.add_argument('assets',type=Path)
 p.add_argument('output',type=Path,nargs='?')
 a=p.parse_args();build(a.assets,a.output or a.assets)
