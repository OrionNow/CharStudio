"""Prove only the face-option removal changed the attached WIP project."""
from pathlib import Path
from sys import argv
import numpy as np
from transplant_head import read,mesh
before=Path(argv[1])
after=Path(__file__).resolve().parents[2]
edited={
    'character/README.md','character/assets/female_body.bin','character/assets/female_body.gltf',
    'character/female_body.gd','character/studio/creator.gd','character/studio/shape_files.gd',
    'character/source/transplant_head.py','character/source/check_head_transplant.py',
    'character/source/higher_chin.py','character/tests/chin_options_smoke.gd',
}
for x in before.rglob('*'):
    if x.is_file():
        rel=x.relative_to(before)
        if any(i in ('.godot','__pycache__') for i in rel.parts):continue
        if str(rel) not in edited:
            assert x.read_bytes()==(after/rel).read_bytes(),str(rel)
orig=read(before/'character/assets','female_body')
out=read(after/'character/assets','female_body')
assert len(orig[0]['meshes'])==len(out[0]['meshes'])
for i in range(len(out[0]['meshes'])):
    n,a,t,m=mesh(orig,i)
    n1,b,u,m1=mesh(out,i)
    assert n==n1
    np.testing.assert_array_equal(t,u)
    assert a.keys()==b.keys()
    for k in a:np.testing.assert_array_equal(a[k],b[k])
    assert list(m1)==[k for k in m if k!='HigherChin']
    for k in m1:
        for axis in m1[k]:np.testing.assert_array_equal(m[k][axis],m1[k][axis])
assert not (after/'character/source/higher_chin.py').exists()
print('Original mesh, surviving morphs, textures, clothing, and all unrelated project files match the attachment.')
