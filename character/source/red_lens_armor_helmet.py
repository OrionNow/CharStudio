"""Red-Lens Armor's fictional costume headwear, fitted from one master."""
import json
import numpy as np
from pathlib import Path
import cloaked_operator_helmet as H
from transplant_head import emit,mesh,read

ASSETS=Path(__file__).resolve().parents[1]/'assets'
ATLAS='red_lens_armor_shared'
H.ATLAS=ATLAS
H.PALETTE={
    'shell':(54,55,63),'dark':(25,25,32),'edge':(34,33,41),'bevel':(78,77,87),
    'plate':(65,65,75),'slope':(86,84,94),'cap':(71,70,80),'steel':(109,106,116),
    'red':(131,39,54),'red_deep':(67,25,33),'red_edge':(103,50,56),'red_facet':(167,56,68),
    'mute':(75,53,59),'matte':(44,43,50)
}

def disk(m, center, u, v, out, radius, ink, steps=12, stretch=1):
    center=np.array(center)
    p=[center+radius*(np.cos(a)*np.array(u)+stretch*np.sin(a)*np.array(v))
       for a in np.arange(steps)*2*np.pi/steps]
    m.face(p,ink,out)

def lens(m,x,y,z,sg,size):
    u=np.array([1,0,-sg*.26]); v=np.array([0,1,0]); normal=np.array([sg*.26,0,1])
    center=np.array([x,y,z])
    for rad,shift,palette in [(1.36,0,'dark'),(1.21,2,'bevel'),(1.08,4,'edge'),
                               (.99,5,'red_deep'),(.88,6,'red'),(.74,7,'red_facet'),
                               (.57,8,'red'),(.42,9,'red_deep')]:
        disk(m,center+[0,0,shift],u,v,normal,size*rad,palette)
    disk(m,center+[.25*size,.34*size,10],u,v,normal,2.9,'steel',6)
    disk(m,center+[-.25*size,-.31*size,10],u,v,normal,2.9,'red_facet',6)

def outfit(m):
    H.shell(m)
    m.front_patch([(-104,46),(-77,62),(-36,68),(36,68),(77,62),(104,46),
                   (94,28),(64,35),(-64,35),(-94,28)],'bevel',13,9)
    m.front_patch([(-105,38),(-87,43),(-52,34),(52,34),(87,43),(105,38),
                   (106,-12),(82,-33),(47,-35),(30,-21),(-30,-21),(-47,-35),(-82,-33),(-106,-12)],
                   'dark',19,14)
    for x,y,z,sg,r in [(-66,4,140,-1,22),(0,9,165,0,22),(66,4,140,1,22)]:
        lens(m,x,y,z,sg,r)
    m.front_patch([(-43,-29),(-25,-20),(25,-20),(43,-29),(60,-63),(48,-99),(25,-117),
                   (-25,-117),(-48,-99),(-60,-63)],'matte',48,23)
    m.front_patch([(-33,-34),(-21,-25),(21,-25),(33,-34),(37,-82),(17,-100),
                   (-17,-100),(-37,-82)],'plate',56,8)
    m.front_patch([(-16,-43),(16,-43),(17,-74),(12,-91),(-12,-91),(-17,-74)],
                   'dark',61,3)
    for y in (-47,-56,-65,-74):
        m.front_patch([(-10,y),(10,y),(9,y-2),(-9,y-2)],'edge',62)
    for sign in (-1,1):
        # Broad retro costume discs are purely sculptural covers.
        u=[.8,0,-sign*.6]; v=[0,1,0]; normal=[sign*.6,0,.8]
        for radius,step,ink in [(35,0,'dark'),(31,4,'plate'),(27,6,'edge'),
                                (22,7,'matte'),(17,8,'plate'),(11,10,'edge')]:
            disk(m,(sign*(76+.6*step),-67,120+.8*step),u,v,normal,radius,ink)
        # Dark flattened side ear bosses and small contrasting notch.
        for radius,x,ink in [(33,100,'dark'),(28,111,'plate'),(22,116,'matte'),(17,120,'bevel'),(11,121,'edge')]:
            disk(m,(sign*x,-16,-10),(0,0,-sign),(0,1,0),(sign,0,0),radius,ink)
        m.face([(sign*117,47,-45),(sign*101,72,-68),(sign*91,43,-118),
                (sign*96,25,-114),(sign*116,30,-53)],'bevel',(sign,0,0))
    for y,w,z in [(-61,36,-124),(-38,48,-135),(-11,55,-140),(18,59,-139),(40,54,-136)]:
        m.face([(-w,y,z+4),(-w+8,y+12,z),(w-8,y+12,z),(w,y,z+4),
                (w-7,y-5,z+5),(-w+7,y-5,z+5)],'plate',(0,0,-1))
    # Asymmetric silhouette tab from the graphic reference; no links or functions.
    p=np.asarray([[-108,45,-34],[-117,114,-41],[-114,167,-48],[-110,166,-49],[-105,112,-47],[-101,45,-43]])
    m.face(p,'matte',(0,0,1));m.face(p-[0,0,4],'edge',(0,0,-1))
    for i in range(len(p)):
        j=(i+1)%len(p)
        q=np.asarray([p[i],p[j],p[j]-[0,0,4],p[i]-[0,0,4]])
        m.face(q,'edge',q.mean(axis=0)-p.mean(axis=0))

def build():
    H.atlas()
    m=H.Master();outfit(m)
    positions=np.asarray(m.p)*.001;normals=np.asarray(m.norm);uv=np.asarray(m.uv,np.float32);idx=np.asarray(m.tri)
    for sex,(scale,origin) in H.MASTER_FIT.items():
        target=ASSETS/('red_lens_armor_'+sex);target.mkdir(exist_ok=True)
        record=mesh(read(ASSETS,sex+'_body')); mask=record[1]['POSITION'][:,1]>1.516
        morph={k:{'POSITION':np.tile(np.median(record[3][k]['POSITION'][mask],axis=0),(len(positions),1))}
               for k in ('HeightPlus','HeightMinus')}
        attrs={'POSITION':positions*scale+origin,'NORMAL':H.normalized(normals/scale),'TEXCOORD_0':uv}
        emit(target,'helmet',[('RedLensArmorHelmet',attrs,idx,morph)],True)
        path=target/'helmet.gltf';obj=json.loads(path.read_text())
        obj['asset']['generator']='CharStudio Red-Lens Armor shared helmet master'
        obj['images'][0]['uri']='../red_lens_armor_shared/helmet_atlas.png'
        obj['textures'][0]['sampler']=0
        obj['samplers']=[{'magFilter':9728,'minFilter':9728,'wrapS':33071,'wrapT':33071}]
        obj['materials'][0]['name']='Red-Lens Armor: graphite and scarlet costume headwear'
        path.write_text(json.dumps(obj,separators=(',',':'))+'\n')
    print('Helmet shared:',len(positions),'verts;',len(idx),'tris')

if __name__=='__main__':build()
