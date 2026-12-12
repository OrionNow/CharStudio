"""Audit this transplant against the supplied original and approved donor assets."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import numpy as np
from transplant_head import BASE_CUT, NECK_RIGID, mesh, read
from head_registration import registered,register_mesh
from PIL import Image

cli=ArgumentParser(description=__doc__)
cli.add_argument('original',type=Path)
cli.add_argument('donor',type=Path)
cli.add_argument('--previous',type=Path,required=True,help='Prior transplant used as the size reference')
cli.add_argument('--fit',type=Path,required=True,help='Head Fit edition used as the neck and texture reference')
args=cli.parse_args()
cur=Path(__file__).resolve().parents[1]/'assets'
old_doc=read(args.original,'female_body')
donor_doc=read(args.donor,'female_body')
new_doc=read(cur,'female_body')
_,a,ta,ma=mesh(old_doc)
_,d,td,md=mesh(donor_doc)
_,b,tb,mb=mesh(new_doc)
np.testing.assert_allclose(b['POSITION'].max(axis=0)[1],a['POSITION'].max(axis=0)[1],atol=1e-7)
assert set(mb)==set(ma)
assert not any(n.startswith('BodyFullness') for n in mb)
ind=b['TEXCOORD_0'][tb,0]
assert np.all((ind.max(1)<=1)|(ind.min(1)>=2)&(ind.max(1)<=3)|(ind.min(1)>=4))
def packed(attrs,morphs,tri):
    rows=np.column_stack([attrs[k] for k in ('POSITION','NORMAL','TEXCOORD_0','TEXCOORD_1','COLOR_0')]
               +[morphs[name][k] for name in ma for k in ('POSITION','NORMAL')]).astype('<f4')
    return Counter(tuple(row.tobytes() for row in rows[f]) for f in tri)

original=ta[np.max(a['POSITION'][ta,1],axis=1)<BASE_CUT-1e-6]
unchanged=packed(b,mb,tb[np.max(b['POSITION'][tb,1],axis=1)<BASE_CUT-1e-6])
assert packed(a,ma,original)==unchanged,'An original body triangle below the neck changed'
equivalent=b['POSITION'].max(0)[1]-d['POSITION'].max(0)[1]
# On the rigid part of the head, every donor point stays where approved,
# apart from one translation to retain the original neutral stature.
donor_stable=td[np.min(d['POSITION'][td,1],axis=1)>NECK_RIGID+1e-6]
app_a=d['POSITION'][donor_stable].copy()
app_a[:,:,1]+=equivalent
boundary=registered(np.array([[0.,NECK_RIGID+equivalent+1e-6,0.]]))[0,1]
app_a=registered(app_a.reshape(-1,3)).reshape(-1,3,3)
app_b=b['POSITION'][tb[(ind.min(1)>=2)&(ind.max(1)<=3)&(b['POSITION'][tb,1].min(1)>boundary)]]
np.testing.assert_allclose(app_a,app_b,atol=2e-7)
for i in range(1,5):
    _,a1,ai,am=mesh(donor_doc,i)
    _,b1,bi,bm=mesh(new_doc,i)
    np.testing.assert_array_equal(ai,bi)
    a1['POSITION'][:,1]+=equivalent
    register_mesh(a1,am,accessory=True)
    np.testing.assert_allclose(a1['POSITION'],b1['POSITION'],atol=2e-7)
    np.testing.assert_allclose(a1['TEXCOORD_0']+[2,0],b1['TEXCOORD_0'],atol=2e-7)
    for name in am:
        np.testing.assert_allclose(am[name]['POSITION'],bm[name]['POSITION'],atol=2e-7)
for path in args.original.iterdir():
    if path.suffix not in ('.gltf','.bin','.png'):continue
    if path.name in ('female_body.gltf','female_body.bin'):continue
    assert path.read_bytes()==(cur/path.name).read_bytes(), path.name
for target,src in [('head_atlas','female_512'),('head_skin','female_skin_base'),('head_regions','female_regions'),
                   ('brow_styles','female_brow_styles'),('face_clean','female_face_clean'),('face_pigments','female_face_pigments')]:
    legacy=cur/('transplant_'+target+'.png')
    atlas=legacy if legacy.exists() else cur/'retro_face_256.png'
    with Image.open(atlas) as img:
        assert img.size==((512,512) if legacy.exists() else (256,256))
    if target in ('head_skin','head_regions','brow_styles','face_pigments'):
        # All operational masks keep the same coordinate grid.
        with Image.open(args.donor/(src+'.png')) as previous:
            assert previous.size==(512,512)
base=a['POSITION']
refit=b['POSITION']
_,old,ot,_=mesh(read(args.previous,'female_body'))
_,fit,ft,_=mesh(read(args.fit,'female_body'))
above=1.480
p=old['POSITION']
previous_size=np.ptp(p[p[:,1]>above],axis=0)
new_size=np.ptp(refit[refit[:,1]>above],axis=0)
np.testing.assert_allclose(previous_size,new_size,atol=.0001)
assert abs((refit[refit[:,1]>above,2].max()+refit[refit[:,1]>above,2].min())*.5
           -(fit['POSITION'][fit['POSITION'][:,1]>above,2].max()+fit['POSITION'][fit['POSITION'][:,1]>above,2].min())*.5)<.0001
def cut(points,tri,level,axis):
    a=points[tri].reshape(-1,3).astype(float)
    b=points[np.roll(tri,-1,axis=1)].reshape(-1,3).astype(float)
    mask=(a[:,axis]-level)*(b[:,axis]-level)<0
    a=a[mask];b=b[mask]
    return a + (b-a)*((level-a[:,axis])/(b[:,axis]-a[:,axis]))[:,None]
for y in (1.418,1.422,1.427):
    prior=np.ptp(cut(p,ot,y,1)[:,0])
    kept=np.ptp(cut(fit['POSITION'],ft,y,1)[:,0])
    current=np.ptp(cut(refit,tb,y,1)[:,0])
    assert current>prior+.013 and abs(current-kept)<.004
for asset in args.fit.glob('*.png'):
    assert asset.read_bytes()==(cur/asset.name).read_bytes(),asset.name
print(f'{len(original)} original body triangles and all their morph data are byte-identical. Original clothing and images unchanged.')
print('Prior head dimensions, wider neck, Head Fit textures, and 168 cm crown verified.')
