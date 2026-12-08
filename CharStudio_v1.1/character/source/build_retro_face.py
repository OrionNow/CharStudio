"""Bake the CharStudio mockup triptychs into 256 x 256 face UV textures.

Usage: python build_retro_face.py OLD_ASSETS MOCKUP_DIRECTORY OUTPUT_ASSETS
The input directory contains the approved CharStudio Eye, Eyebrow and Mouth
Options images. Only the selected pigments are transferred; the original
head's skin palette, chart, and geometry are retained.
"""
from pathlib import Path
from sys import argv
from PIL import Image, ImageDraw
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

TILE_W, TILE_H = 80, 96


def smooth(a,b,x):
    r=np.clip((x-a)/(b-a),0,1)
    return r*r*(3-2*r)


def srgb(arr):
    return np.rint(np.clip(arr,0,255)).astype(np.uint8)


def sheet(root,name):
    img=np.asarray(Image.open(root/f'CharStudio-{name}-Options.png').convert('RGB'),float)
    return np.split(img,3,axis=1)


def sample(panel,x,y):
    return np.stack([map_coordinates(panel[...,i],[y,x],order=1,mode='nearest') for i in range(3)],-1)


def plate(root):
    def load(name):
        return np.asarray(Image.open(root/('transplant_'+name+'.png')).convert('RGB').resize((256,256),Image.Resampling.BOX),float)
    neck=load('head_skin')
    result=load('head_atlas')
    result[96:]=neck[96:]
    face=load('face_clean')[:96,:80].copy()
    y,x=np.indices(face.shape[:2])
    # Erase the former baked mouth and any remnants in the old eye whites.
    # Same-row interpolated cheek skin keeps the tint/neck match.
    for mid in (22,58):
        lo,hi=mid-13,mid+13
        edge=np.clip((x-lo)/(hi-lo),0,1)
        fill=face[:,lo,None,:]*(1-edge[...,None])+face[:,hi,None,:]*edge[...,None]
        oval=np.hypot((x-mid)/14.,(y-45)/13.)
        mix=1-smooth(.66,1.0,oval)
        face=face*(1-mix[...,None])+fill*mix[...,None]
    cols=np.arange(23,57)
    for row in range(68,84):
        t=(row-67)/17
        fill=face[67,cols]*(1-t)+face[84,cols]*t
        strength=1-smooth(.72,1.,np.hypot((cols-39.5)/16.,(row-76)/10.))
        face[row,cols]=face[row,cols]*(1-strength[:,None])+fill*strength[:,None]
    # Tone down the older smooth eye socket shading and keep coarse stepped
    # cheek tones with a restrained warm dither, like the mockup artwork.
    clean=gaussian_filter(face,(.7,.7,0))
    field=smooth(8,16,x)*(1-smooth(63,75,x))*smooth(15,25,y)*(1-smooth(81,94,y))
    quant=np.rint(clean/4)*4
    face=face*(1-field[...,None]*.82)+quant*field[...,None]*.82
    for cx in (19,61):
        z=np.hypot((x-cx)/8,(y-57)/3.7)
        blush=(1-smooth(.38,1,z))*(.65+.35*((x//2+y//2)%3==0))
        face-=blush[...,None]*np.array([.5,4.1,4.3])
    result[:96,:80]=face
    return result


def register_eyes(panel):
    y,x=np.indices((96,80))
    sy=(y-45.8)*5.38+347.
    # The left and right eye are centered independently but land on the
    # character's existing facial chart; neither UV nor geometry is moved.
    sx=np.where(x<40,(x-22)*5.13+275,(x-57)*5.13+450)
    rgb=sample(panel,sx,sy)
    r,g,b=np.moveaxis(rgb,-1,0)
    # Dark liner and the cool chart of iris/whites are separated from
    # the peach model beneath. Keep palette-tint weight only on blue ink.
    neutral=1-smooth(12.,32.,r-g)
    dark=1-smooth(128.,199.,r)
    cover=np.maximum(neutral,dark)
    cover*=smooth(37.,39.,y)*(1-smooth(52.5,54.5,y))
    cover*=smooth(9.,11.,x)*(1-smooth(69.,72.,x))
    cover*=(1-smooth(15.,18.,np.minimum(abs(x-22),abs(x-57))))
    # Remove samples of blonde shell beyond the actual painted eyelids.
    hair=smooth(8.,33.,g-b)*smooth(1.,19.,r-g)
    cover*=1-hair
    iris=cover*smooth(3.,15.,b-r)*smooth(42.,103.,r)*(1-smooth(189.,224.,r))
    return rgb,cover,iris


# Each polygon is a trace of the corresponding approved brow, fit to the
# face chart. A trace avoids importing the blonde fringe along the outer
# brow edge; its ink must follow the selected hair color, not the mockup RGB.
BROW_TRACES=(
    ((10.5,32.9),(13.4,30.2),(17.4,28.9),(21.2,29.1),(26.,30.7),
     (31.8,34.2),(33.2,36.0),(30.,35.4),(25.,33.0),(20.9,31.7),
     (17.5,31.0),(14.1,31.5)),
    ((10.6,31.9),(14.2,30.5),(21.5,30.4),(28.8,31.),(33.1,31.5),
     (33.2,33.7),(28.5,33.3),(21.2,32.6),(14.8,32.1)),
    ((10.8,32.0),(14.1,28.0),(17.8,26.0),(20.8,26.8),(26.1,30.0),
     (32.8,34.1),(33.3,36.1),(29.5,35.1),(25.1,32.6),(20.5,29.8),
     (17.4,28.7),(14.7,29.5)),
)

def register_brows(index):
    canvas=Image.new('L',(80*4,96*4))
    draw=ImageDraw.Draw(canvas)
    design=BROW_TRACES[index]
    for flip in (False,True):
        draw.polygon([((79-x if flip else x)*4,y*4) for x,y in design],fill=239)
    return np.asarray(canvas.resize((80,96),Image.Resampling.BOX),float)/255.


def register_mouth(panel):
    y,x=np.indices((96,80))
    # Keep the little lip line directly below the model's existing nose.
    sx=(x-39.5)*5.+361.
    sy=(y-75.4)*5.3+469.
    rgb=sample(panel,sx,sy)
    r,g,b=np.moveaxis(rgb,-1,0)
    alpha=np.maximum(1-smooth(159,192,g),1-smooth(19,29,r-g))
    alpha*=1-smooth(.70,1.,np.hypot((x-39.5)/9.2,(y-75.4)/5.2))
    return rgb,alpha


def main(source,mockups,out):
    clean=plate(source)
    eyes=sheet(mockups,'Eye'); mouths=sheet(mockups,'Mouth')
    art=np.zeros((256,256,4),np.uint8)
    mask=np.zeros((256,256,3),np.uint8)
    for i in range(3):
        x0=i*TILE_W
        xs=slice(x0,x0+TILE_W)
        eye,coverage,iris=register_eyes(eyes[i])
        mouth,a=register_mouth(mouths[i])
        art[:TILE_H,xs]=srgb(np.dstack((eye,255*coverage)))
        art[TILE_H:2*TILE_H,xs]=srgb(np.dstack((mouth,255*a)))
        mask[:TILE_H,xs,0]=srgb(255*iris)
        mask[TILE_H:2*TILE_H,xs,1]=srgb(255*register_brows(i))
    out.mkdir(parents=True,exist_ok=True)
    for name,texture in [('retro_face_256',srgb(clean)),('retro_features_256',art),('retro_feature_masks_256',mask)]:
        Image.fromarray(texture).save(out/(name+'.png'),optimize=True)


if __name__=='__main__':
    main(*(Path(arg) for arg in argv[1:]))
