"""Beveled olive and slate-tan Patrol costume for CharStudio's female rig."""
from argparse import ArgumentParser
from pathlib import Path
import itertools
import json
import numpy as np
from PIL import Image, ImageDraw
from transplant_head import read,mesh,emit,norm
import w115_charcoal as rig

NAMES=('w115_armor_top','w115_armor_pants','w115_armor_boots','w115_armor_helmet')
W=512
PAL={
 'suit':'#423f43','dark':'#39363b','seam':'#38363a','trim':'#81766b',
 'plate':'#9d8d7e','highlight':'#baa798','bevel':'#827368','edge':'#605650',
 'strap':'#534c45','steel':'#baa9a1','cloth':'#626048','sole':'#343037',
 'pouch':'#918171','pouchlight':'#a28e7c','olive':'#746e58','olive_hi':'#8e836b',
 'olive_sh':'#5c5748','tan':'#a48f80','glove':'#3e393a','thread':'#9a8a7d',
 'offwhite':'#b8a6a0','amber':'#a86752','depth':'#403a3b',
}
def paint(name,out):
 img=Image.new('RGB',(W,W),PAL['suit'])
 d=ImageDraw.Draw(img)
 for j,tag in enumerate(rig.SWATCH):
  x=384+(j%4)*28;y=384+(j//4)*28
  d.rectangle([x,y,x+27,y+27],fill=PAL[tag])
 def chart(tile):
  dx=(tile%4)*128;dy=(tile//4)*128
  pix=lambda vs:[(dx+x,dy+y) for x,y in vs]
  def poly(v,color):d.polygon(pix(v),fill=PAL[color])
  def line(v,color,w=1):d.line(pix(v),fill=PAL[color],width=w,joint='curve')
  def rect(x,y,w,h,color):poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],color)
  def dot(x,y,r,color):d.ellipse((dx+x-r,dy+y-r,dx+x+r,dy+y+r),fill=PAL[color])
  return poly,line,rect,dot
 for slot in range(15):
  p,l,r,o=chart(slot)
  if name.endswith('top') and slot in (0,1,2,3):
   r(0,0,127,127,'suit')
   if slot<2:
    l([(64,0),(64,26),(64,96),(64,125)],'seam',2)
    l([(27,13),(43,33),(44,66),(39,88),(39,122)],'dark',2)
    l([(100,13),(84,33),(83,66),(88,88),(90,122)],'dark',2)
    l([(50,3),(64,7),(78,3)],'strap',2)
    if slot==0:
     for x in (58,70):o(x,11,2,'amber')
     for y in range(27,114,6):l([(64,y),(65,y)],'trim')
   else:
    l([(20,0),(29,28),(27,73),(45,126)],'dark',2)
    l([(102,0),(94,28),(97,71),(83,127)],'dark',2)
    l([(10,51),(64,44),(116,50)],'trim')
  elif name.endswith('pants') and slot in (0,1):
   r(0,0,127,127,'olive')
   p([(0,0),(127,0),(127,26),(96,27),(73,42),(64,53),(54,43),(30,30),(0,30)],'suit')
   if slot==0:
    l([(64,3),(64,44)],'seam',2)
    l([(22,25),(39,36),(56,48)],'thread',2)
    l([(105,25),(89,36),(70,48)],'thread',2)
    for j in (41,85):
     l([(j-9,49),(j-8,81),(j-2,121)],'olive_sh')
     l([(j+10,49),(j+8,78),(j+5,116)],'olive_sh',2)
     l([(j,87),(j+5,104),(j+3,126)],'olive_hi')
    for y in (63,66):l([(25,y),(104,y)],'olive_sh')
   else:
    l([(64,0),(64,41)],'seam',2)
    l([(32,45),(36,71),(33,96),(38,126)],'olive_sh',2)
    l([(96,45),(92,71),(95,96),(88,126)],'olive_sh',2)
  elif name.endswith('boots') and slot<2:
   r(0,0,127,127,'tan')
   r(0,111,127,16,'sole')
   l([(0,109),(127,109)],'bevel',3)
   r(0,4,127,19,'bevel')
   l([(0,5),(127,5)],'highlight',3);l([(0,18),(127,18)],'plate',2)
   if slot==0:
    for x in (42,85):
     r(x-5,26,10,58,'dark')
     l([(x-6,27),(x-7,81)],'highlight',2);l([(x+6,27),(x+7,81)],'bevel',2)
     for y in (88,94,99):l([(x-15,y),(x,y-3),(x+15,y)],'bevel',2)
   else:
    l([(39,26),(38,102)],'bevel',2);l([(91,26),(90,104)],'bevel',2)
  elif slot in (4,5,6,7,8):
   par=slot==6
   r(0,0,127,127,'edge')
   r(10,8,107,111,'olive_sh' if par else 'bevel')
   p([(19,10),(103,10),(119,23),(118,87),(101,111),(28,111),(12,88),(9,25)],'olive' if par else 'plate')
   p([(18,10),(105,10),(117,23),(116,37),(13,37),(9,25)],'olive_hi' if par else 'highlight')
   l([(15,38),(62,42),(112,38)],'bevel' if not par else 'olive_sh',2)
   l([(22,101),(64,94 if slot==4 else 100),(105,101)],'edge',2)
   if slot in (4,5):
    l([(63,11),(63,106)],'bevel',2)
    l([(12,49),(44,52),(63,51),(84,53),(116,47)],'highlight',2)
    l([(13,53),(61,56),(114,51)],'bevel')
   else:
    for x in (24,104):
     o(x,28,3,'edge');o(x-1,27,1,'highlight')
  elif slot in (9,10,11,12):
   r(0,0,127,127,'strap')
   if slot==10:
    r(15,12,97,106,'steel');r(22,20,81,90,'bevel');r(38,32,50,64,'dark')
   elif slot==11:
    r(3,4,122,118,'pouch')
    r(9,8,111,98,'pouchlight');r(13,16,103,29,'highlight')
    l([(13,40),(115,40)],'edge',3)
    for x in (42,86):
     r(x-8,39,15,57,'bevel');r(x-6,43,11,42,'plate')
     o(x,57,3,'edge')
    l([(64,21),(64,107)],'bevel',2)
   elif slot==12:
    r(8,5,111,113,'olive_sh');r(11,10,106,104,'olive')
    r(12,15,101,27,'olive_hi');l([(12,44),(114,44)],'olive_sh',3);o(67,32,4,'edge')
   else:
    l([(6,20),(120,20)],'trim',2);l([(6,107),(120,107)],'dark',3)
    for x in range(14,119,20):l([(x,25),(x,100)],'trim')
  else:
   cream=slot==13
   r(0,0,127,127,'offwhite' if cream else 'tan')
   r(0,17,127,16,'bevel' if cream else 'highlight')
   r(0,83,127,15,'bevel' if cream else 'edge')
   if cream:
    r(75,28,7,58,'amber');r(65,53,28,7,'amber')
 if name.endswith('helmet'):
  paint_helmet(img)
 img.save(out/(name+'.png'),optimize=True)

