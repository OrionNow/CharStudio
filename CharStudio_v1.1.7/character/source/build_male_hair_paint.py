"""Paint 256 px male lock atlases using the female hair's stepped palette.

Use upper UV2 scalp wrap (seam at back, front centered at U=.5), and
lower UV2 root-to-tip islands. No RGB palette is baked into a style selection.
"""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image

SIZE = 256
BASE = np.array([169.,153.,120.])
LIGHT = np.array([227.,207.,171.])
SHADE = np.array([118.,103.,83.])
# Furrow count, swept drift, crown sheen height, root-to-tip flow.
CUT = [(19,.025,.150,.08),(16,-.085,.172,.17),(20,.076,.165,.13),(21,.019,.187,.08),
       (16,-.065,.155,.17),(21,-.048,.174,.14),(22,.041,.160,.09)]

def atlas(i):
    count,sweep,band,tip_drift=CUT[i-1]
    rng=np.random.default_rng(6107+i*71)
    ys,xs=np.indices((SIZE,SIZE))
    u=(xs+.5)/SIZE;v=(ys+.5)/SIZE
    lock=v>=.65
    # Low-frequency strands grouped in neighboring lobes. Small pixel
    # islands follow the same direction rather than adding random noise.
    u0=(u+sweep*np.sin(v*7.0)+.012*np.sin(v*12.4+i))%1.0
    u0=np.where(lock,(u+tip_drift*(v-.83)**2*np.sign(sweep))%1.0,u0)
    t=u0*count
    c=np.floor(t).astype(int)
    f=t-c
    value=np.take(rng.uniform(-.06,.075,count),c)
    wave=.008*np.sin(c*1.22+i)+.010*np.cos(t*.37)
    glint_y=band+wave+.020*np.sin(u*6.29+.3*i)
    # A broader crown reflection broken into groups of painted locks.
    shine=(v>=glint_y)&(v<glint_y+.020+.008*(c%3==0))
    sub=(v>glint_y+.032)&(v<glint_y+.044)&((c%4)!=1)
    # Lock islands use a lower separate band, across the root, with ample
    # quiet tip tonal range rather than a uniform crown stripe.
    glint2=.770+.029*np.cos(t*.8)+.016*np.sin(c*1.53)
    shine=np.where(lock,(v>=glint2)&(v<glint2+.021),shine)
    sub=np.where(lock,(v>=glint2+.049)&(v<glint2+.055),sub)
    light=np.clip(value+.35*shine.astype(float)*(f>.14)*(f<.86)+.13*sub*(f>.24)*(f<.74)
        +.12*(f>.23)*(f<.43),0.,.6)
    edge=((f<.10)*.26+(f>.88)*.20+np.clip((v-.435)*.40,0.,.15)
             + np.where(lock,np.clip((v-.89)*1.60,0.,.20),0.))
    edge+=np.clip(-value,0,.1)
    # Deliberately stepped tonal planes, no dithering on the entire atlas.
    light=np.floor(light*24.)/24.
    edge=np.floor(edge*26.)/26.
    rgb=BASE+(LIGHT-BASE)*light[...,None]-(BASE-SHADE)*edge[...,None]
    return Image.fromarray(np.clip(np.round(rgb),0,255).astype(np.uint8),'RGB')
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('assets',type=Path)
    out=a.parse_args().assets
    for i in range(1,8):
        atlas(i).save(out/f'wm_male_hair_{i:02d}.png',optimize=True)
if __name__=='__main__':main()
