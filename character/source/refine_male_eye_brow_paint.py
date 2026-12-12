"""Refine only the male donor-eye and -brow atlases on the current v1.1.7.

Usage: refine_features.py BASE_ASSETS OUT_ASSETS
Preserves all eight saved IDs and the existing eye/brow tint handling.
"""
from argparse import ArgumentParser
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np

COLS, STRIDE, W = 3, 80, 80
NAMES = 'Almond Open Sharp Service Field Parade Maroon Navy'.split()

def origins(i):
    return STRIDE*(i%COLS),STRIDE*(i//COLS)

def sample(a,y,x):
    """Linearly shift sub-texel pixels without adding hue to transparent edges."""
    k=np.floor(y).astype(int)
    t=y-k
    low=a[np.clip(k,0,a.shape[0]-1),x]
    up=a[np.clip(k+1,0,a.shape[0]-1),x]
    t=t[(...,)+(None,)*(a.ndim-2)]
    return low*(1-t)+up*t

def extract_brows(src):
    legacy=np.asarray(Image.open(src/'retro_feature_masks_256.png').convert('RGB'))[:,:,1]
    extra=np.asarray(Image.open(src/'retro_extra_masks_256.png').convert('RGB'))[:,:,1]
    styles=np.asarray(Image.open(src/'wm_male_brows.png').convert('L'))
    y,x=np.mgrid[:80,:80]
    # Identical to the old male donor branch; do not edit any shared art.
    row=np.clip(np.floor(y-.20*(abs(x-39)-8)).astype(int),0,95)
    return [extra[row,x+80],legacy[96:176,80:160],extra[:80,160:240],
            *[styles[:80,i*80:(i+1)*80] for i in range(5)]]

def brow_crop(a,i):
    y,x=np.mgrid[:80,:80]
    arch=np.minimum(x,79-x).astype(float)
    # Outer tail a shade lower; inner tip held up to avoid an angry pinch.
    # Keep original character of each choice and use slightly de-angling for
    # stronger ID 3, ID 6 and ID 7 shapes rather than a universal rectangle.
    t=np.clip((arch-12)/23,0,1)
    s=np.square(t)*(3-2*t)
    beginning=(2.35,1.35,1.65,2.40,1.75,1.5,1.65,2.8)[i]
    ending=(.65,.75,1.05,-.30,.25,.40,.20,-.7)[i]
    offset=beginning+(ending-beginning)*s
    if i==0:
        # Approved Original: low straight center span with restrained tapered
        # ends, not the raised break of the donor's prior eyebrow.
        S=8; image=Image.new('L',(80*S,80*S))
        outline=[(12.1,32.85),(15.2,32.0),(21.0,31.85),(27.4,32.55),
                 (32.4,33.1),(34.15,34.25),(34.0,35.45),(29.8,35.1),
                 (23.1,34.6),(17.1,34.1),(12.15,33.45)]
        d=ImageDraw.Draw(image)
        for side in (0,1):
            d.polygon([((xx if side==0 else 80-xx)*S,yy*S) for xx,yy in outline],fill=255)
        paint=np.asarray(image).reshape(80,S,80,S).mean((1,3))
        # Discrete subtle variation reads as brow hairs, not a flat decal.
        paint*=np.clip(.945+.061*np.sin(x*2.16-y*2.71)+.03*np.sin(x*.51+y*3.57),.86,1.)
        return paint.round().astype(np.uint8)
    near=sample(a,y-offset,x)
    return np.rint(near).astype(np.uint8)

def eye_crop(rgba,tint,i):
    y,x=np.mgrid[:80,:80]
    lumin=rgba[:,:,:3].mean(-1)
    ap=(rgba[:,:,3]>.35*255)
    charcoal=ap&(lumin<81)&(y>37)&(y<=47)
    # Fit the lid's line independently of the aperture and its original
    # corner taper. Preserve the deliberate tilt of Almond and Maroon.
    mix=[.22,.19,.40,.31,.20,.29,.17,.24][i]
    offset=np.zeros(80)
    for a,b in [(0,40),(40,80)]:
        valid=charcoal[:,a:b].any(0)
        z=np.where(valid)[0]+a
        lid=np.argmax(charcoal[:,z],axis=0)
        if len(z)<3:continue
        core=abs(z-(z.max()+z.min())*.5)<.42*np.ptp(z)
        coef=np.polyfit(z[core],lid[core],1)
        sc=.25 if i==2 else .82
        center=z[core].mean()
        target=coef[1]+coef[0]*center+coef[0]*sc*(z-center)
        offset[z]=np.clip((target-lid)*mix,-.67,.67)
    pivot=np.sum(tint.astype(float)*y,axis=0)/np.maximum(1,tint.astype(float).sum(axis=0))
    pivot=np.where(tint.any(axis=0),pivot,47.5)
    blend=np.clip((pivot-y)/3.5,0,1)
    coord=y-offset[None,:]*blend
    # Move eye paint, alpha and tint together as premultiplied channels.
    alpha=rgba[:,:,3]/255.
    aa=sample(alpha,coord,x)
    rgb=sample(rgba[:,:,:3]*alpha[:,:,None],coord,x)/np.maximum(1.e-8,aa[:,:,None])
    t=sample(tint,coord,x)
    # Add weight on the underside of the lid. It's still the same
    # eye silhouette: don't paint past the corners or at the iris centre.
    ink=sample(charcoal.astype(float),coord,x)
    from_top=np.roll(ink,1,axis=0)
    stronger=(1-ink)*from_top*np.clip((pivot-y+.30)/2.5,0.,1.)
    stronger*=(aa>.42)&(y>=40)&(y<=46)
    stronger*=[.19,.17,.43,.23,.19,.22,.20,.25][i]
    rgb=rgb*(1-stronger[:,:,None])+np.array([29.,24.,26.])*stronger[:,:,None]
    rgb*=1-.12*ink[:,:,None]
    t*=1-.74*stronger
    out=np.dstack((np.clip(rgb,0,255),aa*255)).round().astype(np.uint8)
    out[out[:,:,3]<3]=0
    t=np.where(out[:,:,3]>2,np.clip(t,0,255),0).round().astype(np.uint8)
    return out,t

def build_eyes(src,dst):
    old=np.asarray(Image.open(src/'wm_male_eyes_256.png').convert('RGBA'))
    tint=np.asarray(Image.open(src/'wm_male_eye_tints_256.png').convert('L'))
    sh=Image.new('RGBA',(256,256)); ma=Image.new('L',(256,256))
    for i in range(8):
        ox,oy=origins(i)
        rgba,tm=eye_crop(old[oy:oy+80,ox:ox+80],tint[oy:oy+80,ox:ox+80],i)
        assert tm[rgba[:,:,3]==0].max()==0
        old_xy=(tint[oy:oy+80,ox:ox+80]>1).any(0)
        assert (tm[:,~old_xy]==0).all()
        sh.paste(Image.fromarray(rgba),(ox,oy));ma.paste(Image.fromarray(tm),(ox,oy))
    sh.save(dst/'wm_male_eyes_256.png',optimize=True)
    ma.save(dst/'wm_male_eye_tints_256.png',optimize=True)

if __name__=='__main__':
    p=ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    brows=extract_brows(args.source)
    sheet=Image.new('L',(256,256))
    for i,m in enumerate(brows):sheet.paste(Image.fromarray(brow_crop(m,i)),origins(i))
    sheet.save(args.output/'wm_male_brows.png',optimize=True)
    build_eyes(args.source,args.output)