def paint_helmet(img):
 d=ImageDraw.Draw(img)
 p=lambda q,c:d.polygon(q,fill=PAL[c])
 l=lambda q,c,w=2:d.line(q,fill=PAL[c],width=w,joint='curve')
 d.rectangle((0,0,511,511),fill=PAL['plate'])
 for i in range(8):
  x=i*64
  p([(x,52),(x+32,112),(x+64,52),(x+64,412),(x+32,472),(x,406)],'bevel' if i%2 else 'plate')
  l([(x+2,63),(x+21,120),(x+26,390),(x+8,439)],'highlight')
 d.rectangle((0,410,511,511),fill=PAL['edge'])
 d.rectangle((0,416,511,455),fill=PAL['bevel'])
 l([(0,418),(511,418)],'highlight',4)
 for c in (0,512):
  p([(c-54,218),(c-24,189),(c+24,189),(c+54,218),(c+43,330),(c,364),(c-42,330)],'bevel')
  p([(c-45,225),(c-21,201),(c+21,201),(c+45,225),(c+37,323),(c,352),(c-37,323)],'plate')
  l([(c,212),(c,343)],'highlight',4)
 d.rectangle((444,24,503,110),fill=PAL['highlight'])
 d.rectangle((444,115,503,192),fill=PAL['bevel'])

