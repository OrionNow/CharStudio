"""Author the CharStudio 1.1.5 tactical, armored and cropped cargo sets."""
from pathlib import Path
from argparse import ArgumentParser
from itertools import product
import json
import numpy as np
from PIL import Image
from transplant_head import read, mesh, norm, emit

RES=512
SPECS={
 'w115_tactical_top': ('tact','top',(-.29,.29,1.029,1.42)),
 'w115_tactical_pants': ('tact','pants',(-.25,.25,.16,1.072)),
 'w115_tactical_boots': ('tact','boots',(-.21,.21,-.018,.37)),
 'w115_armor_top': ('armor','top',(-.4,.4,.9,1.438)),
 'w115_armor_pants': ('armor','pants',(-.23,.23,.18,1.079)),
 'w115_armor_boots': ('armor','boots',(-.21,.21,-.022,.34)),
 'w115_cargo_top': ('cargo','top',(-.42,.42,.89,1.427)),
 'w115_cargo_pants': ('cargo','pants',(-.26,.26,.092,1.055)),
 'w115_cargo_boots': ('cargo','boots',(-.19,.19,-.018,.21)),
}

def sm(v,a,b):
 t=np.clip((v-a)/(b-a),0,1)
 return t*t*(3-2*t)

def color(a,b,w):
 return np.asarray(a)*(1-w[...,None])+np.asarray(b)*w[...,None]

def band(x,y,left,right,bottom,top,blur=.002):
 return sm(x,left-blur,left+blur)*(1-sm(x,right-blur,right+blur))*sm(y,bottom-blur,bottom+blur)*(1-sm(y,top-blur,top+blur))

def ink(tex,new,mask,strength=1.):
 tex[:]=color(tex,new,np.clip(mask*strength,0,1))

def stripe(tex,x,xx,width,rgb,y,lo,hi,strength=1.):
 ink(tex,rgb,np.exp(-((x-xx)/width)**6)*band(x,y,-.64,.64,lo,hi),strength)

def uv(p,spec,back):
 _,_,(xl,xr,yl,yr)=spec
 u=.006+.486*(p[:,0]-xl)/(xr-xl)
 v=.006+.988*(yr-p[:,1])/(yr-yl)
 return np.column_stack((np.clip(u,.005,.494)+(.5 if back else 0),np.clip(v,.005,.995)))

