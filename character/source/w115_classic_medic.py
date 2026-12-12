"""Morph-fitted cream Field Medic tunic, separate dark shorts, and short boots."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
from PIL import Image
from transplant_head import mesh,read
from w115_charcoal import Body,octagon,smooth,clip,fan,tile_uv
from w115_tactical import outfitemit
from w115_fidelity_cargos import Cargo

STEMS=('w115_classic_medic_top','w115_classic_medic_shorts','w115_classic_medic_boots')


def armband(c, sleeves):
 # UV phase runs around just one upper arm. The single painted cross
 # sits between front and outer side, not on a cuff or floating plane.
 b=c.b
 x,y,z,r=b.x,b.y,b.z,b.raw
 low,high=78.,101.
 pad=sleeves+.013
 shell=b.p+b.normal*pad[:,None]
 cuts=(r-low,high-r,x-.10)
 c.cut(cuts,pad-.004,6,(1.15,1.28),arm=(low,high),frontback=False)
 for f in b.t:
  w=np.eye(3)
  for cut in cuts:
   w=clip(w,cut[f])
   if len(w)<3:break
  if len(w)<3:continue
  w=np.asarray(w)
  q=w@b.p[f]
  rr=w@r[f]
  axis_x=.195+.00225*(rr-75.)
  axis_y=1.252-.00191*(rr-75.)
  radial=.67*(q[:,0]-axis_x)+.74*(q[:,1]-axis_y)
  phase=np.arctan2(radial,q[:,2]-.009)-.50
  u=np.mod(.50+phase/(2*np.pi),1.)
  # Both edges sample the same ivory on the back seam.
  if np.ptp(u)>.5:u=np.where(u<.5,u+1,u)
  v=(rr-low)/(high-low)
  c.append(w@shell[f],tile_uv(15,u,v),fan(len(w)),np.tile(f,(len(w),1)),w,w@pad[f])


def geometry(B,name):
 c=Cargo(B,name)
 x,y,z,r=B.x,B.y,B.z,B.raw
 a=abs(x)
 if name.endswith('_top'):
  # A fitted zip tunic covers the whole torso. The two front hem panels
  # pass over short carriers with a small opening, rather than painting it on.
  lift=.015+.008*smooth(z,.041,.092)*smooth(y,1.155,1.251)
  c.cut((y-.972,1.398-y,72-r),lift,0,(.972,1.398),.44)
  c.cut((y-.827,1.001-y,.203-a,np.maximum(a-.013,.010-z)),.027+.008*(1-smooth(y,.83,1.0)),2,(.827,1.001),.45)
  c.cut((y-.828,.844-y,.205-a,np.maximum(a-.013,.010-z)),.034,12,(.828,.844),.46)
  c.cut((y-1.357,1.412-y,.078-a),.024,9,(1.357,1.412),.22,frontback=False)
  arms=.017+.014*smooth(r,62,101)
  c.cut((r-61,114-r),arms,4,(1.1,1.40),arm=(61,114))
  c.cut((r-108,116-r),arms+.005,11,(1.06,1.23),arm=(108,116),frontback=False)
  armband(c,arms)
  c.cut((y-.998,1.039-y,.192-a,51-r),.026,10,(.998,1.039),.45,frontback=False)
  c.panel(octagon(0,1.017,.052,.041,.10),'legs',13,.015,.009,gap=.031,bevel=.89)
  c.panel(octagon(-.102,.974,.079,.122,.15,.010),'legs',10,.024,.014,gap=.035,bevel=.91)
  c.panel(octagon(-.101,1.012,.085,.043,.11,.008),'legs',8,.019,.012,gap=.046,bevel=.86)
  c.panel(octagon(.110,.978,.082,.089,.14,-.010),'legs',14,.029,.017,gap=.038,bevel=.87)
  for sign in (-1,1):
   c.panel(octagon(sign*.118,1.304,.045,.046,.11,sign*-.012),'shoulder',11,.014,.009,gap=.022,bevel=.86)
 elif name.endswith('_shorts'):
  upper=.009+.010*smooth(y,.83,.96)
  c.cut((y-.809,1.044-y,.222-a),upper,0,(.809,1.044),.48)
  c.cut((y-.809,.835-y,.219-a),upper+.003,2,(.809,.835),.48)
  c.cut((y-.648,.691-y,-x-.032,x+.197),.018,4,(.648,.691),.43)
  c.panel(octagon(-.137,.668,.045,.084,.14,.006),'legs',6,.021,.014,gap=.024,bevel=.89)
 else:
  sole=1-smooth(y,.017,.050)
  shell=.012+.011*sole+.007*smooth(y,.09,.19)
  c.cut((.213-y,.216-a),shell,0,(-.016,.213),.44)
  c.cut((.044-y,.218-a),shell+.006,4,(-.016,.044),.44)
  c.cut((y-.171,.213-y,.215-a),shell+.006,2,(.171,.213),.44)
  for sign in (-1,1):
   c.panel(octagon(sign*.080,.111,.053,.119,.145,sign*.006),'legs',6,.016,.010,gap=.022,bevel=.91)
 return c.finish()


def art(name,out):
 p=np.full((512,512,3),[63.,57.,58.])
 j,i=np.indices((128,128));u=(i-4)/119;v=(j-4)/119
 bell=lambda a,b,w:np.exp(-((a-b)/w)**2)
 def band(t,lo,hi,w=.008):return smooth(t,lo-w,lo+w)*(1-smooth(t,hi-w,hi+w))
 def box(x0,x1,y0,y1):return band(u,x0,x1)*band(v,y0,y1)
 def color(tile,rgb):
  x,y=128*(tile%4),128*(tile//4)
  q=p[y:y+128,x:x+128]
  q[:]=np.asarray(rgb)+(.95*np.sin(i*1.7+j*.83)+.9*np.cos(i*.56-j*.68))[...,None]
  def ink(rgb,m,s=1.):
   f=np.clip(m*s,0,1)[...,None]
   q[:]=q*(1-f)+np.asarray(rgb)*f
  return ink
 def seam(ink,a,lo=0.,hi=1.,tone=(103,93,89)):
  ink(tone,bell(u,a,.008)*band(v,lo,hi),.74)
  ink((199,180,166),bell(u,a+.011,.004)*band(v,lo,hi),.62)
  ink((200,183,172),bell(u,a-.014,.004)*(np.cos(v*232)>.51)*band(v,lo,hi),.57)
 def dark(tile,x):
  ink=color(tile,x);ink((92,82,86),bell(v,.12,.035)+bell(v,.84,.031),.71)
  ink((34,32,38),band(u,.035,.104)+band(u,.906,.973),.75)
  return ink
 def cross(ink,x=.5,y=.48):
  c=box(x-.075,x+.075,y-.23,y+.23)+box(x-.204,x+.204,y-.072,y+.072)
  ink((153,57,60),c)
  ink((187,80,76),box(x-.058,x+.058,y-.20,y-.16),.82)
 if name.endswith('_top'):
  for k in (0,1,2,3):
   ink=color(k,[172,157,141] if k in (0,1) else [163,148,133])
   ink((194,176,157),bell(v,.20 if k<2 else .43,.25),.67)
   for x in (.161,.327,.673,.839):seam(ink,x,.11,.99)
   ink((124,110,100),bell(v,.80+.34*abs(u-.5),.045),.39)
   if k in (0,2):
    ink((79,72,70),bell(u,.5,.009),.87)
    ink((125,114,104),bell(u,.51,.005)*(.65+.35*(np.cos(v*215)>.34)),.93)
   if k==0:
    for x in (.307,.693):
     ink((110,94,88),box(x-.062,x+.062,.264,.31))
     ink((171,100,86) if x>.5 else (205,183,161),box(x-.053,x+.053,.276,.296),.98)
   if k>=2:ink((114,103,97),band(v,.922,.99),.81)
  for k in (4,5):
   ink=color(k,[170,155,139])
   ink((197,180,160),band(v,.21,.35),.65)
   ink((111,99,94),bell(v,.775,.024),.85)
   ink((205,186,166),bell(v,.810,.015),.71)
   seam(ink,.19);seam(ink,.83)
  ink=color(6,[230,223,214])
  ink((195,185,175),band(v,.03,.09)+band(v,.91,.97),.68)
  ink=dark(8,[62,55,59]);ink((155,138,125),bell(u,.5,.056)*bell(v,.50,.14),.90)
  ink=color(9,[163,151,140]);ink((104,95,91),band(v,.05,.21)+band(v,.83,.98),.77)
  ink((122,105,94),bell(u,.5,.013),.91)
  ink=dark(10,[55,48,51]);ink((86,72,67),box(.43,.58,.20,.76),.73)
  ink=dark(11,[87,79,75]);ink((157,141,123),band(v,.62,.78),.92)
  for k in (12,13):
   ink=color(k,[129,118,106] if k==12 else [44,40,45])
   ink((172,153,134),bell(v,.19,.039),.77)
  ink=color(14,[206,193,185])
  ink((150,135,126),band(v,.05,.13)+band(v,.857,.953),.82)
  cross(ink)
  ink=color(15,[237,232,224])
  ink((191,183,174),band(v,.02,.07)+band(v,.93,.985),.82)
  ink((246,240,230),band(v,.10,.14)+band(v,.84,.88),.60)
  # One balanced medical red cross on the wrap's outward face.
  ink((158,44,48),box(.461,.539,.215,.785)+box(.397,.603,.39,.61))
  ink((192,64,63),box(.471,.529,.235,.267),.88)
 else:
  for k in range(8):
   boot=name.endswith('_boots')
   ink=dark(k,[53,49,55] if not boot else [49,43,51])
   if k in (0,1):seam(ink,.23,tone=(32,28,38));seam(ink,.78,tone=(32,28,38))
   if k in (2,3):ink((105,90,93),bell(v,.34,.044),.65)
   if not boot and k in (4,5):
    ink((99,88,91),band(v,.18,.33)+band(v,.67,.74),.65)
    ink((37,34,39),(np.cos(u*53)>.65)*band(v,.22,.73),.81)
   if boot and k in (4,5):
    ink((24,23,29),band(v,.46,.93),.95)
    ink((59,53,58),(np.cos(u*94)>.60)*band(v,.67,.91),.78)
   if k==6:
    ink((37,34,40),box(.17,.83,.075,.92))
    for y in (.26,.43,.61,.76):
     ink((107,87,83),bell(v,y+.075*(u-.5),.016)*band(u,.23,.77),.77)
    ink((145,121,108),box(.45,.55,.10,.19),.67)
 p[424:436,476:494]=[72,64,60] if name.endswith('_top') else [35,31,38]
 Image.fromarray(np.uint8(np.clip(np.rint(p),0,255))).save(out/(name+'.png'),optimize=True)


def run(assets,out,stems=STEMS):
 out.mkdir(parents=True,exist_ok=True)
 B=Body(mesh(read(assets,'female_body')))
 for s in stems:
  art(s,out)
  outfitemit(out,geometry(B,s))

if __name__=='__main__':
 p=ArgumentParser(description=__doc__)
 p.add_argument('assets',type=Path)
 p.add_argument('--output',type=Path)
 p.add_argument('--top-only',action='store_true')
 a=p.parse_args()
 run(a.assets,a.output or a.assets,STEMS[:1] if a.top_only else STEMS)
