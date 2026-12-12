"""Paint the seven male styles in CharStudio's block-highlighted PSX palette.

Rebuild: python character/source/build_male_hair_paint.py character/assets

The UV2 cylinder and lower lock islands already exist on the male meshes.
These 256px atlases only supply dyeable values; the body, UVs and style IDs
are unchanged. The painted planes and broken chips follow the visual language
of female Hair 1 and Layered Shag, not a copied female texture layout.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

SIZE = 256
# Lock panels, sweep, crown highlight height, broken fringe slant, chip strength.
CUT = (
    (12, .018, .191, .040, .86),   # Tousled crop: offset little chunks
    (9, -.098, .192, .073, .95),   # Side sweep: broad diagonal front
    (8, .081, .164, .061, .91),    # Officer sweep: large clean glints
    (12, .017, .214, .037, .74),   # Field fringe: a lower matte crown
    (8, -.089, .185, .064, .96),   # Parade part: long polished bands
    (10, -.050, .187, .078, .83),  # Maroon layers: shorter linked glints
    (8, .059, .190, .083, .92),    # Long waves: deeper stepped lower layers
)
SHADOW = np.array([124, 92, 72], dtype=float)
BASE = np.array([183, 145, 104], dtype=float)
CREST = np.array([235, 204, 149], dtype=float)
CHIP = np.array([255, 239, 194], dtype=float)


def paint_zone(i, lower=False):
    count, sweep, crest, slant, gloss = CUT[i-1]
    rng = np.random.default_rng(4030 + 19*i + 73*int(lower))
    yy, xx = np.indices((SIZE, SIZE))
    u = (xx + .5) / SIZE
    # 0-.64 is the scalp chart; .65-1 is the separate lock root-to-tip chart.
    v = ((yy + .5)/SIZE - .65)/.35 if lower else (yy + .5)/(SIZE*.64)
    shift = sweep*(.35+1.85*v) if lower else sweep*np.sin((v-.19)*3.4)
    shift += (.012 if i in (1,4,6,7) else .006)*np.sin(v*(8 if lower else 6)+i)
    flow = (u + np.round(shift*SIZE)/SIZE) % 1
    widths = rng.uniform(.7,1.34,count)
    widths /= widths.sum()
    bounds = np.r_[0.,widths.cumsum()]
    lock = np.clip(np.searchsorted(bounds, flow, side="right")-1, 0,count-1)
    w = (flow-bounds[lock])/widths[lock]
    drift = rng.uniform(-.06,.06,count)[lock]
    jitter = np.round(rng.uniform(-.025,.025,count)[lock]*64)/64
    offset = slant*np.sin((lock/count-.39)*np.pi*2)
    upper = (.24 if lower else crest/.64)+offset+jitter
    shoulder = upper + rng.uniform(.09,.16,count)[lock] + (w-.5)*.035
    under = shoulder + .13+(w-.18)*.06
    root = upper - .12
    # Wide value planes interrupted by angular seams, then deliberate chips.
    level = np.select([v<root, v<upper, v<shoulder, v<under, v<under+.15],
                      [.23,.44,.64,.42,.23],default=.06)
    core = (w>.15+np.maximum(0.,v-.57)*.12)&(w<.88-np.maximum(0.,v-.65)*.15)
    dark = (w<.10) | (w>.94)
    level += drift + .07*((w>.18)&(w<.43)) - .11*dark
    edge = (w>.07)&(w<.20) & (v>root) & (v<under+.08)
    level += edge*.055
    start = upper+rng.uniform(.025,.048,count)[lock]+.035*np.abs(w-.5)
    chip_size = rng.uniform(.022,.054,count)[lock]
    tooth = (.012 if lower else .009)*(np.floor(w*7)%2)
    highlighted = (v>=start+tooth)&(v<start+tooth+chip_size)&core
    highlighted &= rng.random(count)[lock] > (.19 if i == 4 else .08)
    front = .48+.52*np.power(np.sin(np.pi*u),.7) if not lower else np.ones_like(u)
    # Tone the rear down and match exactly at U=0/1 where some meshes wrap.
    level *= .76+.24*front
    base = np.where((level<.16)[...,None], SHADOW+(BASE-SHADOW)*np.clip((level/.16+.45),0,1)[...,None],
                    BASE+(CREST-BASE)*np.clip((level-.16)/.50,0,1)[...,None])
    chip = (highlighted*gloss*front*.88)
    base = base*(1-chip[...,None])+CHIP*chip[...,None]
    return base


def atlas(i):
    scalp, locks = paint_zone(i), paint_zone(i,lower=True)
    scalp[166:] = locks[166:]
    # A duplicated border keeps the cylindrical seam continuous after nearest sampling.
    scalp[:,0] = scalp[:,-1] = np.rint((scalp[:,0]+scalp[:,-1])/2)
    return Image.fromarray(np.clip(np.rint(scalp),0,255).astype(np.uint8),"RGB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path)
    out = parser.parse_args().assets
    for i in range(1,8):
        atlas(i).save(out/f"wm_male_hair_{i:02d}.png",optimize=True)


if __name__=="__main__":
    main()