def map_texture(stem,out):
 kind,slot,(xl,xr,yl,yr)=SPECS[stem]
 j,i=np.indices((RES,RES))
 face=i<RES//2
 x=xl+(((i+.5)/RES)% .5-.006)/.486*(xr-xl)
 y=yr-(((j+.5)/RES)-.006)/.988*(yr-yl)
 a=abs(x)
 cloth={'tact':[52,50,58],'armor':[61,58,58],'cargo':[92,89,72]}[kind]
 charcoal={'tact':[41,39,47],'armor':[42,40,45],'cargo':[49,47,47]}[kind]
 leather={'tact':[75,69,67],'armor':[88,79,72],'cargo':[70,64,65]}[kind]
 trim={'tact':[139,128,114],'armor':[149,138,126],'cargo':[134,125,101]}[kind]
 bell=lambda v,c,w:np.exp(-((v-c)/w)**2)
 tex=np.broadcast_to(cloth,(RES,RES,3)).astype(float).copy()
 if slot=='top':
  if kind=='cargo':
   panel=(1-sm(a,.023,.033))*face
   panel*=1-sm(y,1.348,1.391)
   ink(tex,charcoal,np.maximum(panel,band(x,y,-.092,.092,.95,1.163)*.67))
   seams=bell(a,.033,.002)*band(a,y,0,.4,1.12,1.365)*face
   ink(tex,[127,115,86],seams)
   # A real cropped shell overlays the charcoal mockneck insert.
   for c in (-.084,.084):
    pocket=band(x,y,c-.028,c+.028,1.198,1.271)*face
    ink(tex,[72,66,56],pocket)
    ink(tex,[112,104,81],band(x,y,c-.024,c+.024,1.207,1.265)*face)
    ink(tex,[62,57,54],band(x,y,c-.027,c+.027,1.252,1.268)*face)
    ink(tex,[160,139,100],bell(x,c,.004)*bell(y,1.252,.004)*face)
    ink(tex,[120,114,92],band(x,y,c-.025,c+.025,1.135,1.154)*face)
   ink(tex,charcoal,band(a,y,.22,.42,.91,1.014))
   ink(tex,trim,bell(a,.20,.036)*bell(y,1.158,.010)*face,.6)
  elif kind=='armor':
   plate=band(a,y,0,.134,1.184+.13*a,1.314-.13*a)*face
   ink(tex,[121,112,104],plate)
   inset=band(a,y,0,.123,1.200+.13*a,1.302-.13*a)*face
   ink(tex,[150,136,126],inset)
   ink(tex,[173,154,137],bell(y,1.301-.16*a,.004)*(1-sm(a,.117,.133))*face)
   ink(tex,[95,88,83],bell(y,1.207+.22*a,.009)*(1-sm(a,.105,.129))*face)
   ink(tex,[104,97,91],bell(x,0,.0024)*plate,.9)
   shoulder=band(a,y,.101,.200,1.272,1.354-.16*a)
   ink(tex,[109,102,83],shoulder)
   ink(tex,[153,139,120],bell(y,1.339-.15*a,.009)*shoulder)
   ink(tex,charcoal,band(a,y,.055,.073,1.271,1.34)*face)
   guards=band(a,y,.243,.40,.928,1.098)*face
   ink(tex,[137,126,114],guards)
   ink(tex,[169,153,137],bell(y,1.025,.003)*guards)
   banding=band(a,y,.163,.244,1.134,1.173)
   ink(tex,[164,151,143],banding)
   ink(tex,[104,97,92],bell(y,1.153,.0024)*banding)
   ink(tex,[172,102,67],band(x,y,.203,.223,1.140,1.166))
   ink(tex,[151,124,74],bell(y,1.393,.003)*bell(a,.034,.004)*face)
   ink(tex,[113,106,98],band(a,y,0,.118,1.237,1.318)*(~face),.7)
  else:
   ink(tex,charcoal,bell(a,0,.0029)*face,.9)
   accent=.055+.30*(y-1.18)+.008*np.sin((y-1.1)*21)
   seam=bell(a,accent,.0028)*band(a,y,0,.22,1.058,1.36)
   ink(tex,trim,seam,.9)
   ink(tex,[86,80,80],bell(y,1.339,.012)*band(a,y,.044,.115,1.307,1.363))
   ink(tex,[32,31,37],band(a,y,0,.051,1.364,1.42),.79)
   ink(tex,trim,bell(y,1.389,.0013)*band(a,y,0,.046,1.352,1.411))
 elif slot=='pants':
  if kind=='cargo':
   ink(tex,[130,119,122],np.ones_like(x))
   ink(tex,[148,133,137],face,.48)
   ink(tex,charcoal,band(a,y,.075,.100,.684,1.033)*face)
   stripe(tex,a,.128-.33*(y-.668),.010,charcoal,y,.642,.785,.8)
   ink(tex,[99,90,92],bell(y,.20+.20*a,.018)*face,.46)
   ink(tex,[155,142,144],bell(y,.24+.30*a,.013)*face,.68)
  elif kind=='armor':
   panel=sm(a,.040,.052)*band(a,y,0,.3,.29,.91+.28*a)
   ink(tex,[98,94,76],panel)
   ink(tex,[70,65,55],bell(a,.116+.045*np.sin(y*7),.004)*panel,.6)
  else:
   stripe(tex,a,.050+.095*np.sin((1.02-y)*2.58)**2,.0034,trim,y,.408,1.04,.9)
   stripe(tex,a,.094+.076*np.sin((1.02-y)*1.74)**2,.0017,[102,93,91],y,.311,1.043,.67)
  belt=band(a,y,0,.24,1.005,1.062)
  ink(tex,charcoal,belt)
  ink(tex,leather,bell(y,1.053,.0025)*belt,.8)
  ink(tex,leather,bell(y,1.011,.0025)*belt,.8)
  buckle=band(a,y,0,.032,1.012,1.058)*face
  ink(tex,trim,buckle)
  ink(tex,[119,108,102],band(a,y,0,.027,1.019,1.051)*face)
  ink(tex,[168,156,145],bell(y,1.048,.0018)*buckle)
  ink(tex,[64,59,60],bell(a,0,.0018)*band(a,y,0,.03,.80,1.009)*face,.84)
  pocket_y=.783 if kind=='cargo' else .875 if kind=='armor' else .812
  pocket_center=.124 if kind=='cargo' else .113 if kind=='armor' else .120
  pock=band(a,y,pocket_center-.035,pocket_center+.035,pocket_y-.077,pocket_y+.043)*face
  ink(tex,charcoal,pock,.92)
  insert=band(a,y,pocket_center-.029,pocket_center+.029,pocket_y-.071,pocket_y+.039)*face
  cover=[123,111,116] if kind=='cargo' else [145,131,119] if kind=='armor' else [83,75,75]
  ink(tex,cover,insert)
  lid=band(a,y,pocket_center-.034,pocket_center+.034,pocket_y+.014,pocket_y+.043)*face
  ink(tex,np.asarray(cover)+12,lid)
  ink(tex,[39,36,39],bell(a,pocket_center,.007)*pock,.67)
  ink(tex,[178,157,126],bell(a,pocket_center,.005)*bell(y,pocket_y+.019,.005)*face)
  if kind!='cargo':
   pads=band(a,y,.046,.128,.481,.59)*face
   ink(tex,[76,69,67],pads)
   ink(tex,trim,band(a,y,.051,.123,.493,.58)*face)
   ink(tex,np.asarray(trim)+15,bell(y,.572,.010)*pads)
   ink(tex,np.asarray(trim)-24,bell(y,.500,.007)*pads)
 else:
  palette=([142,125,113] if kind=='armor' else [62,55,54]
           if kind=='tact' else [45,40,43])
  ink(tex,palette,np.ones_like(x))
  ink(tex,[24,22,24],band(x,y,-.24,.24,-.02,.034))
  ink(tex,np.asarray(palette)+20,band(x,y,-.24,.24,yr-.069,yr-.012)*.82)
  ink(tex,[46,42,43],band(a,y,.072,.096,.066,yr-.037)*face,.75)
  for yy in ([.084,.112,.15] if kind=='cargo' else [.076,.111,yr-.045,yr-.029]):
   ink(tex,np.asarray(palette)+21,bell(y,yy,.0025)*bell(a,.081,.024)*face)
  ink(tex,np.asarray(palette)-16,bell(y,.047,.006))
 # Restrained material grain, body-panel shading and seam damping.
 tex+=((2.1*np.sin(i*1.63+j*.83)+.8*np.sin(i*.49-j*.74))+1.8*np.cos(a*55))[...,None]
 Image.fromarray(np.uint8(np.clip(tex,0,255))).save(out/(stem+'.png'),optimize=True)


