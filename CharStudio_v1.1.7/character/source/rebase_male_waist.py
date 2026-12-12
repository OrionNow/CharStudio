"""Apply the male-only cheek and neutral depth revisions to one project.

CLI uses separate assets folders, so the fitter can run on a dry-run/staged
copy. Repeat --stem for optional new male shells, or to regenerate just a
single garment without touching the rest of the inventory.
"""
from argparse import ArgumentParser
from pathlib import Path
import json
import zlib

import numpy as np
from scipy.interpolate import PchipInterpolator

STEMS=('male_body','wm_service_tunic','wm_field_top','wm_parade_tunic','wm_red_tunic',
       'wm_blue_coat','wm_service_trousers','wm_field_pants','wm_parade_trousers',
       'wm_red_trousers','wm_blue_pants')
WAIST_FRACTION=.70
DT={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}
SIZE={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
BELLY=PchipInterpolator([.843,.875,.895,.921,.953,.978,1.009,1.032],
                       [0.,.005,.014,.0188,.018,.0147,.0067,0.],extrapolate=False)


def smooth(lo,hi,v):
    a=np.clip((v-lo)/(hi-lo),0.,1.)
    return a*a*(3.-2.*a)


def view(doc,buf,k):
    a=doc['accessors'][k]
    assert not a.get('sparse') and not a.get('normalized')
    v=doc['bufferViews'][a['bufferView']]
    n=SIZE[a['type']]; d=np.dtype(DT[a['componentType']])
    return np.ndarray((a['count'],n),d,buffer=buf,
                      offset=v.get('byteOffset',0)+a.get('byteOffset',0),
                      strides=(v.get('byteStride',d.itemsize*n),d.itemsize))


def displacement(points,rest_y,cheek):
    x,_,z=points.T
    ax=abs(x)
    out=np.zeros_like(points)
    # Local to the central front below the waist, not the seat, hips, arms,
    # belt seam and upper ribs. Absolute y is the anatomical rest coordinate
    # only: Height and Leg Ratio carry the new abdomen along with their targets.
    in_band=(rest_y>.843)&(rest_y<1.032)
    lateral=(1-smooth(.045,.151,ax[in_band]))
    anterior=smooth(.034,.074,z[in_band])
    out[in_band,2]=-BELLY(rest_y[in_band])*lateral*anterior
    if cheek:
        band=smooth(1.469,1.491,rest_y)*(1-smooth(1.504,1.523,rest_y))
        across=smooth(.036,.050,ax)*(1-smooth(.081,.094,ax))
        face=smooth(.046,.068,z)*(1-smooth(.112,.126,z))
        out[:,0]+=-np.sign(x)*.0033*band*across*face
    return out


def geo_normals(points,t,copies):
    triangles=points[t]
    n=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    a=np.zeros((copies.max()+1,3),dtype=float)
    for corners in copies[t].T:
        np.add.at(a,corners,n)
    return (a/np.maximum(1e-10,np.linalg.norm(a,axis=1,keepdims=True)))[copies]


def rebase_primitive(doc,buf,prim,names,cheek,pending):
    assert 'WaistPlus' in names and 'WaistMinus' in names, names
    assert prim.get('mode',4)==4
    pa=prim['attributes']['POSITION'];na=prim['attributes']['NORMAL']
    p=view(doc,buf,pa); n=view(doc,buf,na)
    t=view(doc,buf,prim['indices']).reshape(-1,3)
    prev=p.astype(float); prev_n=n.astype(float)
    reference_y=prev[:,1]
    plus=view(doc,buf,prim['targets'][names.index('WaistPlus')]['POSITION']).astype(float)
    shift=np.zeros_like(prev)
    shift[:,2]=plus[:,2]*WAIST_FRACTION
    adjusted=prev+shift
    rest_edit=displacement(adjusted,reference_y,cheek)
    p[:]=adjusted+rest_edit
    new=p.astype(float)
    _,copies=np.unique(prev.round(6),axis=0,return_inverse=True)
    old_geo=geo_normals(prev,t,copies)
    new_geo=geo_normals(new,t,copies)
    sign=1. if np.sum(old_geo*prev_n)>=0 else -1.
    norm_adjust=(new_geo-old_geo)*sign
    corrected=np.any(norm_adjust!=0,axis=1)
    n[corrected]=prev_n[corrected]+norm_adjust[corrected]
    n[corrected]/=np.maximum(1e-10,np.linalg.norm(n[corrected],axis=1,keepdims=True))
    # Keep every other target in its relative position in the new rest form,
    # but carry the local cheek/abdomen deformation through the target's
    # own physical positions. Waist +/- uses its two old absolute endpoints.
    for name,spec in zip(names,prim['targets']):
        d=view(doc,buf,spec['POSITION'])
        dn=view(doc,buf,spec['NORMAL']) if 'NORMAL' in spec else None
        old_d=d.astype(float)
        was=prev+old_d
        posed=was.copy()
        if name not in ('WaistPlus','WaistMinus'):
            posed+=shift
        d[:]=old_d+displacement(posed,reference_y,cheek)-rest_edit
        if name in ('WaistPlus','WaistMinus'):d[:]=d-shift
        after=new+d.astype(float)
        # Triangle-angle differentials alter shading only near geometry which
        # actually changed; intentional low-poly normal seams are retained.
        g=(geo_normals(after,t,copies)-geo_normals(was,t,copies))*sign
        delta=g-(n-prev_n)
        active=np.any(abs(delta)>1e-7,axis=1)
        if dn is not None:
            dn[active]=(dn[active]+delta[active]).astype(dn.dtype)
        elif np.any(active):
            # Extend the GLTF once the existing mutable views are released.
            pending.append((spec, np.where(active[:,None],delta,0.)))
        accessor_bounds(doc,spec['POSITION'],d)
    accessor_bounds(doc,pa,p)
    return int(np.any(p!=prev,axis=1).sum())


def accessor_bounds(doc,k,data):
    a=doc['accessors'][k]
    if 'min' in a:a['min']=data.min(axis=0).tolist()
    if 'max' in a:a['max']=data.max(axis=0).tolist()


def build(src,out,stems=STEMS):
    src=Path(src);out=Path(out)
    assert src.resolve()!=out.resolve()
    built=[]
    for stem in stems:
        assert stem=='male_body' or stem.startswith(('wm_','male_')), stem
        assert all(x not in stem.lower() for x in ('visor','helmet','hair','cap','boot')), stem
        source=src/(stem+'.gltf')
        doc=json.loads(source.read_text())
        path=src/doc['buffers'][0]['uri']
        blob=bytearray(path.read_bytes())
        changed=0; processed=0; pending=[]
        for mesh in doc['meshes']:
            if stem=='male_body' and mesh['name']!='MaleBody':continue
            names=mesh.get('extras',{}).get('targetNames',[])
            if not all(k in names for k in ('WaistPlus','WaistMinus')):continue
            for prim in mesh['primitives']:
                changed+=rebase_primitive(doc,blob,prim,names,stem=='male_body',pending)
                processed+=1
        if not processed:raise ValueError(f'{stem} must expose WaistPlus and WaistMinus')
        for spec,values in pending:
            blob.extend(bytes(-len(blob)%4))
            coords=np.asarray(values,dtype='<f4').tobytes()
            v=len(doc['bufferViews'])
            doc['bufferViews'].append(dict(buffer=0,byteOffset=len(blob),byteLength=len(coords),target=34962))
            blob.extend(coords)
            spec['NORMAL']=len(doc['accessors'])
            doc['accessors'].append(dict(bufferView=v,componentType=5126,type='VEC3',count=len(values)))
        doc['buffers'][0]['byteLength']=len(blob)
        doc['asset'].setdefault('extras',{})['buffer_crc']=hex(zlib.crc32(blob))
        built.append((doc,blob,path.name,source.name,changed))
    out.mkdir(parents=True,exist_ok=True)
    for doc,blob,binary,descriptor,n in built:
        (out/binary).write_bytes(blob)
        (out/descriptor).write_text(json.dumps(doc,separators=(',',':'))+'\n')
        print(f'{descriptor}: moved {n} render vertices')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('source_assets',type=Path);p.add_argument('output_assets',type=Path)
    p.add_argument('--stem',action='append')
    a=p.parse_args();build(a.source_assets,a.output_assets,a.stem or STEMS)