def sculpt(b,name):
 slot=name.rsplit('_',1)[-1]
 o=rig.Builder(b,slot);o.name=name
 x,y,z,r=b.x,b.y,b.z,b.raw; a=abs(x)
 sm=rig.smooth
 R=rig.octagon
 if slot=='top':
  sleeves=sm(r,52,78)
  # Sleeved charcoal liner. Fold the lower edge behind the utility belt.
  o.shell((np.maximum(y-1.039,(sleeves-.49)*.30),1.416-y,208-r),
          .010+.002*sm(y,1.327,1.380),arm_mapped=True)
  # Slightly tapered, barrel-like central protection with a thinner lower bib.
  o.panel(R(0,1.225,.226,.169,.175),'torso',4,.023,.014,gap=.012,
          bevel=.88,soft=.007,breastplate=True)
  o.panel(R(0,1.150,.131,.063,.15),'torso',5,.016,.011,gap=.017,bevel=.83)
  o.panel(R(0,1.226,.163,.157,.15),'torso',5,.015,.010,
          back=True,gap=.018,bevel=.86,soft=.003)
  # Olive panels wrap from clavicle to rear of each deltoid.
  o.shell((r-44.,95-r,y-1.225),.023+.018*sm(y,1.235,1.29),tile=6,plate_wrap=(44,95))
  for s in (-1,1):
   o.panel(R(s*.173,1.306,.101,.114,.15,-s*.031),'shoulder',6,.012,.011,gap=.034,bevel=.85)
   o.panel(R(s*.171,1.304,.102,.107,.15,-s*.025),'shoulder',6,.013,.011,
           gap=.033,bevel=.87,back=True)
   o.panel(R(s*.075,1.339,.046,.102,.12,s*.025),'torso',9,.012,.008,gap=.014,bevel=.89)
   o.panel(R(s*.085,1.344,.049,.043,.10,s*.022),'torso',7,.016,.008,gap=.024,bevel=.89)
   o.panel(R(s*.081,1.302,.049,.108,.13,-s*.017),'torso',9,.009,.007,gap=.013,back=True)
  # Wrap full bracers; asymmetrical armbands and a crisp pale patch.
  bracers=(r-148.,207-r,1.140-y,y-.843)
  o.shell(bracers,.024+.012*sm(r,158,178),tile=7,plate_wrap=(148,207))
  # Smaller cuff end caps, an accent separate from the slate bracer.
  o.shell((r-191.,208-r,y-.838),.037,tile=8,plate_wrap=(191,208))
  o.shell((r-100.,119-r,x),.027,tile=13,plate_wrap=(100,119))
  o.shell((r-103.,124-r,-x),.022,tile=7,plate_wrap=(103,124))
 elif slot=='pants':
  ytop=1.063
  # Quiet dark gusset with olive hips/calves; cut short into the tall boot.
  calf=sm(y,.224,.326)*(1-sm(y,.444,.525))
  o.shell((y-.214,ytop-y,.233-a),.012+.010*calf)
  o.shell((y-1.004,1.064-y,.227-a),.032,tile=9)
  o.shell((y-.514,.573-y,.179-a),.019,tile=9)
  o.panel(R(0,1.031,.074,.056,.10),'legs',10,.015,.010,gap=.033,bevel=.91)
  o.panel(R(0,1.026,.142,.059,.14),'legs',11,.016,.010,back=True,gap=.035,bevel=.90)
  for s in (-1,1):
   # Two distinct pocket scales: sand hip carriers catch the light, but
   # low thigh bellow pockets stay in the olive cloth palette.
   o.panel(R(s*.108,.962,.091,.125,.11,-s*.027),'legs',11,.026,.016,gap=.023,bevel=.91,soft=.003)
   o.panel(R(s*.129,.782,.072,.168,.14,s*.013),'legs',12,.017,.012,gap=.020,bevel=.86,soft=.002)
   o.panel(R(s*.099,.881,.054,.088,.10,-s*.006),'legs',12,.016,.010,
           gap=.021,back=True,bevel=.87)
   o.panel(R(s*.090,.535,.100,.145,.21,s*.002),'legs',8,.024,.013,
           gap=.010,bevel=.88,soft=.006,guard=True)
 elif slot=='boots':
  # Tall ankle boots rather than a single stocking: toe and heel are
  # wider, with front strip and solid projecting cuff.
  outsole=1-sm(y,.016,.057)
  cuff=sm(y,.239,.273)*(1-sm(y,.304,.324))
  o.shell((.320-y,.208-a),.014+.019*outsole+.010*cuff)
 return o.finish()

