"""Paint additional eyes, brows and skin accents on the existing 256px face chart.

Usage: python build_expanded_face.py REFERENCE_FOLDER OUTPUT_ASSETS
The four supplied PNGs are named ref-1.png through ref-4.png in message order.
"""
from pathlib import Path
from sys import argv
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import map_coordinates
from build_retro_face import sample, smooth, srgb, TILE_W, TILE_H

# Outer-to-inner traced profiles: lifted inner innocent brow, flat descending
# determined brow, and the cropped eyebrow tuft in the blonde model.
BROWS=(
 # Ref 1: gentle steps toward the bridge with a lifted inner corner.
 ((10.7,33.9),(14.5,31.1),(19.5,29.3),(25.1,28.8),(29.7,29.2),
  (32.2,30.1),(32.2,31.8),(28.0,31.1),(23.2,31.0),(17.9,31.8),
  (13.9,33.1)),
 # Ref 2: relatively straight, assertive slant and a tapered inner point.
 ((11.0,27.7),(15.0,26.8),(20.5,28.7),(27.8,31.7),(33.3,34.5),
  (33.3,36.1),(28.0,34.4),(20.4,31.2),(14.0,29.3)),
 # Ref 3: tight, almost horizontal brow tuft with a one-texel outer taper.
 ((20.6,31.8),(22.,29.1),(25.2,28.9),(28.4,29.8),(29.4,31.2),
  (26.9,31.8),(22.9,31.7)),
)



def brows(index):
    art=Image.new('L',(80*4,96*4))
    d=ImageDraw.Draw(art)
    for flip in (False,True):
        d.polygon([((79-x if flip else x)*4,y*4) for x,y in BROWS[index]],fill=241)
    return np.asarray(art.resize((80,96),Image.Resampling.BOX))


# Source-space silhouettes traced tightly around the three lens/liner
# envelopes. Their pale grey facial textures cannot be reliably color-keyed
# against the pale grey whites of the eyes.
EYELIDS=(
 ((269,366),(276,361),(288,358),(322,358),(333,360),(344,366),
  (343,379),(340,389),(334,399),(326,406),(317,409),(296,409),
  (287,406),(278,399),(273,390),(271,378)),
 ((388,306),(408,307),(432,310),(453,312),(462,317),(459,330),
  (455,341),(452,350),(451,362),(433,362),(415,359),(400,358),
  (388,354),(380,349),(382,331),(385,316)),
 ((235,312),(241,303),(249,294),(267,294),(284,295),(300,299),
  (309,306),(312,315),(309,329),(302,340),(290,345),(269,346),
  (255,342),(247,335),(241,328)),
)


