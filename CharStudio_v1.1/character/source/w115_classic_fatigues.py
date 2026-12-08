"""Field Fatigues: olive field clothes and cosmetic charcoal service webbing."""
from argparse import ArgumentParser
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw
from transplant_head import mesh,read,emit
import w115_charcoal as rig

PRE='w115_classic_fatigues_'
KEYS=('top','pants','boots')
COL={'suit':'#6a6b54','dark':'#48483c','seam':'#525341','trim':'#838370','plate':'#555258',
     'highlight':'#858286','bevel':'#646166','edge':'#333239','strap':'#3f3d42','steel':'#636066',
     'cloth':'#74745b','sole':'#27272c','pouch':'#424147','pouchlight':'#57545b','key':'#36353a',
     'olive_hi':'#8d8b73','olive_lo':'#5c5b49','olive':'#6b6b55','light_cloth':'#a3a096','shadow':'#776f68'}

def art(key,out):
 img=Image.new('RGB',(512,512),COL['suit'])
 d=ImageDraw.Draw(img)
 for j,tag in enumerate(rig.SWATCH):
  x=384+(j%4)*28;y=384+(j//4)*28
  d.rectangle((x,y,x+27,y+27),fill=COL[tag])
 def chart(n):
  x,y=(n%4)*128,(n//4)*128
  def verts(q):return [(x+a,y+b) for a,b in q]
  def p(q,c):d.polygon(verts(q),fill=COL[c])
  def l(q,c,w=1):d.line(verts(q),fill=COL[c],width=w,joint='curve')
  def r(a,b,w,h,c):p([(a,b),(a+w,b),(a+w,b+h),(a,b+h)],c)
  def o(a,b,t,c):d.ellipse((x+a-t,y+b-t,x+a+t,y+b+t),fill=COL[c])
  return p,l,r,o
 for n in range(15):
  p,l,r,o=chart(n)
  if key=='top' and n<4:
   r(0,0,127,127,'suit')
   if n<2:
    p([(0,87),(29,75),(32,123),(0,127)],'olive_lo')
    p([(127,87),(98,75),(95,123),(127,127)],'olive_lo')
    l([(50,1),(42,13),(52,31),(63,23)],'dark',2)
    l([(77,1),(85,13),(75,31),(64,23)],'dark',2)
    if n==0:
     r(61,14,6,111,'dark');l([(63,15),(63,125)],'olive_hi',2)
     for y in range(22,120,4):l([(64,y),(67,y)],'trim')
     r(61,20,8,8,'steel')
     for x in (38,75):
      r(x,42,19,39,'olive_lo');r(x+2,43,16,33,'olive')
      r(x,42,20,7,'cloth');o(x+10,50,2,'olive_hi')
     l([(22,95),(47,103),(57,100)],'olive_lo',2)
     l([(106,95),(80,104),(70,100)],'olive_lo',2)
    else:
     l([(63,18),(63,127)],'seam',2)
     l([(24,40),(43,46),(63,43),(85,46),(104,40)],'seam',2)
     l([(42,49),(38,79),(48,118)],'olive_lo',3)
     l([(85,49),(89,79),(79,118)],'olive_lo',3)
    r(0,118,127,9,'dark');l([(0,120),(127,120)],'trim')
   else:
    p([(0,43),(45,48),(68,60),(127,59),(127,68),(56,67),(25,55),(0,52)],'olive_lo')
    l([(9,11),(21,41),(15,82),(23,126)],'dark',2)
    l([(120,11),(106,38),(110,66),(98,103),(101,127)],'olive_hi',1)
    r(0,106,127,21,'dark');r(0,107,127,9,'cloth');l([(0,117),(127,117)],'trim')
    # Reflective-looking pale sleeve patch, no insignia.
    p([(40,16),(84,15),(83,30),(66,39),(44,31)],'light_cloth');l([(46,19),(81,18)],'shadow')
  elif key=='pants' and n<2:
   r(0,0,127,127,'olive')
   r(0,4,127,9,'dark')
   l([(64,7),(64,21),(60,30)],'dark',2)
   for x in (32,96):
    l([(x,8),(x+3,37),(x+3,71),(x-4,101),(x,123)],'olive_lo',2)
    l([(x+12,9),(x+9,38),(x+9,70),(x+1,101),(x+4,121)],'cloth',1)
    for y in (70,88,107):l([(x-13,y),(x+8,y+3),(x+19,y-1)],'olive_lo',2)
   if n==1:
    r(29,18,26,12,'olive_lo');r(73,18,27,12,'olive_lo')
    l([(29,18),(55,18)],'trim');l([(73,18),(100,18)],'trim')
  elif key=='boots' and n<2:
   r(0,0,127,127,'strap')
   r(0,106,127,21,'sole');l([(0,109),(127,109)],'bevel',2)
   r(0,5,127,22,'key');l([(0,7),(127,7)],'plate',4)
   for x in (43,85):
    p([(x-10,29),(x+10,29),(x+11,77),(x+7,95),(x-8,95),(x-11,77)],'edge')
    l([(x-5,28),(x-5,84),(x-9,96)],'bevel')
    for y in range(35,82,8):l([(x-6,y),(x+6,y)],'plate',2)
    l([(x-14,96),(x,91),(x+14,96)],'trim')
  elif n in (4,5,6,7):
   r(0,0,127,127,'edge')
   r(10,8,107,110,'bevel' if n!=6 else 'olive_lo')
   if n==4:
    r(13,13,102,98,'strap');l([(23,11),(23,114)],'plate',2);l([(104,11),(104,114)],'plate',2)
    for x in (37,55,74,92):l([(x,17),(x,108)],'bevel')
    for y in (25,54,86):l([(20,y),(107,y)],'key')
   elif n==5:
    p([(19,12),(108,12),(119,29),(113,94),(102,109),(24,112),(12,90),(9,27)],'plate')
    p([(19,12),(109,12),(118,31),(112,46),(14,43),(9,27)],'bevel')
    l([(16,41),(110,43)],'highlight',2)
    for x in (19,110):o(x,41,3,'edge');o(x-1,40,1,'highlight')
   elif n==6:
    r(10,7,107,111,'olive_lo');r(13,13,102,98,'olive');r(12,13,105,30,'cloth')
    l([(12,43),(114,43)],'dark',3);l([(15,20),(113,20)],'trim',2)
    l([(16,44),(16,107),(112,107),(112,47)],'olive_hi',1);o(63,32,4,'olive_lo')
   else:
    r(12,13,103,98,'pouch');r(11,13,105,34,'pouchlight')
    l([(12,47),(116,47)],'dark',4)
    for x in (42,83):
     r(x-4,19,8,70,'strap');r(x-7,42,15,19,'bevel');r(x-4,45,8,13,'key')
    l([(16,16),(16,109),(112,109),(112,16)],'plate',2)
  elif n in (8,9,10):
   r(0,0,127,127,'edge');r(10,8,107,111,'strap')
   l([(10,22),(116,22)],'bevel',2);l([(10,107),(116,107)],'key',2)
   if n==8:
    r(9,8,108,111,'plate');r(20,19,88,89,'bevel');r(35,33,57,60,'key')
    l([(14,15),(113,15)],'highlight',3)
   for x in (26,48,70,92,112):l([(x,24),(x,104)],'bevel')
  elif n in (11,12):
   r(0,0,127,127,'strap');r(6,12,116,102,'key')
   l([(0,17),(127,17)],'bevel',3);l([(0,102),(127,102)],'plate',2)
   for x in (28,52,76,100):l([(x,17),(x,102)],'plate')
  else:
   r(0,0,127,127,'light_cloth')
   l([(7,18),(121,18)],'shadow',2);l([(7,109),(121,109)],'shadow',2)
 img.save(out/(PRE+key+'.png'),optimize=True)

def webbing(o,centerlines,side,back=False):
 """Follow both chest and rear smooth harness runs with full morph binding."""
 q=[]
 path=np.asarray(centerlines)
 fine=np.vstack([a+(b-a)*t for a,b in zip(path[:-1],path[1:]) for t in (0.,.25,.50,.75)]+[path[-1]])
 for cx,cy,w in fine:
  q.extend([((cx-w*.5)*side,cy),((cx+w*.5)*side,cy)])
 q=np.asarray(q)
 b=o.b
 anchors=b.anchors(q,'torso',back=back)
 f=np.asarray([tr for tr,v in anchors]); w=np.asarray([v for tr,v in anchors])
 rest=np.einsum('ij,ijv->iv',w,b.p[f])
 sign=-1 if back else 1
 lift=.020 if back else .030
 outer=np.c_[q,rest[:,2]+sign*(lift+.015)]
 inner=np.c_[q,rest[:,2]+sign*lift]
 n=len(q)
 xyz=np.r_[outer,inner]
 fs=np.r_[f,f];ws=np.r_[w,w]
 v=(q[:,1].max()-q[:,1])/np.ptp(q[:,1])
 uv=rig.tile_uv(4,np.tile([.12,.88],n//2),v)
 ua=np.r_[uv,rig.flat('edge',n)]
 faces=[]
 for i in range(0,n-2,2):
  faces.extend([(i,i+1,i+2),(i+2,i+1,i+3)])
  faces.extend([(i,i+2,n+i),(n+i,i+2,n+i+2),(i+1,n+i+1,i+3),(n+i+1,n+i+3,i+3)])
 faces.extend([(0,n,1),(1,n,n+1),(n-2,n-1,2*n-2),(2*n-2,n-1,2*n-1)])
 faces=np.asarray(faces)
 if (side<0)!=back:faces=faces[:,::-1]
 o.append(xyz,ua,faces,fs,ws,np.zeros(len(xyz)))

def build_costume(b,key):
 o=rig.Builder(b,key);o.name=PRE+key
 x,y,z,r=b.x,b.y,b.z,b.raw
 a=abs(x); S=rig.smooth
 shape=rig.octagon
 if key=='top':
  arm=S(r,42,70)
  cuffs=S(r,185,199)
  sleeves=S(r,79,109)*(1-S(r,178,192))
  peplum=S(y,.974,.990)*(1-S(y,1.039,1.105))
  # Ordinarily there is a high-collar zipper jacket with softer sleeves.
  # Moderate allowance keeps the field suit distinct from the armored suit.
  allowance=.013+.013*sleeves+.011*cuffs+.009*peplum
  o.shell((np.maximum(y-.970,(arm-.46)*.31),1.413-y,213.-r),
          allowance,arm_mapped=True)
  o.shell((r-58,87.-r,y-1.249,a-.123),.029,tile=13,plate_wrap=(58,87))
  front=[(.056,1.081,.043),(.064,1.13,.042),(.082,1.175,.038),(.095,1.206,.039),
         (.108,1.238,.035),(.101,1.273,.033),(.096,1.304,.034),(.091,1.339,.040),(.094,1.375,.042)]
  rear=[(.073,1.08,.035),(.074,1.142,.035),(.080,1.187,.040),(.092,1.239,.034),
        (.102,1.287,.036),(.095,1.332,.040),(.097,1.376,.042)]
  f=np.asarray(front)
  center=np.interp(y,f[:,1],f[:,0])
  width=np.interp(y,f[:,1],f[:,2])
  # Cut the front webbing on the exact related body triangles rather than
  # chord across the curved top. This prevents gaps under bust morphs.
  o.shell((y-f[:,1].min(),f[:,1].max()-y,width*.52-abs(a-center),z-.003,65-r),
          allowance+.021,tile=4)
  for s in (-1,1):
   webbing(o,rear,s,True)
   o.panel(shape(s*.090,1.330,.056,.069,.14,s*.008),'torso',4,.018,.010,gap=.033,bevel=.85)
   o.panel(shape(s*.089,1.196,.052,.080,.16,s*.031),'torso',4,.016,.011,gap=.040,bevel=.89)
   o.panel(shape(s*.092,1.331,.048,.072,.16,s*.008),'torso',4,.010,.007,
           gap=.029,bevel=.85,back=True)
  o.panel(shape(.0,1.127,.144,.056,.15),'torso',9,.017,.010,gap=.027,bevel=.9)
  o.panel(shape(.0,1.237,.151,.059,.12),'torso',4,.014,.010,gap=.022,
          bevel=.90,back=True)
 elif key=='pants':
  # Fabric blousing gives the angular, practical above-boot profile.
  calf=S(y,.200,.320)*(1-S(y,.425,.513))
  patch=S(y,.66,.73)*(1-S(y,.92,1.026))
  o.shell((y-.240,1.078-y,.231-a),.014+.021*calf+.010*patch)
  o.shell((y-1.020,1.086-y,.231-a),.033,tile=11)
  o.shell((y-.496,.578-y,.202-a),.020,tile=11)
  o.panel(shape(0,1.054,.080,.060,.08),'legs',8,.019,.010,gap=.038,bevel=.92)
  o.panel(shape(0,1.055,.168,.062,.12),'legs',9,.017,.010,gap=.035,bevel=.92,back=True)
  for s in (-1,1):
   o.panel(shape(s*.112,.995,.085,.123,.12,-s*.020),'legs',7,.022,.015,gap=.034,bevel=.88,soft=.004)
   o.panel(shape(s*.129,.799,.095,.159,.10,s*.005),'legs',6,.022,.016,gap=.028,bevel=.86,soft=.003)
   o.panel(shape(s*.137,.797,.074,.146,.14,-s*.013),'legs',6,.018,.014,gap=.026,bevel=.87,back=True)
   o.panel(shape(s*.092,.536,.102,.130,.20,s*.002),'legs',5,.026,.015,gap=.019,bevel=.87,soft=.008,guard=True)
 elif key=='boots':
  outsole=1-S(y,.016,.065); cuff=S(y,.224,.252)*(1-S(y,.274,.3))
  o.shell((.311-y,.235-a),.015+.017*outsole+.010*cuff)
 return o.finish()

def build(assets,out):
 out.mkdir(parents=True,exist_ok=True)
 body=rig.Body(mesh(read(assets,'female_body')))
 for key in KEYS:
  shape=build_costume(body,key); name=shape[0]
  emit(out,name,[shape],True)
  art(key,out)
  f=out/(name+'.gltf')
  doc=json.loads(f.read_text())
  doc['images']=[{'uri':name+'.png'}];doc['textures']=[{'source':0,'sampler':0}]
  doc['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
  doc['materials'][0]['name']='Olive field fabric'
  f.write_text(json.dumps(doc,separators=(',',':'))+'\n')
  print(name,len(shape[2]),'triangles;',len(shape[3]),'morph targets')
if __name__=='__main__':
 p=ArgumentParser(description=__doc__)
 p.add_argument('assets',type=Path);p.add_argument('out',type=Path,nargs='?')
 o=p.parse_args();build(o.assets,o.out or o.assets)
