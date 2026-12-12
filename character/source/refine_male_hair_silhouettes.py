"""Independent neutral revisions for five male hair options; no head transform."""
from pathlib import Path
import argparse
import json
import zlib
import numpy as np

def step(x,a,b):
 t=np.clip((x-a)/(b-a),0,1)
 return t*t*(3-2*t)

def positions(p, name):
 x,y,z=p.T
 q=p.copy()
 back=1-step(z,-.068,.037)
 if name in ('Hair','Hair2'):
  # Only lower the rear shape; brow/visible fringe and forehead remain still.
  rise=step(y,1.452,1.514)*(1-step(y,1.586,1.658))
  delta=(.022 if name=='Hair' else .019)*back*rise
  q[:,1]-=delta
  q[:,2]-=.004*back*rise
 elif name in ('Hair3','Hair7'):
  # Lower volume near the crown and side sculpts, not the already long nape.
  long=name=='Hair7'
  side=step(abs(x),.040,.109)*(1-step(y,1.635,1.690))
  temples=step(z,-.043,.063)*(1-step(z,.072,.123))
  no_fringe=1-step(z,.081,.139)
  lower=step(y,1.490 if long else 1.457,1.601 if long else 1.571)
  drop=(.013 if long else .016)*lower*(.80+.20*no_fringe)*(1-.70*step(y,1.624,1.667))
  q[:,1]-=drop
  q[:,0]-=np.sign(x)*side*no_fringe*(.019 if long else .017)*(.83+.17*temples)
  q[:,2]-=.003*side*temples
  # Cover between coarse vertices at the high crown sheet. The clearance
  # recovery is deliberately independent of the new lower side silhouette.
  protect=step(y,1.579,1.623)*(1-step(y,1.655,1.681))
  radius=np.maximum(np.linalg.norm(p[:,(0,2)]+[0,.004],axis=1),.001)
  q[:,0]+=.007*protect*x/radius
  q[:,2]+=.007*protect*(z+.004)/radius
  q[:,1]+=.0035*protect
 elif name=='Hair6':
  # Side wedges hug the head behind the ear, then taper into existing nape.
  swoop=step(abs(x),.038,.082)*(1-step(abs(x),.104,.137))
  behind=step(z,-.117,-.061)*(1-step(z,-.026,.020))
  level=step(y,1.442,1.499)*(1-step(y,1.562,1.618))
  weight=swoop*behind*level
  q[:,0]+=np.sign(x)*.018*weight
  q[:,1]-=.011*weight
  q[:,2]-=.005*weight
 return q

def normal_field(gl,p,f,shading):
 tr=p[f]; fn=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])
 out=np.zeros_like(p)
 for k in f.T:np.add.at(out,k,fn)
 return gl.norm(out)

