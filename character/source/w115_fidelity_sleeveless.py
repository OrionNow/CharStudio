"""Build the original sleeveless tactical costume with layered low-poly shape.

Dark charcoal cloth, light seam piping, an offset utility rig, and selected
physical details. The actual female body targets drive every piece.
"""
from pathlib import Path
import argparse,json
import numpy as np
from PIL import Image
from transplant_head import read,mesh,emit
from w115_charcoal import Body,Builder,octagon,smooth,tile_uv,flat,SWATCH,PALETTE
from w115_tactical import sm

RES=512
SET='w115_tactical_'
COL={'twill':(52,50,58),'drop':(42,40,47),'edge':(64,61,69),'rim':(83,80,88),
     'piping':(138,126,109),'lite':(166,149,125),'boot':(47,43,46),'sole':(31,29,34)}
def ease(x,a,b):return smooth(x,a,b)
def rect(x,y,x0,y0,x1,y1):
 return ((x>=x0)&(x<=x1)&(y>=y0)&(y<=y1)).astype(float)

def make_art(kind,out):
 # Match the standard garment atlas layout and flat-fill swatches.
 Y,X=np.indices((RES,RES))
 j=(Y//128)*4+X//128
 u=np.clip((X%128-4)/119,0,1)
 v=np.clip((Y%128-4)/119,0,1)
 x=(u-.5)*.49; absx=abs(x)
 noise=1.05*np.sin(X*.825+Y*.462)+.55*np.cos(X*.42-Y*.656)
 pix=np.broadcast_to(np.array(COL['twill']),(RES,RES,3)).astype(float).copy()
 def paint(rgb,m):
  m=np.clip(np.broadcast_to(m,(RES,RES)),0,1)[:,:,None]
  pix[:]=pix*(1-m)+np.array(COL.get(rgb,PALETTE.get(rgb,rgb)))*m
 def bell(d,w):return np.exp(-(d/w)**2)
 front=j==0;back=j==1;xy=front|back
 paint('drop',xy*(.30+.28*ease(absx,.05,.18)+.16*bell(v-.56,.28)))
 if kind=='top':
  # Asymmetric light passes along shaped bust and side seams, not
  # multiple contrast bands. Use the original halter shoulder line.
  path=np.interp(v,[0,.18,.31,.47,.67,1.],[.027,.056,.080,.091,.078,.083])
  paint('drop',xy*bell(absx-path,.016)*.8)
  paint('piping',xy*bell(absx-path,.0029)*(1-.35*back))
  paint('lite',front*bell(absx-path+.003,.0014)*.47)
  paint('edge',xy*bell(v-.132,.009)*rect(absx,v,0,0,.08,.17))
  paint('drop',xy*bell(x,.0029))
  paint('rim',front*bell(x-.002,.0018)*.46)
  paint('drop',xy*rect(absx,v,0,0,.050,.070)*.65)
  paint('lite',front*rect(x,v,-.005,.054,.006,.083)*.62)
  paint('rim',front*bell(v-.46-.19*absx,.009)*bell(absx-.091,.034)*.77)
 elif kind=='pants':
  path=.044+.040*np.sin(v*2.38)+.019*ease(v,.28,.43)
  paint('drop',xy*bell(absx-path,.018)*.60)
  paint('piping',xy*bell(absx-path,.0029)*(1-.42*back))
  paint('rim',front*bell(absx-path+.006,.002)*.6)
  paint('drop',xy*bell(absx-.14+.015*v,.025)*.8)
  paint('edge',xy*bell(v-.30-.20*absx,.006)*.61)
  paint('drop',xy*bell(v-.60,.016)*.56)
 else:
  paint('boot',xy.astype(float))
  paint('sole',xy*ease(v,.80,.91))
  paint('rim',xy*bell(v-.82,.009)*.71)
  paint('drop',xy*bell(v-.11,.040)*.40)
  boot_x=abs(absx-.082)
  boot=front*rect(boot_x,v,0,.28,.043,.78)
  paint('edge',boot*.86)
  paint('rim',boot*bell(boot_x-.033,.0022)*.9)
  for yy in (.35,.41,.47,.53,.59,.65,.71):
   paint('piping',boot*bell(v-yy,.0056)*rect(boot_x,v,0,.22,.030,.79)*.56)
 # Cosmetic swatches and shapes that establish the utility gear.
 armor=(j==5)|(j==6)
 paint('bevel',armor.astype(float))
 paint('plate',armor*rect(u,v,.076,.102,.923,.90))
 paint('highlight',armor*rect(u,v,.075,.110,.924,.287)*.75)
 paint('edge',armor*bell(v-.87,.011))
 paint('edge',armor*bell(u-.173,.014)*bell(v-.37,.022))
 paint('edge',armor*bell(u-.827,.014)*bell(v-.37,.022))
 for k in (7,8,9,10,11):
  a=j==k
  paint('edge',a.astype(float))
  paint('pouch',a*rect(u,v,.057,.055,.947,.955))
  paint('pouchlight',a*rect(u,v,.050,.058,.950,.362))
  paint('dark',a*bell(v-.381,.011)*rect(u,v,.04,.02,.962,.99))
  paint('rim',a*bell(u-.10,.006)*rect(u,v,.05,.09,.96,.96))
  paint('rim',a*bell(u-.90,.006)*rect(u,v,.05,.09,.96,.96))
  paint('steel',a*bell(u-.5,.012)*bell(v-.30,.014)*.65)
  if k==10:
   paint('steel',a*rect(u,v,.056,.08,.945,.914))
   paint('bevel',a*rect(u,v,.139,.15,.861,.85))
   paint('edge',a*rect(u,v,.260,.25,.74,.75))
  if k==11:
   paint('strap',a.astype(float))
   paint('rim',a*bell(u-.19,.012))
 for k in (12,13,14):
  a=j==k
  paint('strap',a.astype(float))
  if k>12: paint('cloth',a*.8)
  paint('rim',a*bell(v-.106,.008))
  paint('dark',a*bell(v-.89,.009))
  paint('bevel',a*(.27*(np.cos(X*.94)>0)))
 for i,tag in enumerate(SWATCH):
  paint(tag,rect(X,Y,384+28*(i%4),384+28*(i//4),410+28*(i%4),410+28*(i//4)))
 img=Image.fromarray(np.clip(pix+noise[:,:,None],0,255).astype('uint8'))
 img.save(out/(SET+kind+'.png'),optimize=True)

def build_model(kind,b):
 obj=Builder(b,'sleeveless_'+kind)
 x,y,z,r=b.x,b.y,b.z,b.raw
 a=np.abs(x)
 if kind=='top':
  # Collar and inward sweeping armhole; no large skin masks on the
  # shoulders and no material duplication across the exposed cut.
  edge=np.interp(y,[1.04,1.14,1.228,1.276,1.309,1.369,1.414],[.178,.168,.164,.130,.087,.059,.049])
  spread=.010+.006*ease(y,1.17,1.264)*(1-ease(y,1.264,1.35))
  obj.shell((y-1.037,1.414-y,edge-a),spread)
  obj.shell((y-1.371,1.414-y,.059-a),.015,tile=12)
 elif kind=='pants':
  obj.shell((y-.225,1.062-y,.232-a),.010+.004*ease(y,.793,.869))
  # The belt, one thigh band, hip pouch and actual deep cargo boxes
  # ride atop the pants as in the pitch rather than printed on them.
  obj.shell((y-1.005,1.061-y,.222-a),.022,tile=12)
  obj.shell((y-.817,.853-y,.215-a,x-.032),.021,tile=13)
  obj.shell((y-.743,.827-y,.215-a,-x-.034),.021,tile=13)
  obj.panel(octagon(0,1.036,.047,.051,.10),'legs',10,.018,.010,gap=.021,bevel=.89)
  obj.panel(octagon(-.132,.765,.078,.147,.13,-.006),'legs',7,.031,.015,gap=.021,bevel=.87)
  obj.panel(octagon(.125,.947,.073,.124,.14,.014),'legs',8,.024,.013,gap=.021,bevel=.88)
  obj.panel(octagon(.084,1.026,.048,.068,.12,.004),'legs',9,.019,.010,gap=.022,bevel=.89,back=True)
  obj.panel(octagon(-.085,1.026,.048,.068,.12,-.004),'legs',9,.019,.010,gap=.022,bevel=.89,back=True)
  for side in (-1,1):
   obj.panel(octagon(side*.087,.547,.089,.091,.19,side*.007),'legs',5,.018,.012,gap=.014,bevel=.82,soft=.005,guard=True)
 elif kind=='boots':
  pad=.011+.016*(1-ease(y,.012,.058))+.012*ease(y,.244,.302)
  obj.shell((.347-y,.217-a),pad)
  obj.shell((.347-y,y-.272,.216-a),.026,tile=12)
  obj.shell((y-.060,.178-y,.213-a),.019,tile=12)
  for side in (-1,1):
   obj.panel(octagon(side*.084,.318,.056,.038,.14),'legs',10,.013,.010,gap=.027,bevel=.8)
 n,a,t,m=obj.finish()
 return SET+kind,a,t,m

def run(src,out):
 out.mkdir(parents=True,exist_ok=True)
 b=Body(mesh(read(src,'female_body')))
 for kind in ('top','pants','boots'):
  make_art(kind,out)
  record=build_model(kind,b)
  stem=record[0]; emit(out,stem,[record],True)
  file=out/(stem+'.gltf')
  doc=json.loads(file.read_text())
  doc['images']=[{'uri':stem+'.png'}]
  doc['textures']=[{'source':0,'sampler':0}]
  doc['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
  doc['materials'][0]['name']='Sleeveless tactical cloth and utility pieces'
  if kind=='top':doc['materials'][0]['doubleSided']=True
  file.write_text(json.dumps(doc,separators=(',',':'))+'\n')
  print(stem,len(record[2]),'triangles',len(record[3]),'morphs')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('source',type=Path);p.add_argument('out',type=Path)
 a=p.parse_args();run(a.source,a.out)