def helmet():
 p=[];u=[];t=[]
 SEG=16
 rings=[(1.492,.114,.138),(1.505,.123,.151),(1.523,.126,.155),(1.548,.120,.149),
        (1.607,.115,.137),(1.654,.094,.115),(1.695,.064,.081),(1.727,.015,.020)]
 def course(y,rx,rz,level):
  for j in range(SEG+1):
   th=j*2*np.pi/SEG; sx=np.sin(th); c=np.cos(th)
   # External brim comes forward above brows, drops over the temples.
   drop=(.053*max(0,c)-.008*max(0,-c))*max(0,1-level*.28)
   flare=(.004 if level in (1,2) else 0.)*abs(sx)**3
   p.append((sx*(rx+flare),y+drop,.012+c*rz))
   u.append((j/SEG,1.-(level+.3)/(len(rings)+.2)))
 # First arc is the colored underside, not a punched hole; subsequent
 # outer layers step outward and then up to keep the shell faceted.
 for i,args in enumerate(rings):course(*args,i)
 for row,j in itertools.product(range(len(rings)-1),range(SEG)):
  a=row*(SEG+1)+j;k=a+SEG+1
  t.extend([(a,a+1,k),(a+1,k+1,k)])
 cap=len(p);p.append((0,1.730,.012));u.append((.5,.005))
 for j in range(SEG):t.append(((len(rings)-1)*(SEG+1)+j,(len(rings)-1)*(SEG+1)+j+1,cap))
 p=np.asarray(p);t=np.asarray(t);u=np.asarray(u)
 face=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]])
 if (face*(p[t].mean(axis=1)-(0,1.582,.012))).sum()<0:t=t[:,::-1];face=-face
 nx=np.zeros_like(p)
 for q in t.T:np.add.at(nx,q,face)
 normal=norm(nx)
 # Raised centered ornamental chevron, separate bevel visible in profile.
 # Stay above eye line and avoid extending the cap rim into the brow area.
 emblem=np.array([[-.026,1.614,.144],[-.027,1.585,.157],[0,1.564,.168],
                 [.027,1.585,.157],[.026,1.614,.144],[.011,1.604,.153],
                 [0,1.592,.162],[-.011,1.604,.153]])
 v=emblem.copy();v[:,2]+=.009
 start=len(p)
 p=np.r_[p,emblem,v]
 u=np.r_[u,np.tile([[.91,.309]],(len(emblem),1)),np.tile([[.91,.174]],(len(v),1))]
 normal=np.r_[normal,np.tile([[0.,0.,1.]],(2*len(v),1))]
 dims=len(v)
 for j in range(dims):
  k=(j+1)%dims
  t=np.r_[t,[[start+j,start+k,start+dims+k],[start+j,start+dims+k,start+dims+j]]]
 t=np.r_[t,np.array([(0,j,j+1) for j in range(1,dims-1)])[:,::-1]+start+dims]
 shapes={k:{'POSITION':np.broadcast_to([0,d,0],p.shape).copy(),'NORMAL':np.zeros_like(p)}
         for k,d in [('HeightPlus',.22),('HeightMinus',-.18)]}
 return 'w115_armor_helmet',dict(POSITION=p,NORMAL=normal,TEXCOORD_0=u),t,shapes

def build(assets,out):
 out.mkdir(parents=True,exist_ok=True)
 b=rig.Body(mesh(read(assets,'female_body')))
 for name in NAMES:
  m=helmet() if name.endswith('helmet') else sculpt(b,name)
  paint(name,out)
  emit(out,name,[m],True)
  f=out/(name+'.gltf')
  doc=json.loads(f.read_text())
  doc['images']=[{'uri':name+'.png'}];doc['textures']=[{'source':0,'sampler':0}]
  doc['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
  doc['materials'][0]['name']='Olive patrol costume'
  doc['materials'][0]['doubleSided']=name.endswith('helmet')
  f.write_text(json.dumps(doc,separators=(',',':'))+'\n')
  print(name,len(m[2]),'triangles;',len(m[3]),'morph targets')
if __name__=='__main__':
 p=ArgumentParser(description=__doc__)
 p.add_argument('assets',type=Path);p.add_argument('out',type=Path,nargs='?')
 a=p.parse_args();build(a.assets,a.out or a.assets)
