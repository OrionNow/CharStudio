"""Create four 256 px pixel-art hair atlases for the original donor UVs.

Rebuild: python character/source/build_retro_hair.py character/assets
Alpha stores the hair-dye mask, not transparency (128 fixed, 255 dyed). Extra metallic/fabric
accessories retain their authored colors from the donor atlas.
"""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
from PIL import Image

SIZE = 256
# Per cut: strand start, widths, broad highlight start/end, and optical sweep.
CUTS = (
    (79, (4, 5, 5, 7, 6, 8, 5, 6, 6, 4, 6, 5, 6, 5, 7, 5), 13., 32., 1.),
    (78, (5, 5, 6, 4, 7, 7, 5, 5, 5, 8, 6, 4, 6, 5, 5, 7), 15., 36., -2.4),
    (78, (4, 6, 4, 5, 7, 4, 5, 7, 5, 5, 5, 4, 7, 6, 5, 7), 18., 39., 2.3),
    (78, (5, 5, 5, 7, 4, 5, 6, 7, 6, 4, 5, 6, 5, 7, 5, 6), 15., 35., 2.9),
)

def hair_atlas(atlas, mask, style):
    start, widths, sheen, low, sweep = CUTS[style]
    # Step the left/right strand drift at texel scale. Wide clumps and a
    # shallow shift read as painted locks instead of dense one-pixel noise.
    y,x=np.indices((SIZE,SIZE))
    u=x-np.rint(sweep*np.sin((y-8)*.043)+.9*np.sin(y*.10+.9*style))
    limits=start+np.r_[0,np.cumsum(widths)]
    strand=np.clip(np.searchsorted(limits,u,side='right')-1,0,len(widths)-1)
    side=u-limits[strand]
    span=np.asarray(widths)[strand]
    core=(side>0)&(side<span-1)
    sharp=(side==1) | ((side==2)&(span>=7))
    i=strand
    rng=np.random.default_rng(386+style*103)
    root=np.array([-4.,3.,-2.,0.,6.,-3.,1.,-1.,4.,-4.,3.,-2.,0.,3.,-4.,0.])[i]
    root+=np.clip((atlas[:,:,1]-166.)*.42,-7.,7.)
    root+=np.where(core,1.0,-5.0)+np.where(sharp,3.,0.)
    root+=np.rint(2.5*np.sin(y*.078+style*.4))
    coherent = np.array((182.,163.,118.))+root[:,:,None]*np.array((1.,.98,.85))
    # Each lobe of the broad sheen is cut at a strand boundary and at a
    # small variation in chart height. Lower band is sparser and shines on
    # side locks/tails instead of returning an even stripe.
    strand_offset=np.array([-4,-4,-3,-4,-3,-2,-1,1,1,2,3,4,4,3,2,1])
    salt=rng.integers(-2,3,len(widths))
    band_height=np.array([2,3,4,3,4,5,4,4,5,5,4,4,3,5,4,2])
    if style==0:
        # Long linked crown glints and broken side/tail reflection.
        broad=np.array([.20,.65,.62,.87,.80,.63,.52,.57,.77,.85,.72,.75,.54,.46,.61,.25])
        scatter=np.array([.72,.08,.63,.38,.76,.84,.41,.66,.07,.57,.43,.09,.70,.27,.15,.50])
    else:
        broad=rng.choice(np.array([.32,.45,.56,.62,.73,.82]),len(widths))
        scatter=rng.choice(np.array([.06,.14,.33,.42,.59,.72]),len(widths))
    crown_row=sheen+(strand_offset[i]+salt[i])*.83+.55*(side>span/2)
    primary=(y>=crown_row)&(y<crown_row+band_height[i])&core
    lip=(y>=crown_row+band_height[i])&(y<crown_row+band_height[i]+2)&core
    tail_row=low-(strand_offset[i]+salt[i])*.78
    tail=(y>=tail_row)&(y<tail_row+2+((i%4)>0))&core
    secondary=(y>=tail_row-2)&(y<tail_row)&sharp
    paint=np.maximum(broad[i]*primary,scatter[i]*tail)
    paint=np.maximum(paint,.22*lip+.27*secondary*scatter[i])
    # Deliberate high chips with warm shoulders, and a quieter rounded base.
    highlight=np.array((232.,210.,163.))
    rgb=np.rint(coherent*(1-paint[:,:,None])+highlight*paint[:,:,None])
    dye=mask[:,:,1]>=128
    canvas=atlas.copy()
    canvas[dye,:3]=np.clip(rgb,0,255)[dye]
    canvas[:,:,3]=np.where(dye,255,128)
    return Image.fromarray(canvas.astype(np.uint8),'RGBA')

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('assets',type=Path)
    path=parser.parse_args().assets
    atlas=Image.open(path/'transplant_head_atlas.png').convert('RGBA')
    masks=Image.open(path/'transplant_head_regions.png').convert('RGBA')
    atlas=np.asarray(atlas.resize((SIZE,SIZE),Image.Resampling.BOX),dtype=float)
    masks=np.asarray(masks.resize((SIZE,SIZE),Image.Resampling.NEAREST))
    for style in range(4):
        hair_atlas(atlas,masks,style).save(path/f'retro_hair_{style+1}.png',optimize=True)

if __name__=='__main__':
    main()
