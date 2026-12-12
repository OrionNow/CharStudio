"""Fit the untouched Winged pigment to the Moe, Rectangular and Angular outlines.

Usage: python harmonize_winged_eyes.py PREVIOUS_ASSETS DESTINATION_ASSETS
Run on the preceding Retro Face Revision atlases. Winged, brow masks, and
palette response are kept unchanged. Nearest-texel transfer stays at 256px.
"""
from pathlib import Path
from sys import argv
from PIL import Image
import numpy as np

W,H=80,96
ART='retro_extra_eyes_256.png'
MASK='retro_extra_masks_256.png'


def column_span(alpha, left, right):
    samples={}
    for x in range(left,right):
        rows=np.flatnonzero(alpha[:,x]>=112)
        if len(rows)>1:
            # Ignore isolated, almost transparent outside marks in the
            # reference; use the dominant coherent column of the eye.
            groups=np.split(rows,np.flatnonzero(np.diff(rows)>1)+1)
            run=max(groups,key=len)
            if len(run)>1:samples[x]=(run[0],run[-1])
    return samples


def transfer(master,pigment,target,style):
    art=np.zeros_like(target)
    iris=np.zeros((H,W),np.uint8)
    for xlo,xhi in [(8,37),(43,72)]:
        canonical=column_span(master[...,3],xlo,xhi)
        outline=column_span(target[...,3],xlo,xhi)
        l,r=min(outline),max(outline)
        c0,c1=min(canonical),max(canonical)
        for x,(top,bottom) in outline.items():
            middle=(l+r)*.5
            width=max(1.,(r-l)*.5)
            u=(x-middle)/width
            nearest=min(canonical,key=lambda p:abs(p-(c0+(x-l)/max(1,r-l)*(c1-c0))))
            ink_top,ink_bottom=canonical[nearest]
            # Keep the Moe eye a little taller, the rectangle's flat
            # edge, and the lifted outer corner of the angular outline.
            if style==0 and abs(u)<.68:
                top-=1
                bottom+=1 if abs(u)<.58 else 0
            elif style==1:
                top=int(np.clip(top,39,40))
                bottom=int(np.clip(bottom,50,52))
            elif style==2 and ((x<40 and u<-.55) or (x>=40 and u>.55)):
                top-=1
            candidates=np.flatnonzero(master[:,nearest,3]>=112)
            for y in range(top,bottom+1):
                t=(y-top)/max(1,bottom-top)
                ordinate=ink_top+t*(ink_bottom-ink_top)
                sample=min(candidates,key=lambda row:abs(row-ordinate))
                source_x=nearest
                if abs(u)>=.77 and .37<t<.90 and master[sample,nearest,:3].mean()<84:
                    # The Winged outer flick is only a couple of texels
                    # tall; stretching a whole source column would turn it
                    # into a vertical border on Rectangular and Moe. Bring
                    # in the immediately adjacent sclera pigment below it.
                    direction=1 if u<0 else -1
                    for shift in (1,2,3):
                        nx=nearest+shift*direction
                        if nx not in canonical:continue
                        low,high=canonical[nx]
                        ny=int(round(low+t*(high-low)))
                        rgb=master[ny,nx,:3]
                        if master[ny,nx,3]>=112 and pigment[ny,nx]<45 and rgb.mean()>106:
                            source_x,sample=nx,ny
                            break
                art[y,x,:3]=master[sample,source_x,:3]
                art[y,x,3]=master[sample,source_x,3]
                iris[y,x]=pigment[sample,source_x]
    return art,iris


def main(source,dest):
    incoming=np.asarray(Image.open(source/ART).convert('RGBA'))
    masks=np.asarray(Image.open(source/MASK).convert('RGB'))
    out=incoming.copy()
    painted=masks.copy()
    winged,pigment=incoming[H:2*H,:W],masks[H:2*H,:W,0]
    for i in range(3):
        region=np.s_[:H,W*i:W*(i+1)]
        eye,iris=transfer(winged,pigment,incoming[region],i)
        out[region]=eye
        painted[region+(0,)]=iris
    Image.fromarray(out).save(dest/ART,optimize=True)
    Image.fromarray(painted).save(dest/MASK,optimize=True)


if __name__=='__main__':
    main(*(Path(x) for x in argv[1:]))
