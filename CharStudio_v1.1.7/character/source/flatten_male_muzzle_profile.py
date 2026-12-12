"""Straighten the male subnasale–chin plane using the approved profile.

Usage: python flatten_male_muzzle_profile.py CURRENT_ASSETS OUTPUT_ASSETS
Only Z varies on the face beneath the nose; existing UVs and topology stay.
"""
from argparse import ArgumentParser
from pathlib import Path
import numpy as np
import refine_male_head_concept as mesh

def sculpt(p):
    x,y,z=p.T
    a=abs(x)
    s=mesh.smooth
    # One straight, slightly reclined plane passing through the concept's
    # chin and philtrum, with a shallow lateral roll into the cheek.
    center=.10275+.396*(y-1.398)
    roll=.00175*np.square(np.minimum(a/.022,1.6))
    desired=center-roll
    # Keep the actual nose tip, lips' UVs, jaw hinge and neck weld;
    # support spreads just enough to avoid a ridge at the mouth corners.
    blend=(1.-s(.020,.043,a))*s(.081,.104,z)*s(1.391,1.397,y)*(1.-s(1.439,1.448,y))
    d=np.zeros_like(p)
    d[:,2]=blend*np.clip(desired-z,-.007,.007)
    return d

def support(p):
    _,y,z=p.T
    s=mesh.smooth
    return np.maximum(s(1.395,1.408,y),s(.091,.101,z)*s(1.393,1.3965,y))

if __name__=='__main__':
    a=ArgumentParser(description=__doc__)
    a.add_argument('source',type=Path)
    a.add_argument('output',type=Path)
    args=a.parse_args()
    assert args.source.resolve()!=args.output.resolve()
    mesh.sculpt=sculpt
    mesh.build(args.source,args.output,support=support)