def apply(gl,cut,head,source,index):
 name,a,f,m=gl.mesh(source,index)
 p=a['POSITION'].astype(float)
 _,body,faces,targets=head
 skin=body['POSITION']; square=skin+targets['LowerChin']['POSITION']
 faces=faces[skin[faces,1].max(axis=1)>1.393]
 def fitted(q,base):
  # The outer scalp shell matters, but do not push the buried roots out to
  # the skin surface. Constrain only where displacement would create a NEW
  # crossing of the neutral or square-jaw male head.
  affected=(np.linalg.norm(q-base,axis=1)>1.e-4)
  ids=np.flatnonzero(affected)
  b=base[ids];r=q[ids]
  before_skin=np.maximum(cut(skin,faces,b),cut(square,faces,b))
  after_skin=np.maximum(cut(skin,faces,r),cut(square,faces,r))
  b_h=b[:,(0,2)]+[0,.004];r_h=r[:,(0,2)]+[0,.004]
  ratio=np.linalg.norm(r_h,axis=1)
  before_clear=np.linalg.norm(b_h,axis=1)-before_skin
  min_clear=np.maximum(.005,np.minimum(.009,before_clear))
  close=np.isfinite(before_skin)&np.isfinite(after_skin)&(before_clear>.002)
  push=np.where(close,np.maximum(0,after_skin+min_clear-ratio),0)
  # Individual cut overshoot is limited; lower behind the neck rather than
  # artificially inflating the crown across a single coarse triangle.
  push=np.minimum(push,.014)
  correction=r_h/np.maximum(ratio[:,None],1.e-6)*push[:,None]
  q[np.ix_(ids,[0,2])]+=correction
  return q
 q=fitted(positions(p,name),p)
 memo=normal_field(gl,p,f,a['NORMAL'])
 dst=normal_field(gl,q,f,a['NORMAL'])
 a['POSITION']=q
 initial=a['NORMAL'].astype(float)
 a['NORMAL']=gl.norm(initial+.84*(dst-memo))
 for key, morph in m.items():
  if key.startswith('Height'): continue # stature stays exactly rigid
  old=p+morph['POSITION']
  exact=fitted(positions(old,name),old)
  # Work relative to the new neutral fitted shape and keep the old brim/
  # visor transition below the visible band, with a local clearance cap.
  if key=='CapFit':
   var=old[:,1];bit=step(var,1.586,1.612)*(1-step(var,1.631,1.660))*step(old[:,2],.016,.085)
   exact[:,2]-=np.maximum(exact[:,2]-old[:,2],0)*bit
  if key=='VisorFit':
   bit=step(old[:,1],1.484,1.512)*(1-step(old[:,1],1.554,1.588))*step(old[:,2],.030,.087)
   exact[:,2]-=np.maximum(exact[:,2]-old[:,2],0)*bit
  morph['POSITION']=exact-q
  if 'NORMAL' in morph:
   n=initial+morph['NORMAL']
   nold=normal_field(gl,old,f,n)
   nf=normal_field(gl,exact,f,n)
   morph['NORMAL']=gl.norm(n+.84*(nf-nold))-a['NORMAL']
 print(f'{name}: Y {p[:,1].min():.4f}→{q[:,1].min():.4f}, width {np.ptp(p[:,0]):.4f}→{np.ptp(q[:,0]):.4f}, max vertex change {np.linalg.norm(q-p,axis=1).max():.4f}')
 return name,a,f,m

def encode_patch(doc,buf,idx,values):
 a=doc['accessors'][idx];v=doc['bufferViews'][a['bufferView']]
 assert a['type']=='VEC3' and a['componentType']==5126
 tgt=np.ndarray((a['count'],3),dtype='<f4',buffer=buf,
  offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',12),4))
 tgt[:]=values
 if 'min' in a:
  a['min']=tgt.min(0).tolist();a['max']=tgt.max(0).tolist()

def main(project,out):
 import sys
 sys.path.insert(0,str(project/'character/source'))
 import transplant_head as gl
 from fit_study_male_head import cut_radii
 source=gl.read(project/'character/assets','male_body')
 doc,original=source
 buf=bytearray(original)
 head=gl.mesh(source,0)
 names={'Hair','Hair2','Hair3','Hair6','Hair7'}
 for i,meta in enumerate(doc['meshes']):
  if meta['name'] not in names:continue
  names.remove(meta['name'])
  _,a,f,m=apply(gl,cut_radii,head,source,i)
  pr,=meta['primitives']
  for k in ('POSITION','NORMAL'):
   encode_patch(doc,buf,pr['attributes'][k],a[k])
  for (key,shape),tgt in zip(m.items(),pr['targets']):
   if key.startswith('Height'):continue
   for k in ('POSITION','NORMAL'):
    if k in shape:encode_patch(doc,buf,tgt[k],shape[k])
 assert not names,names
 doc.setdefault('asset',{}).setdefault('extras',{})['buffer_crc']=hex(zlib.crc32(buf))
 out.mkdir(parents=True,exist_ok=True)
 (out/'male_body.gltf').write_text(json.dumps(doc,separators=(',',':'))+'\n')
 (out/doc['buffers'][0]['uri']).write_bytes(buf)

if __name__=='__main__':
 a=argparse.ArgumentParser()
 a.add_argument('project',type=Path);a.add_argument('out',type=Path)
 arg=a.parse_args()
 assert arg.out.resolve()!=arg.project.resolve()/'character/assets'
 main(arg.project.resolve(),arg.out.resolve())
