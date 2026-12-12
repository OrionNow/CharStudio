"""Paint the reference-inspired Bright Oval eyes on the existing 256px sheet.

Uses the Winged atlas for the neutral lash, sclera and iris palette. The
drawn oval and restrained glints follow the supplied character. Existing
option tiles and brows stay unchanged.
"""
from pathlib import Path
from sys import argv
import numpy as np
from PIL import Image,ImageDraw

W,H=80,96
X,Y=80,96

OUTLINE=((10.3,40.5),(12.4,37.7),(16.5,36.4),(21.8,36.2),
 (26.1,37.1),(30.4,40.0),(33.5,43.5),(34.3,45.0),(32.1,48.2),
 (29.8,51.4),(26.2,52.9),(21.8,53.5),(17.9,52.2),(14.3,49.5),
 (12.2,45.9))
UPPER=((9.8,38.7),(12.5,37.9),(16.3,36.2),(21.5,35.8),(25.6,36.6),
 (30.1,38.7),(34.7,44.4),(34.,45.0),(31.7,43.1),(28.2,40.6),
 (24.6,39.1),(20.7,38.5),(16.1,39.1),(13.2,40.8),(11.4,42.4))
LASHES=(
 ((14.1,37.6),(9.4,38.2),(11.5,40.1),(13.9,39.9)),
 ((12.5,39.5),(9.3,40.4),(11.8,41.8),(13.5,41.0)),
)


def rasterize(shapes,mirror):
    dim=(W*8,H*8)
    canvas=Image.new('L',dim)
    draw=ImageDraw.Draw(canvas)
    for points in shapes:
        draw.polygon([((79-x if mirror else x)*8,y*8) for x,y in points],fill=255)
    return np.asarray(canvas.resize((W,H),Image.Resampling.BOX),float)/255


def shape_builder(winged):
    art=np.zeros((H,W,4),float)
    mask=np.zeros((H,W),float)
    y,x=np.indices((H,W))
    for mirror in (False,True):
        xlocal=79-x if mirror else x
        outline=rasterize([OUTLINE],mirror)
        bold=rasterize([UPPER,*LASHES],mirror)
        opaque=np.maximum(outline,bold)
        # Move the iris/pupil assembly 1.5 atlas pixels inward on each
        # eye. Mirroring the coordinates keeps the correction symmetric.
        gaze_x=23.65
        rho=np.hypot((xlocal-gaze_x)/7.35,(y-44.7)/8.05)
        inside=rho<=1
        pupil=np.hypot((xlocal-gaze_x)/2.52,(y-44.4)/4.38)<1
        # Winged's lighter iris crescent sits under a smoky pupil; start
        # it above the very bottom rather than filling the oval with ink.
        bands=np.array([40.2,42.6,44.5,46.3,48.2])
        level=np.sum(y[...,None]+.20*abs(xlocal-gaze_x)[...,None]>=bands,axis=-1)
        ink=np.array([winged[row,col,:3] for row,col in
                      [(41,23),(43,23),(44,23),(45,22),(47,23),(48,22)]],float)
        lower_arc=(rho>.83)&inside&(y>=46)&(y<=51)
        glint_a=((xlocal-(gaze_x-2.6))/1.18)**2+((y-41.6)/1.56)**2<=1
        glint_b=((xlocal-(gaze_x+2.35))/.84)**2+((y-47.15)/1.05)**2<=1
        glints=(glint_a|glint_b)&inside
        whites=np.where((y<42)[...,None],winged[42,17,:3],winged[45,18,:3]).astype(float)
        inner_white=(xlocal>29)&(y>=42)&(y<49)
        sclera=np.where(inner_white[...,None],winged[45,29,:3],whites)
        color=np.where(inside[...,None],ink[level],sclera)
        color=np.where((pupil&inside)[...,None],winged[42,23,:3],color)
        color=np.where(lower_arc[...,None],winged[47,24,:3],color)
        color=np.where(glints[...,None],winged[45,29,:3],color)
        lower=(1-np.roll(outline,-1,axis=0))*outline*(y>47)*.36
        lash_alpha=np.maximum(lower,bold)
        color=color*(1-lash_alpha[...,None])+winged[38,16,:3]*lash_alpha[...,None]
        over=opaque>0
        art[over,:3]=color[over]
        art[over,3]=opaque[over]*255
        tint=inside*outline*(1-lash_alpha)*(~pupil)*(~glints)
        mask=np.maximum(mask,tint*255)
    return np.rint(art).astype(np.uint8),np.rint(mask).astype(np.uint8)


def build(src,out):
    names=['retro_extra_eyes_256.png','retro_extra_masks_256.png']
    art=np.array(Image.open(src/names[0]).convert('RGBA'))
    mask=np.array(Image.open(src/names[1]).convert('RGB'))
    tile=np.s_[Y:Y+H,X:X+W]
    assert np.any(art[H:H*2,:W,3]),'Missing Winged palette tile.'
    bright,iris=shape_builder(art[H:H*2,:W])
    art[tile]=bright
    mask[tile+(0,)]=iris
    Image.fromarray(art).save(out/names[0],optimize=True)
    Image.fromarray(mask).save(out/names[1],optimize=True)

if __name__=='__main__':
    build(*(Path(p) for p in argv[1:]))
