"""Tuck the lower side-chin corner to match the approved three-quarter view.

Run: python fair_male_three_quarter_chin.py CURRENT_ASSETS OUTPUT_ASSETS
The eye region, cheeks and actual collar seam deliberately stay fixed.
"""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
import refine_male_head_concept as mesh

def sculpt(points):
    x,y,z=points.T
    a=abs(x)
    sm=mesh.smooth
    # This narrow side-chin patch supplies the front-facing outline
    # in the 42-degree view. It does not supply the true side contour:
    # the still-forward midline chin supplies that.
    weight=(sm(.039,.060,a)*(1.-sm(.068,.088,a))*
            sm(1.400,1.418,y)*(1.-sm(1.423,1.449,y))*
            sm(.049,.075,z)*(1.-sm(.086,.110,z)))
    d=np.zeros_like(points)
    d[:,0]=-.0026*np.sign(x)*weight
    d[:,1]=.0008*weight
    d[:,2]=-.0068*weight
    # Fill the anterior underside, where the original tip fell back in
    # a single diagonal facet. This small field includes the face's
    # low under-chin node, not the lower neck weld.
    base=(1.-sm(.012,.036,a))*sm(.073,.093,z)*(1.-sm(.122,.136,z))*sm(1.388,1.395,y)*(1.-sm(1.398,1.422,y))
    d[:,2]+=.0083*base
    d[:,1]+=.00115*base
    # The adjacent pair forms a small plane instead of a pencil point.
    pair=sm(.002,.012,a)*(1.-sm(.014,.033,a))*sm(.070,.098,z)*sm(1.401,1.408,y)*(1.-sm(1.410,1.426,y))
    d[:,0]+=.0031*np.sign(x)*pair
    d[:,2]+=.0033*pair
    # Reposition an existing underside corner to cut the long unbroken
    # diagonal into two faces. No added vertices or topology.
    shelf=np.exp(-((a-.0547)/.014)**2-((y-1.41257)/.010)**2-((z-.05512)/.014)**2)
    d[:,0]-=.0107*np.sign(x)*shelf
    d[:,1]-=.0090*shelf
    d[:,2]+=.0285*shelf
    return d

def support(points):
    x,y,z=points.T
    sm=mesh.smooth
    face_tip=sm(.075,.089,z)*(1.-sm(.043,.061,abs(x)))*sm(1.389,1.3945,y)
    return np.maximum(sm(1.395,1.408,y),face_tip)

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    assert a.source.resolve()!=a.output.resolve()
    mesh.sculpt=sculpt
    mesh.build(a.source,a.output,support=support)
