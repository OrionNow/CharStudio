"""Narrow the male dark lash tails without resizing the eye or tint atlas.

Usage: reduce_lash_width.py SOURCE_ASSETS OUTPUT_ASSETS
Keeps the 80-px tiled ID layout and all existing base-color/iris layers.
"""
from argparse import ArgumentParser
from pathlib import Path
from PIL import Image
import numpy as np

LABELS=('Almond','Open','Sharp','Service','Field','Parade','Maroon','Navy')
# The visible aperture starts later than the tapered outer lashes. Stop
# 1–3 pixels of dark overhang earlier while retaining each lid silhouette.
OUTER=(14.6,14.05,13.7,14.55,14.1,14.65,13.85,14.5)
INNER=(32.25,32.75,32.9,32.45,32.65,32.6,32.9,32.65)

def smooth(a,b,x):
    q=np.clip((x-a)/(b-a),0.,1.)
    return q*q*(3-2*q)

def build(src,dst):
    dst.mkdir(parents=True,exist_ok=True)
    atlas=np.array(Image.open(src/'wm_male_eyes_256.png').convert('RGBA'))
    ir=np.array(Image.open(src/'wm_male_eye_tints_256.png').convert('L'))
    y,x=np.mgrid[:80,:80]
    for i,label in enumerate(LABELS):
        u,v=(i%3)*80,(i//3)*80
        data=atlas[v:v+80,u:u+80]
        mask=ir[v:v+80,u:u+80]
        tone=data[:,:,:3].mean(-1)
        # Evaluate each eye in its original physical left-to-right chart.
        anchor=np.minimum(x,79-x).astype(float)
        old_alpha=data[:,:,3].copy()
        dark=1.-smooth(78,124,tone)
        runs=np.where((dark>.52)&(old_alpha>80)&(mask<12),y,57)
        top=runs.min(axis=0)
        top=np.minimum(top,43.7)
        line_window=(1.-smooth(top[None,:]+2.45,top[None,:]+4.15,y))*smooth(36.,39.,y)
        extent=smooth(OUTER[i]-.82,OUTER[i]+1.88,anchor)*(1.-smooth(INNER[i]-.22,INNER[i]+1.55,anchor))
        # A colored or highlighted pixel belongs to the eye, not the lash.
        protected=(mask>0)|(tone>=135)
        weight=np.where(protected,0.,dark*line_window*(1.-extent))
        new_alpha=np.rint(old_alpha.astype(float)*(1.-weight)).astype(np.uint8)
        data[:,:,3]=new_alpha
        data[new_alpha==0]=0
        assert np.array_equal(old_alpha[mask>0],new_alpha[mask>0])
        drop=int((old_alpha.astype(int)-new_alpha.astype(int)).sum())
        assert drop>0
        b=(old_alpha>135)&(new_alpha<135)
        print(f'{label:7s}  {drop/255.:5.1f} texels lash coverage removed, {b.sum():2d} moved below half coverage')
    Image.fromarray(atlas,'RGBA').save(dst/'wm_male_eyes_256.png',optimize=True)

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();build(a.source,a.output)
