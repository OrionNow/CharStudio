"""Palette and single sleeve insignia repaint for the stock 1.1.5 coat UVs."""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
from PIL import Image


def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0,1)
 return t*t*(3-2*t)


def bar(z,left,right,edge=.58):
 return smooth(left-edge,left+edge,z)*(1-smooth(right-edge,right+edge,z))


def repaint(src):
 src=src.astype(float)
 out=src.copy()
 j,i=np.indices(src.shape[:2])
 x=i%256-128
 y=j+134
 front=i<256
 a=abs(x)
 # The source already has useful fabric folds, pocket and zipper ink.
 # Rebalance the dominant warm gabardine only, leaving hardware dark.
 v=src[:,:,:3].mean(axis=2)
 tan=smooth(111,157,v)*(1-smooth(14,27,src[:,:,0]-src[:,:,1]))
 tan*=smooth(0,6,src[:,:,1]-src[:,:,2])
 out[:,:,:3]+=tan[...,None]*[-9.,-10.,-9.]
 old=((x>=79)&(x<=105)&(y<209))
 # Stock 1.1.5 has two separate signed sleeve charts. Copy unmarked
 # opposite-sleeve fabric over the two old symbols before painting
 # one white band wrapping left and only one continuous cross.
 mirrored=np.clip((i//256)*256+128-x,0,511)
 out[old,:3]=out[j[old],mirrored[old],:3]
 def ink(rgb,mask):
  w=np.clip(mask,0,1)[...,None]
  out[:,:,:3]=out[:,:,:3]*(1-w)+np.asarray(rgb)*w
 cut=x-(y-181)*.026
 wrap=bar(cut,80.0,100.8)*bar(y,162,201)
 # Both charts show the same uninterrupted cream-white base.
 grain=.95*np.sin(i*1.6+j*.60)+.72*np.cos(j*.81-i*.34)
 side_shadow=2.0*np.cos((y-172)*.27)-1.2*np.sin(.25*x)
 shade=(grain+side_shadow)[...,None]
 ink(np.array([239.,235.,226.])+shade,wrap)
 border=bar(cut,80.7,82.1,.38)+bar(cut,98.9,100.4,.38)
 ink((193,185,175),wrap*border*.77)
 seam=(bar(cut,82.2,82.7,.28)+bar(cut,98.2,98.6,.28))*(np.cos(j*2.4)>.44)
 ink((251,245,233),wrap*seam*.75)
 # The front chart at y=177 maps to the forward/outer arm, not the
 # inner elbow. The back chart stays white; belt medic marking kept.
 u=cut-90.5
 v=y-(177.2+.034*(x-90.5))
 cross=(bar(u,-2.1,2.1,.38)*bar(v,-5.6,5.6,.38)+bar(u,-7.0,7.0,.38)*bar(v,-1.7,1.7,.38))
 ink(np.array([151.,49.,52.])+shade*.38,cross*wrap*front)
 # Cuffs remain beige; one restrained dark piping under their rim is
 # confined to the original outer, with no forearm color in this atlas.
 end=bar(a,106.6,109.5,.52)*bar(y,162,201)
 ink((114,104,96),end*.73)
 return np.uint8(np.clip(np.rint(out),0,255))


if __name__=='__main__':
 p=ArgumentParser(description=__doc__)
 p.add_argument('original_texture',type=Path)
 p.add_argument('output',type=Path)
 args=p.parse_args()
 if args.original_texture.resolve()==args.output.resolve():p.error('Use the original, unmodified source in a separate directory.')
 img=np.array(Image.open(args.original_texture).convert('RGBA'))
 if img.shape != (512,512,4):p.error('Expected the original 512px coat atlas.')
 Image.fromarray(repaint(img)).save(args.output,optimize=True)
