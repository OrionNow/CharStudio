"""Install seven male cuts with paint coordinates without editing the body.

Usage: python merge_male_hair.py ASSETS [Hair3.gltf ... Hair7.gltf]
Supply exactly five redesigned meshes to replace the five reference cuts.
Without arguments projects the new painted UV onto existing cuts.
"""
import argparse,copy,json,zlib
from pathlib import Path
import numpy as np
import transplant_head as gl

def projected(attrs, faces, targets):
    p=attrs['POSITION']
    low,high=p[:,1].min(),p[:,1].max()
    az=np.arctan2(p[:,0],p[:,2]-.011)
    u=.5+az/(2*np.pi)
    v=.025+.598*np.clip((high-p[:,1])/max(.001,high-low),0.,1.)
    j=np.array(faces,copy=True)
    # Reuse every vertex except where crossing the rear UV seam.
    select=(np.ptp(u[j],axis=1)>.5)[:,None]&(u[j]<.5)
    if select.any():
        extras=np.unique(j[select])
        by=np.full(len(p),-1)
        by[extras]=len(p)+np.arange(len(extras))
        j[select]=by[j[select]]
        idx=np.r_[np.arange(len(p)),extras]
        attrs={k:q[idx] for k,q in attrs.items()}
        targets={k:{n:q[idx] for n,q in ts.items()} for k,ts in targets.items()}
        u=np.r_[u,u[extras]+1.]
        v=np.r_[v,v[extras]]
    attrs['TEXCOORD_1']=np.column_stack((u,v))
    return attrs,j,targets

def merge(assets, paths):
    old=gl.read(assets,'male_body')
    doc=old[0]
    material_base={k:copy.deepcopy(doc[k]) for k in ('materials','images','textures','samplers') if k in doc}
    assert len(doc['meshes'])==8
    objs=[gl.mesh(old)]
    for i in range(1,8):
        source=gl.read(paths[i-3].parent,paths[i-3].stem) if paths and i>=3 else old
        n,a,f,m=gl.mesh(source,0 if source is not old else i)
        assert {'HeightPlus','HeightMinus','CapFit','VisorFit'}<=m.keys()
        uv2=a.get('TEXCOORD_1')
        if uv2 is None or np.ptp(uv2[:,0])<.4:
            a,f,m=projected(a,f,m)
        assert np.isfinite(a['TEXCOORD_1']).all()
        objs.append(('Hair' if i==1 else 'Hair'+str(i),a,f,m))
    gl.emit(assets,'male_body',objs,atlas=True)
    j=(assets/'male_body.gltf')
    data=json.loads(j.read_text())
    data.update(material_base)
    j.write_text(json.dumps(data,separators=(',',':'))+'\n')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('assets',type=Path)
    a.add_argument('hair',type=Path,nargs='*')
    b=a.parse_args()
    assert len(b.hair) in (0,5)
    merge(b.assets,b.hair)