def clip(weights,dist):
 out=[]
 for a,b in zip(weights,np.roll(weights,-1,axis=0)):
  da,db=a@dist,b@dist
  if da>=-1.e-9:out.append(a)
  if da*db<0:out.append(a+(b-a)*(da/(da-db)))
 return out


def clothes(body,stem):
 _,attrs,faces,targets=body
 kind,slot,(_,_,lo,hi)=SPECS[stem]
 p=attrs['POSITION']; normal=attrs['NORMAL']; x,y,z=p.T; a=abs(x)
 raw=attrs['COLOR_0'][:,0]*288
 _,copies=np.unique(p.round(6),axis=0,return_inverse=True)
 sums=np.zeros((copies.max()+1,3))
 np.add.at(sums,copies,normal)
 normals=norm(sums)[copies]
 # Interior stays covered at the physical cuts. Sleeve and torso limits
 # meet at the shared arm root; the appearance's top closure is painted.
 if slot=='top':
  if kind=='tact':
   radius=np.interp(y,[1.10,1.22,1.265,1.302,1.355,1.401],[.178,.184,.152,.098,.059,.050])
   masks=(y-1.042,1.413-y,radius-a)
   offset=.010+.009*sm(y,1.18,1.27)*(1-sm(y,1.27,1.37))
  else:
   arms=sm(raw,48,78)
   lowest=1.032 if kind=='armor' else 1.128
   masks=(np.maximum(y-lowest,(arms-.43)*.33),1.416-y,205.-raw if kind=='armor' else 192.-raw)
   if kind=='armor':
    plate=band(a,y,0,.128,1.19,1.303,.015)*sm(z,.046,.073)
    shoulder=band(a,y,.11,.223,1.242,1.347,.016)
    guards=band(a,y,.22,.37,.94,1.11,.019)*sm(raw,127,160)
    offset=.012+.017*plate+.017*shoulder+.011*guards
   else:
    sleeves=sm(raw,68,105)*(1-sm(raw,156,193))
    offset=.012+.029*sleeves+.008*sm(a,.065,.13)*(1-sm(raw,77,135))
 elif slot=='pants':
  masks=(y-(.139 if kind=='cargo' else .185), (1.048 if kind=='cargo' else 1.062)-y,.232-a)
  knee=band(a,y,.039,.134,.484,.599,.025)*sm(z,.026,.067)
  if kind=='cargo':
   balloon=sm(y,.163,.251)*(1-sm(y,.69,.845))
   offset=.009+.040*balloon+.005*sm(y,.78,.93)
  else:
   offset=.011+.008*sm(y,.64,.84)+(.016 if kind=='armor' else .010)*knee
   offset+=.007*sm(y,1.003,1.031)
 else:
  cut=.192 if kind=='cargo' else .325 if kind=='armor' else .355
  masks=(cut-y,.223-a)
  outsole=1-sm(y,.020,.068)
  cuff=sm(y,cut-.104,cut-.07)
  offset=.012+.009*cuff+.014*outsole
 # Use identical welded allowance for both rest and every blend target.
 # Using the shading normal directly would open every hard-normal seam
 # when the arm or bust moves, even though the body itself is watertight.
 shell_delta={}
 for name,d in targets.items():
  dw=np.zeros_like(sums)
  np.add.at(dw,copies,normal+d['NORMAL'])
  deformed=norm(dw)[copies]
  shell_delta[name]=(deformed-normals)*offset[:,None]
 out=[]; outs=[]; uvs=[]; inds=[]; deltas={k:[] for k in targets}
 def append(face,w,extra=0):
  pos=w@(p[face]+normals[face]*offset[face,None])
  nn=norm(w@normals[face])
  pos+=nn*extra
  if slot=='boots':
   pos[:,1]=np.maximum(pos[:,1],-.015)
  uv0=uv(w@p[face],SPECS[stem],bool(z[face].mean()<.005))
  start=len(out)
  out.extend(pos);outs.extend(w@normal[face]);uvs.extend(uv0)
  inds.extend((start,start+i,start+i+1) for i in range(1,len(w)-1))
  for k,d in targets.items():
   P=w@(d['POSITION'][face]+shell_delta[k][face]);N=w@d['NORMAL'][face]
   deltas[k].extend(np.column_stack((P,N)))
 for face in faces:
  W=np.eye(3)
  for cut in masks:
   W=clip(W,np.asarray(cut)[face])
   if len(W)<3:break
  if len(W)<3:continue
  append(face,np.asarray(W))
  # Overlay selected front pockets/pads on the exact same morph carriers.
  # Real depth plus the painted stitching keeps these readable in profile.
  if slot=='pants':
   center=.124 if kind=='cargo' else .113 if kind=='armor' else .120
   mid=.783 if kind=='cargo' else .875 if kind=='armor' else .812
   pocket=(a-(center-.033),center+.033-a,y-(mid-.073),mid+.041-y,z-.019)
   for bounds,extra in [(pocket,.011 if kind=='cargo' else .017)]:
    PP=W
    for cut in bounds:
     PP=clip(PP,np.asarray(cut)[face])
     if len(PP)<3:break
    if len(PP)>=3:append(face,np.asarray(PP),extra)
 # Preserve stable normal and vertex lengths in the fitted garment bindings.
 arr={'POSITION':np.asarray(out),'NORMAL':norm(np.asarray(outs)),'TEXCOORD_0':np.asarray(uvs)}
 shapes={k:{'POSITION':np.asarray(q)[:,:3],'NORMAL':np.asarray(q)[:,3:]}
         for k,q in deltas.items() if np.max(np.abs(np.asarray(q)[:,:3]))>1.e-7}
 ix=np.asarray(inds)
 # Drop clipping slivers with area below the float32 import precision.
 pts=arr['POSITION'][ix]
 ix=ix[np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)>2.e-10]
 return stem,arr,ix,shapes


