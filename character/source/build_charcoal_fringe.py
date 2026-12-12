"""Append the single-shell Charcoal Fringe to a CharStudio 1.1.5 female model."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
import numpy as np
from PIL import Image
from build_wardrobe_hair import emit_style
from build_layered_shag import Tresses, smoothed
from fit_wip_headgear import fade
from transplant_head import read,mesh,emit

# Samples use angle from straight ahead. Tighter groups around the
# forehead give the blunt hem and the cheek opening independent edges.
ANGLES=(0,9,17,25,33,40,48,56,67,79,88,102,112,124,142,160,180)
LIP_Y=np.array([1.554,1.553,1.554,1.551,1.555,1.537,1.454,1.391,
                1.373,1.484,1.521,1.437,1.341,1.282,1.236,1.217,1.209])
LIP_X=np.array([0,.021,.040,.055,.071,.086,.091,.099,
                .108,.112,.108,.108,.108,.100,.078,.049,0])
LIP_Z=np.array([.138,.137,.135,.131,.120,.108,.097,.077,
                .058,.035,.010,-.017,-.054,-.088,-.130,-.149,-.157])

def shell():
    ob=Tresses()
    # UV origin is at the nape; the full front spans the middle half
    # of the atlas. Branches connect as a single surface.
    sector=sorted(set(ANGLES+(12,14,16,27,30,32,73,84,154,172)))
    degrees=np.array([-v for v in sector[:0:-1]]+sector)
    t=np.deg2rad(degrees); sin=np.sin(t); cos=np.cos(t)
    v=abs(degrees)
    lip_y=np.interp(v,ANGLES,LIP_Y)+np.where(degrees<0,.002*np.sin(v/12),0)
    # Two small shaped breaks per side, just enough for the eye to
    # separate broad locks rather than reading a curtain ruler.
    lip_y+=.0083*np.exp(-((v-14)/1.35)**2)+.0079*np.exp(-((v-30)/1.25)**2)
    lip_x=np.sign(degrees)*np.interp(v,ANGLES,LIP_X)
    lip_z=np.interp(v,ANGLES,LIP_Z)
    rear=fade(v,110,142)
    lip_y+=.005*rear*np.cos(np.deg2rad(22*degrees))
    lip_z-=.003*rear*np.cos(np.deg2rad(20*degrees))
    rings=[]
    def push(x,y,z,texv):
        rings.append([ob.point((xx,yy,zz),(2.5+float(degrees[i])/390,float(tv)))
            for i,(xx,yy,zz,tv) in enumerate(zip(x,y,z,np.broadcast_to(texv,x.shape)))])
    for y,rx,f,b,z0,vv in [
            (1.690,.043,.064,.052,.005,.047),
            (1.676,.059,.097,.073,.007,.102),
            (1.644,.089,.129,.100,.009,.183),
            (1.604,.107,.140,.116,.010,.291),
            (1.566,.115,.141,.121,.010,.396)]:
        # Short row lifts on frontal sector give straighter fringe
        # triangles and preserve easy room for character brows.
        z=z0+np.where(cos>=0,f,b)*cos
        xx=rx*sin
        bend=.002*np.sin(7*t)
        h=y+.012*max(0,(1.626-y)/.060)*np.maximum(cos,0)**3
        push(xx*(1+.013*np.cos(11*t)),h+bend,z+.0015*np.cos(10*t),vv)
    # Mix into shaped lower locks. Feather only the front corners; the
    # larger side curtain is nearly straight instead of feathered/shaggy.
    for i,k in enumerate((.39,.71,1.)):
        x0=.115*sin*(1+.013*np.cos(11*t)); y0=1.566+.012*np.maximum(cos,0)**3+.002*np.sin(7*t)
        z0=.010+np.where(cos>=0,.141,.121)*cos+.0015*np.cos(10*t)
        xx=(1-k)*x0+k*lip_x
        yy=(1-k)*y0+k*lip_y
        zz=(1-k)*z0+k*lip_z
        # Slight straight side taper; no outward flicks or ahoge.
        zz+=.003*np.sin(k*np.pi)*np.cos(6*t)*(1-.7*np.maximum(cos,0))
        zz-=.008*np.sin(k*np.pi)*rear
        zz+=.0024*np.cos(20*t)*(1-.3*k)*rear
        texv=.396+(1.566-yy)*1.52+.019*k
        push(xx,yy,zz,np.maximum(texv,.40+.025*i))
    # Thin fold: z ordering at the last ring remains plausible up close.
    lip_r=np.stack((lip_x,lip_y,lip_z),axis=1)
    xx=lip_r[:,0]*.943; zz=.015+(lip_r[:,2]-.015)*.946
    push(xx,lip_r[:,1]+.003,zz,np.maximum(.46,.419+(1.566-lip_r[:,1])*1.52))
    top=ob.point((-.006,1.695,.010),(2.49,.021))
    for a,b in zip(rings[0],rings[0][1:]):ob.f.append((top,a,b))
    for a,b in zip(rings,rings[1:]):ob.stripe(a,b)
    return ob

def paint(path):
    # Intentional uneven ribbons with a subdued narrow shine, not
    # high-frequency gloss. RGB remains on standard blond tint basis
    # so the Auto charcoal swatch and other dyes keep their hue.
    y,x=np.indices((256,256))
    ch=np.uint32(x//2*2654435761) ^ np.uint32((x//7+3)*2246822519)
    noise=(((ch>>np.uint32(13))&np.uint32(31)).astype(float)-15)/512.
    center=65+6*np.sin((x-56)/27)+3*np.cos(x/16)
    sheen=np.exp(-((y-center)/14)**2)
    complex_curve=x+2*np.sin(y/58)*(1+np.cos(x/24))
    strand=(.045*np.sin(complex_curve*.39)+.036*np.sin(complex_curve*.8)+.021*np.sin(complex_curve*1.3)+noise)
    shade=.86+strand+.21*sheen-.12*(y/255)-.075*np.exp(-((y-170)/25)**2)
    shade+=.016*np.sin(np.floor(y/4)*.9)*np.sin(x*.26)
    shade=np.round(shade*31)/31
    base=np.array([189,173,140],float)
    data=np.full((256,256,4),255,np.uint8)
    data[:,:,:3]=np.clip(shade[...,None]*base,0,255).astype(np.uint8)
    Image.fromarray(data).save(path,optimize=True)

def main(assets):
    source=read(assets,'female_body')
    parts=[mesh(source,i) for i in range(len(source[0]['meshes']))]
    parts=[p for p in parts if p[0]!='Hair10']
    assert len(parts)==10,"Expected FemaleBody plus Hair 1–9"
    new=emit_style('Hair10',shell(),parts[1],assets)
    _,attr,t,m=new
    p,n=attr['POSITION'],attr['NORMAL']
    x,y,z=p.T
    # This asymmetric visor has a deeper nose shield; keep the center
    # fringe's clearance from the forehead while sides tuck behind it.
    v=m['VisorFit']['POSITION']
    v*=((.28+.72*fade(abs(x),.030,.067))*fade(z,.045,.080)+(1-fade(z,.045,.080)))[:,None]
    m['VisorFit']['NORMAL']=smoothed(p+v,t)-n

    with TemporaryDirectory(dir=assets) as tmp:
        stage=Path(tmp)
        emit(stage,'female_body',parts+[new],atlas=True)
        f=stage/'female_body.gltf'
        info=json.loads(f.read_text())
        for k in ('images','materials','samplers','textures'):
            if k in source[0]:info[k]=source[0][k]
        f.write_text(json.dumps(info,separators=(',',':'))+'\n')
        for name in ('female_body.gltf','female_body.bin'):(stage/name).replace(assets/name)
    paint(assets/'retro_hair_10.png')
    print(new[0],len(new[1]['POSITION']),len(new[2]),list(new[3]))

if __name__=='__main__':main(Path(sys.argv[1]))