def eyes(img,i):
    y,x=np.indices((96,80),float)
    local=np.minimum(x,79-x)
    dx=local-22
    # Align to the local eye, then mirror the first three reference shapes
    # to remove any apparent asymmetry due to their camera angles.
    cx,cy,sx,sy=((310,386.4,3.48,3.13),(424,335,3.98,3.70),
                 (277,320,4.00,3.69),(478,608,8.42,7.58))[i]
    px=cx+dx*sx
    py=cy+(y-45.3)*sy
    if i==1:
        # Correct the reference's slight three-quarter perspective.
        py+=.45*dx
    if i==2:
        # Emphasize the flat top and angular lower outer corner.
        py+=-1.05*np.minimum(dx,0)+.32*np.maximum(dx,0)
    if i==3:
        right=x>=40
        px=np.where(right,775+(x-57)*8.42,px)
        py=np.where(right,608+(y-45.3)*7.58,py)
    rgb=sample(img,px,py)
    r,g,b=np.moveaxis(rgb,-1,0)
    chroma=np.maximum(g-r,b-r)
    dark=1-smooth(78.,138. if i<3 else 180.,r)
    competing_hair=smooth(172.,192.,r)*smooth(33.,65.,r-g)
    white=(1-smooth(8. if i<3 else 12.,17. if i<3 else 34.,r-g))
    cover=np.maximum(dark,white)
    cover*=1-competing_hair
    if i<3:
        edge=Image.new('L',(img.shape[1],img.shape[0]))
        ImageDraw.Draw(edge).polygon(EYELIDS[i],fill=255)
        matte=np.asarray(edge.filter(ImageFilter.GaussianBlur(.9)),float)/255.
        traced=map_coordinates(matte,[py,px],order=1,mode='nearest')
        cover=traced*np.maximum(cover,.82)
    cover*=smooth(35.0,37.4,y)*(1-smooth(53.2,55.3,y))
    cover*=1-smooth(10.8,13.0,abs(dx))
    iris=smooth(6,14,chroma)*smooth(40,90,r)*(1-smooth(193,218,r))
    if i==1:
        # The reference is green, but this atlas keeps the neutral slate
        # ink so all existing eye-color swatches work on this shape.
        lum=rgb @ [.2126,.7152,.0722]
        ink=np.dstack((lum*.84,lum*.93,lum*1.11))
        green=smooth(3.,13.,g-r)*smooth(2.,14.,g-b)
        strength=np.maximum(iris,green)
        rgb=rgb*(1-strength[...,None])+ink*strength[...,None]
        iris=np.maximum(iris,green*smooth(36,80,r))
    return srgb(np.dstack((rgb,cover*255))),srgb(iris*cover*255)


def accents():
    canvas=np.zeros((256,256,3),np.uint8)
    y,x=np.indices((96,80))
    rosy=np.zeros_like(x,dtype=float)
    eye_shadow=rosy.copy()
    for cx in (18.5,60.5):
        pad=(1-smooth(.12,1.0,np.hypot((x-cx)/9,(y-57.5)/4.7)))
        # Hard texel steps echo the small painted dashes in the references.
        pad=np.rint(pad*5)/5
        rosy=np.maximum(rosy,pad*.9)
    for cx in (22,57):
        shade=(1-smooth(.34,1.,np.hypot((x-cx)/12.9,(y-39.4)/4.8)))
        eye_shadow=np.maximum(eye_shadow,np.rint(shade*6)/6)
    points=[(12,57,.42),(15,55,.61),(16,59,.59),(19,56,.77),
            (21,61,.51),(22,57,.69),(24,55,.51),(26,59,.75),
            (29,57,.48),(32,60,.63),(35,58,.56),(37,61,.56),
            (40,57,.51),(43,59,.68),(46,57,.62),(49,60,.55),
            (52,56,.64),(54,59,.76),(57,56,.67),(59,61,.49),
            (61,57,.71),(64,55,.58),(65,59,.62),(67,57,.45)]
    canvas[:96,:80,0]=srgb(255*rosy)
    canvas[:96,:80,2]=srgb(255*eye_shadow)
    for px,py,weight in points:
        canvas[py,px,1]=round(255*weight)
    return canvas


def main(root,out):
    artwork=np.zeros((256,256,4),np.uint8)
    masks=np.zeros((256,256,3),np.uint8)
    for i in range(4):
        im=np.asarray(Image.open(root/f'ref-{i+1}.png').convert('RGB'),float)
        x,y=i%3*TILE_W,i//3*TILE_H
        rgba,iris=eyes(im,i)
        artwork[y:y+TILE_H,x:x+TILE_W]=rgba
        masks[y:y+TILE_H,x:x+TILE_W,0]=iris
        if i<3:
            masks[:TILE_H,x:x+TILE_W,1]=brows(i)
    out.mkdir(parents=True,exist_ok=True)
    for name,arr in (('retro_extra_eyes_256',artwork),('retro_extra_masks_256',masks),('retro_face_accents_256',accents())):
        Image.fromarray(arr).save(out/(name+'.png'),optimize=True)


if __name__=='__main__':
    main(*(Path(p) for p in argv[1:]))