def helmet():
 # Downward ear/back edge and two layered bevels make a low-poly patrol
 # helmet. Quantized cells keep the helmet readable without a painted face.
 P=[]; UV=[]; T=[]
 ne=16
 for level,(y,rx,rz) in enumerate([(1.508,.118,.145),(1.526,.124,.154),(1.553,.119,.145),(1.612,.111,.133),(1.665,.088,.107),(1.708,.055,.075),(1.730,.008,.010)]):
  for i in range(ne+1):
   theta=2*np.pi*i/ne
   z=.012+rz*np.cos(theta)
   x=rx*np.sin(theta)
   front=np.cos(theta)
   cutoff=.04*max(front,0)-.019*max(-front,0)
   v=y+cutoff*max(0,1-level*.45)
   P.append((x,v,z));UV.append((i/ne,level/6.0))
 for row,i in product(range(6),range(ne)):
  a=row*(ne+1)+i;b=a+ne+1
  T.extend([(a,a+1,b),(a+1,b+1,b)])
 cap=len(P);P.append((0,1.731,.012));UV.append((.5,1.))
 for i in range(ne):T.append((6*(ne+1)+i,6*(ne+1)+i+1,cap))
 P=np.asarray(P);T=np.asarray(T)
 n=np.zeros_like(P)
 norm_face=norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]))
 if (norm_face*np.mean(P[T]-[0,1.587,.012],axis=1)).sum()<0:
  T=T[:,::-1];norm_face=-norm_face
 for ids in T.T:np.add.at(n,ids,norm_face)
 N=norm(n)
 shapes={k:{'POSITION':np.broadcast_to([0,r,0],P.shape).copy(),'NORMAL':np.zeros_like(P)}
         for k,r in [('HeightPlus',.22),('HeightMinus',-.18)]}
 return 'w115_armor_helmet',dict(POSITION=P,NORMAL=N,TEXCOORD_0=np.asarray(UV)),T,shapes


