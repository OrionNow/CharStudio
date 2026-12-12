"""Morph-fitted olive jacket, separate crop top, tapered cargos and tall laced boots."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
from PIL import Image
from w115_charcoal import Body,Builder,clip,fan,tile_uv,octagon,smooth
from w115_tactical import outfitemit
from transplant_head import mesh,read

STEMS=('w115_cargo_top','w115_cargo_crop','w115_cargo_pants','w115_cargo_boots')

class Cargo(Builder):
 def __init__(self,body,name):
  super().__init__(body,name)
  self.name=name
 def cut(self,cuts,offset,tile,yr,xspan=.46,arm=None,frontback=True):
  b=self.b
  off=np.broadcast_to(offset,(len(b.p),))
  p=b.p+b.normal*off[:,None]
  lo,hi=yr
  for f in b.t:
   w=np.eye(3)
   for cut in cuts:
    w=clip(w,np.asarray(cut)[f])
    if len(w)<3: break
   if len(w)<3:continue
   w=np.asarray(w); rest=w@b.p[f]
   back=int(frontback and rest[:,2].mean()<.005)
   if arm:
    u=.50+(rest[:,2]-.012)/.145
    v=(w@b.raw[f]-arm[0])/(arm[1]-arm[0])
   else:
    u=.50+rest[:,0]/xspan
    v=(hi-rest[:,1])/(hi-lo)
   self.append(w@p[f],tile_uv(tile+back,u,v),fan(len(w)),np.tile(f,(len(w),1)),w,w@off[f])

def make(B,stem):
 c=Cargo(B,stem)
 x,y,z,r=B.x,B.y,B.z,B.raw;a=abs(x)
 if stem.endswith('crop'):
  # The charcoal mockneck is now independent. Keep its fabric almost
  # against the body so it stays underneath either sleeve pose.
  c.cut((y-1.161,1.411-y,62-r),.007,0,(1.161,1.411),.40)
 elif stem.endswith('top'):
  # Keep the original cut and seams, but closer through torso and sleeves.
  open_front=a-np.interp(y,[1.136,1.22,1.32,1.40],[.044,.052,.036,.021])
  shell_open=np.maximum(open_front,.035-z)
  c.cut((y-1.132,1.394-y,81-r,shell_open),.013,2,(1.132,1.394),.41)
  c.cut((y-1.132,1.150-y,80-r,shell_open),.016,11,(1.132,1.150),.41,frontback=False)
  c.cut((y-1.344,1.410-y,.092-a,np.maximum(a-.024,.031-z)),
        .018,7,(1.344,1.410),.26,frontback=False)
  sleeve=.010+.012*smooth(r,76,111)*(1-smooth(r,151,182))
  c.cut((r-70,183-r),sleeve,4,(.92,1.37),arm=(70,183))
  c.cut((r-176,193-r),sleeve+.004,6,(.88,1.12),arm=(176,193),frontback=False)
  for sign in (-1,1):
   c.panel(octagon(sign*.082,1.238,.057,.070,.12,sign*.004),'torso',8,
           .010,.006,gap=.015,bevel=.85)
   c.panel(octagon(sign*.083,1.267,.062,.025,.10,sign*.003),'torso',9,
           .011,.006,gap=.017,bevel=.89)
   c.panel(octagon(sign*.089,1.140,.046,.023,.1),'torso',11,
           .007,.004,gap=.017,bevel=.87)
 elif stem.endswith('pants'):
  # Pleated upper thigh and a slimmer, still relaxed leg.
  balloon=smooth(y,.224,.325)*(1-smooth(y,.644,.851))
  charge=.008+.018*balloon+.003*smooth(y,.80,.96)
  c.cut((y-.213,1.048-y,.231-a),charge,0,(.213,1.048),.52)
  # Underlay at the fly/crotch keeps skin hidden where the gathered fabric
  # changes tangent on narrow hip/thigh combinations.
  c.cut((y-.797,.943-y,.085-a),.007,0,(.213,1.048),.52)
  c.cut((y-.218,.267-y,.219-a),charge+.006,8,(.218,.267),.49)
  c.cut((y-1.003,1.050-y,.229-a), .013,12,(1.003,1.050),.51)
  c.panel(octagon(0,1.027,.049,.039,.10),'legs',10,.009,.005,gap=.016,bevel=.87)
  for sign in (-1,1):
   c.panel(octagon(sign*.125,.704,.099,.153,.12,sign*.012),'legs',5,
           .012,.007,gap=.022,bevel=.86)
   c.panel(octagon(sign*.126,.762,.104,.039,.12,sign*.009),'legs',6,
           .012,.006,gap=.028,bevel=.88)
   c.panel(octagon(sign*.103,.985,.074,.094,.13,-sign*.017),'legs',7,
           .013,.007,gap=.017,bevel=.85)
   c.panel(octagon(sign*.093,.962,.060,.068,.14),'legs',11,
           .008,.004,gap=.018,bevel=.87,back=True)
 else:
  sole=1-smooth(y,.018,.051)
  calf=smooth(y,.083,.220)
  ankle=.014+.008*calf+.018*sole
  c.cut((.268-y,.217-a),ankle,0,(-.021,.268),.46)
  c.cut((.046-y,.217-a),ankle+.008,12,(-.021,.046),.46)
  c.cut((y-.222,.269-y,.208-a),ankle+.005,6,(.222,.269),.46)
  for sign in (-1,1):
   c.panel(octagon(sign*.083,.139,.059,.172,.10,-sign*.012),'legs',5,
           .014,.007,gap=.023,bevel=.93)
 return c.finish()


def texture(stem,target):
 rgb=np.full((512,512,3),[52,47,51],dtype=float)
 vv,uu=np.indices((128,128));u=(uu-4.)/119;v=(vv-4.)/119
 def smooth2(a,b,x):return smooth(x,a,b)
 def band(x,l,h,blur=.008):return smooth2(l-blur,l+blur,x)*(1-smooth2(h-blur,h+blur,x))
 def bell(x,c,w):return np.exp(-((x-c)/w)**2)
 def box(x0,x1,y0,y1,w=.008):return band(u,x0,x1,w)*band(v,y0,y1,w)
 def tex(tile,tone):
  i,j=128*(tile//4),128*(tile%4)
  q=rgb[i:i+128,j:j+128]
  q[:]=np.asarray(tone)+(.8*np.cos(uu*2.48+vv*.7)+.6*np.sin(uu*.52+vv*1.99)+1.4*np.sin((u+v)*24))[...,None]
  def ink(color,mult,alpha=1):
   m=np.clip(mult*alpha,0,1)[...,None]
   q[:]=q*(1-m)+np.asarray(color)*m
  return ink
 def seams(ink,ranges,ink_color=(71,68,56)):
  for x in ranges:
   ink(ink_color,bell(u,x,.009))
   ink((154,144,116),bell(u,x+.017,.004),.60)
   ink((174,160,129),bell(u,x-.013,.004)*(np.cos(v*245)>.41),.63)
 def flap(i,tone):
  ink=tex(i,tone)
  ink(np.asarray(tone)+24,band(v,.023,.105),.79)
  ink(np.asarray(tone)-25,band(v,.84,1.06))
  ink(np.asarray(tone)-17,band(u,.04,.095)+band(u,.904,.957),.81)
  ink(np.asarray(tone)+35,box(.47,.53,.25,.67),.88)
  ink((189,169,116),bell(u,.5,.061)*bell(v,.54,.13))
  ink((71,63,57),bell(u,.50,.026)*bell(v,.55,.070))
 if stem.endswith(('top','crop')):
  for i in (0,1):
   ink=tex(i,[45,42,48]); ink((68,61,66),bell(v,.15,.13),.35)
   ink((74,66,69),((np.cos(u*82)>.17)*band(v,0,.181)),.81)
   ink((29,28,34),band(v,.872,.99));ink((97,88,88),bell(v,.888,.008),.73)
   ink((82,72,76),bell(v,.43+.065*np.cos(u*19),.09),.35)
  for i in (2,3):
   ink=tex(i,[96,91,67])
   ink((117,111,83),bell(v,.31,.25),.65)
   seams(ink,[.205,.355,.645,.795])
   ink((52,51,46),bell(v,.189+.31*abs(u-.5),.011),.57)
   ink((70,69,56),band(v,.928,1.12))
   ink((152,139,99),bell(v,.935,.006),.78)
   if i==2: ink((185,161,103),bell(u,.422,.014)*bell(v,.54,.034)+bell(u,.578,.014)*bell(v,.54,.034))
  for i in (4,5):
   ink=tex(i,[102,96,72])
   seams(ink,[.176,.795])
   crease=.506+.20*(u-.50)
   ink((63,61,52),bell(v,crease,.024),.74)
   ink((136,125,90),bell(v,crease+.031,.018),.8)
   ink((80,74,59),bell(v,.816-.23*u,.04),.72)
   ink((128,118,84),box(.30,.69,.50,.62),.67)
  ink=tex(6,[40,38,43]);ink((64,58,64),(np.cos(u*110)>.17)*band(v,.13,.87),.7)
  ink((108,99,74),bell(v,.11,.025)+bell(v,.89,.021),.62)
  ink=tex(7,[100,93,66]);ink((146,132,95),band(v,.03,.22),.78)
  seams(ink,[.26,.74]);ink((66,65,49),band(v,.74,.99))
  ink=tex(8,[107,101,75]);seams(ink,[.11,.89])
  ink((148,134,98),box(.43,.57,.14,.91),.70);ink((70,64,55),bell(v,.875,.014))
  flap(9,[64,61,54]);flap(11,[95,90,67])
 elif stem.endswith('pants'):
  for i in (0,1):
   ink=tex(i,[131,120,127]);a=abs(u-.5)
   ink((153,138,145),bell(a,.198,.101),.70)
   for y,vary in [(.31,.065),(.63,-.07),(.91,.09)]:
    c=y+vary*np.sin(a*11)+.11*a
    ink((94,84,93),bell(v,c,.022)*band(a,.14,.44),.52)
    ink((167,151,154),bell(v,c+.032,.016)*band(a,.14,.44),.47)
   seams(ink,[.19,.81],(88,80,88))
   if i==0:
    strap=band(a,.15+(v*.13),.212+(v*.15))*band(v,.016,.355)
    strap=np.maximum(strap,band(a,.176+(v*.18),.224+(v*.29))*band(v,.303,.388))
    ink((53,50,53),strap)
    ink((110,98,94),bell(v,.30,.008)*strap+.4*bell(a,.166+v*.167,.008)*strap)
    ink((159,143,115),bell(a,.23,.010)*bell(v,.29,.012)*strap)
  for i in (12,13):
   ink=tex(i,[45,42,48]);ink((90,79,81),band(v,.10,.18)+band(v,.77,.85),.8)
   ink((161,137,108),((np.cos(u*96)>.79)*band(v,.37,.58)),.65)
  flap(5,[118,107,113])
  flap(6,[149,136,141])
  flap(7,[100,87,98])
  flap(10,[112,98,92])
  flap(11,[115,104,112])
  for i in (8,9):
   ink=tex(i,[103,93,103])
   ink((155,137,144),bell(v,.17,.06),.72)
   ink((72,64,76),bell(v,.88,.065),.82)
 else:
  for i in (0,1):
   ink=tex(i,[45,41,48]);a=abs(u-.5)
   ink((71,65,70),bell(a,.185,.10),.82)
   ink((29,27,33),band(v,.78,.94),.86)
   ink((88,79,83),bell(v,.70+.12*a,.013),.64)
   seams(ink,[.235,.765],(34,31,37))
  for i in (12,13,6,7):
   z=tex(i,[30,27,33] if i in (12,13) else [56,49,56])
   z((82,72,75),bell(v,.18,.023)+bell(v,.80,.026),.78)
   if i in (12,13):z((13,13,16),(np.cos(u*100)>.4)*band(v,.55,.94),.64)
  ink=tex(5,[64,56,62]);ink((38,35,41),box(.17,.83,.08,.93))
  for yy in np.linspace(.11,.80,7):
   ink((128,111,105),bell(v,yy+.080*(u-.5),.011)*band(u,.22,.78),.88)
   ink((82,70,71),bell(v,yy-.080*(u-.5),.009)*band(u,.22,.78),.78)
   ink((121,105,95),bell(v,yy,.021)*(bell(u,.21,.025)+bell(u,.79,.025)),.74)
  ink((79,66,68),band(v,.901,.962))
 # Detail panel edge swatches consumed by the shared beveled-panel builder.
 rgb[448:466,391:409]=[55,50,52]
 rgb[419:447,478:500]=[58,53,54]
 Image.fromarray(np.uint8(np.clip(np.rint(rgb),0,255))).save(target/(stem+'.png'),optimize=True)


def run(assets,out,stems=STEMS):
 out.mkdir(parents=True,exist_ok=True)
 B=Body(mesh(read(assets,'female_body')))
 for stem in stems:
  texture(stem,out)
  outfitemit(out,make(B,stem))

if __name__=='__main__':
 p=ArgumentParser(description=__doc__)
 p.add_argument('assets',type=Path)
 p.add_argument('--output',type=Path)
 p.add_argument('--pieces',nargs='+',choices=STEMS,default=STEMS)
 a=p.parse_args();run(a.assets,a.output or a.assets,a.pieces)
