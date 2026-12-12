"""Make the transplanted head rigid in the two stature morphs.

The registration's collar slope was applied at the low front chin corner
even though that corner is part of the head, not the deformable collar.
Keep the approved face, LowerChin option, and all neck/torso targets intact.
"""
from argparse import ArgumentParser
from pathlib import Path
import json,zlib
import numpy as np
from transplant_head import read,mesh


def fix(assets):
    src=read(assets,'female_body')
    doc,blob=src
    _,attrs,_,morphs=mesh(src)
    p,uv=attrs['POSITION'],attrs['TEXCOORD_0']
    donor=(uv[:,0]>1.5)&(uv[:,0]<3.5)
    rigid=donor&((p[:,1]>=1.450)|((p[:,1]>=1.414)&(p[:,2]>=.059)))
    assert np.count_nonzero(rigid)>600
    vertex=p[(p[:,1]>1.414)&(p[:,1]<1.421)&(p[:,2]>.080)]
    assert len(vertex)>1 and np.all(vertex==vertex[0])
    # The part of the front jaw that lies at collar height is rigid, too.
    assert np.all(rigid[(p[:,1]>1.414)&(p[:,1]<1.421)&(p[:,2]>.080)])
    names=doc['meshes'][0]['extras']['targetNames']
    prim=doc['meshes'][0]['primitives'][0]
    data=bytearray(blob)
    for tag,offset in [('HeightPlus',.22),('HeightMinus',-.18)]:
        for attr,translation in [('POSITION',(0,offset,0)),('NORMAL',(0,0,0))]:
            key=prim['targets'][names.index(tag)][attr]
            accessor=doc['accessors'][key]
            view=doc['bufferViews'][accessor['bufferView']]
            assert accessor['componentType']==5126 and view.get('byteStride',12)==12
            a=np.ndarray((accessor['count'],3),'<f4',buffer=data,
                offset=view.get('byteOffset',0)+accessor.get('byteOffset',0))
            a[rigid]=translation
            if 'min' in accessor:accessor['min']=a.min(0).tolist()
            if 'max' in accessor:accessor['max']=a.max(0).tolist()
    doc['asset'].setdefault('extras',{})['buffer_crc']=hex(zlib.crc32(data))
    (assets/doc['buffers'][0]['uri']).write_bytes(data)
    (assets/'female_body.gltf').write_text(json.dumps(doc,separators=(',',':'))+'\n')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    fix(cli.parse_args().assets)
