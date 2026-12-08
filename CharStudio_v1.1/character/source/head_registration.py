"""Register the approved face to the original 168 cm rig's head landmarks."""
import numpy as np

HEAD_Z_OFFSET=.00534  # Keep the refit's fore-aft skull center, not its depth scale.
NECK_X=1.267          # Keep the confirmed wider neck.
COLLAR_LIFT=.010

def smooth(t,lo,hi):
    u=np.clip((t-lo)/(hi-lo),0.,1.)
    return u*u*(3.-2.*u)

def registered(points, accessory=False):
    p=np.asarray(points,dtype=float)
    x,y,z=p.T
    neck_part=(1-smooth(y,1.426,1.466))*(1-smooth(z,.042,.076))
    if accessory:
        # Keep the fitted hair/gear at the same neutral skull size and height.
        output_x=x
        output_y=y
    else:
        # Keep the wider collar and its established shoulder junction.
        # Fade the small collar lift before the face, preserving head size.
        output_x=x*(1+(NECK_X-1)*neck_part)
        output_y=y+COLLAR_LIFT*(1-smooth(y,1.409,1.455))
    output_z=z+HEAD_Z_OFFSET*smooth(y,1.421,1.473)
    return np.column_stack((output_x,output_y,output_z))


def register_mesh(attrs,targets,accessory=False):
    p=attrs['POSITION'].astype(float)
    q=registered(p,accessory)
    eps=1.e-5
    J=np.stack([(registered(p+axis,accessory)-registered(p-axis,accessory))/(2*eps)
                 for axis in np.eye(3)*eps],axis=2)
    inv=np.linalg.inv(J)
    def updated(n):
        vec=np.einsum('nji,nj->ni',inv,n)
        return vec*(np.linalg.norm(n,axis=1)/np.maximum(np.linalg.norm(vec,axis=1),1.e-12))[:,None]
    old_n=attrs['NORMAL'].astype(float)
    new_n=updated(old_n)
    attrs['POSITION'][:]=q
    attrs['NORMAL'][:]=new_n
    for name,d in targets.items():
        # Retain the original profile's height and leg-ratio displacements.
        # In particular every full-grown crown still rises by the declared cm.
        if not name.startswith(('Height','LegRatio')):
            d['POSITION'][:]=registered(p+d['POSITION'],accessory)-q
        if "NORMAL" not in d:
            continue
        d['NORMAL'][:]=updated(old_n+d['NORMAL'])-new_n