def draw_helmet(out):
 j,i=np.indices((256,512));u=(i+.5)/512;v=(j+.5)/256
 a=np.minimum(u,1-u)
 tone=6*np.sin(u*13*np.pi)+3*np.cos(v*np.pi)
 tex=np.array([147,132,124])+tone[...,None]
 trim=band(a,v,0,.5,0,.12,.013)
 ink(tex,[99,88,82],trim)
 stripe(tex,a,.0,.004,[105,95,88],v,.16,.95,.8)
 patch=band(a,v,0,.045,.196,.685,.016)
 ink(tex,[127,114,106],patch)
 chevron=np.exp(-((v-.39-1.85*a)/.023)**4)*(1-sm(a,.045,.062))
 ink(tex,[181,163,149],chevron,.96)
 ink(tex,[112,99,91],np.exp(-((v-.36-1.85*a)/.020)**4)*(1-sm(a,.043,.061)),.8)
 ink(tex,[88,81,77],band(a,v,.18,.21,.22,.48,.008))
 Image.fromarray(np.uint8(np.clip(tex,0,255))).save(out/'w115_armor_helmet.png',optimize=True)


def outfitemit(out,record):
 name=record[0]
 emit(out,name,[record],True)
 g=out/(name+'.gltf')
 doc=json.loads(g.read_text())
 doc['images']=[{'uri':name+'.png'}]
 doc['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
 doc['textures']=[{'source':0,'sampler':0}]
 doc['materials'][0]['name']='Costume fabric'
 doc['materials'][0]['doubleSided']=name=='w115_armor_helmet'
 g.write_text(json.dumps(doc,separators=(',',':'))+'\n')
 print(name,len(record[2]),'triangles;',len(record[3]),'morph targets')


if __name__=='__main__':
 a=ArgumentParser(description=__doc__)
 a.add_argument('assets',type=Path);v=a.parse_args()
 body=mesh(read(v.assets,'female_body'))
 for stem in SPECS:
  map_texture(stem,v.assets);outfitemit(v.assets,clothes(body,stem))
 draw_helmet(v.assets);outfitemit(v.assets,helmet())
