"""Rebuild only the Laboratory outer coat, with a registered waist transition."""
import numpy as np
import w115_classic_lab as lab
from w115_classic_lab import base

def skirt_motion(p):
    """Sample the live leg/thigh surface per side; preserve global vertical gradients."""
    q=np.array(p,copy=True); b=base.BODY
    out=np.zeros((len(q),len(base.KEYS),3))
    for i,(x,y,z) in enumerate(q):
        # A surface projection onto the closest leg preserves its front/back response
        # and rejects the opposite leg even when the opening is near center.
        local=(np.abs(b[:,1]-y)<.15)&(b[:,0]*x>=-1.e-8)&(base.ROWS>269)&(abs(base.RAW[:,0])<61)
        ids=np.flatnonzero(local)
        d=np.linalg.norm((b[ids]-[x,y,z])*[1,2.3,1],axis=1)
        take=np.argsort(d)[:8]; ids=ids[take]; w=1/np.maximum(d[take],.018)**3; w/=w.sum()
        side=np.sign(x)
        for j,k in enumerate(base.KEYS):
            d=w@base.DELTA[k][ids]
            if k.startswith(('Height','LegRatio')):
                # Height, ratio and animation slopes cannot be supplied by the
                # shoulder/hip sample: compute those at the actual garment level.
                m=base.g.m
                d[1]=m.target_delta((0,y/m.S,z/m.S),k,False)[1]
            elif k.startswith(('Hips','Thighs','Butt')):
                if k.endswith('Plus'):
                    d[0]=side*max(0,d[0]*side)*1.18
                    d[2]*=1.15
                else:
                    d*=.89
            elif k=='IdleWide':
                # A coat is held at the waist; its lower panels follow stance
                # clearance progressively instead of dragging the bodice sideways.
                d[0]*=max(.58,base.ramp(1.10,.48,y))
            elif k.startswith(('IdleBreath','IdleArms','Bust','Chest','Waist')):
                d*=1-base.ramp(.99,.82,y)
            elif k.startswith(('Arm','UpperTorso','Shoulder','WideThickness','IdleThickness')):
                d[:]=0
            out[i,j]=d
    return out

def build_coat(mesh):
    join={}
    lab.shell(mesh,True,join)
    lab.collar(mesh,True)
    lab.surgical_patch(mesh,[(.090,1.298,.0),(.126,1.305,.012),(.129,1.242,.006),(.094,1.236,.002)],chart=6,depth=.018)
    ring=list(join.values())
    center=.02
    def angular(pd):
        p=pd[0]
        return np.arctan2(p[0],p[2]-center)%(2*np.pi)
    ring.sort(key=angular)
    a=np.array([angular(i) for i in ring])
    mids=(a[1:]+a[:-1])*.5
    # Mirror original seam vertices exactly, including each morph delta. Additional
    # stations begin at the next ring; an extra station never creates a T junction.
    n=len(a)
    lower=np.sort(np.r_[a,mids[np.diff(a)>.17]])
    levels=[(.982,.187,.166,.008,.40),(.891,.234,.197,-.002,.43),
            (.766,.246,.185,.002,.48),(.581,.240,.175,.006,.52),(.362,.246,.170,.011,.51)]
    def uv(phi,i):
        return base.panel_uv(4 if np.cos(phi)>=0 else 5,.5+np.sin(phi)*.49,i/len(levels))
    pts=[i[0] for i in ring]; ws=[uv(v,0) for v in a]; dst=[i[1] for i in ring]
    for i,(y,xr,zr,z0,front) in enumerate(levels,1):
        ratio=(lower-a[0])/(a[-1]-a[0])
        angles=front+(2*np.pi-2*front)*ratio
        row=[]
        for v in angles:
            hem=(.090 if i==len(levels) else .018 if i==len(levels)-1 else 0)*abs(np.sin(v/2))**1.7
            wr=.008*np.sin(v*8)*base.ramp(.98,.39,y)
            row.append(((xr+wr)*np.sin(v),y+hem,z0+(zr+wr)*np.cos(v)))
        pts.extend(row);ws.extend(uv(v,i) for v in angles)
        dst.extend(skirt_motion(row))
    m=len(lower); tri=[]
    for i in range(n-1):
        left=np.searchsorted(lower,a[i]);right=np.searchsorted(lower,a[i+1])
        tri.extend([(i,n+j,n+j+1) for j in range(left,right)])
        tri.append((i,n+right,i+1))
    for i in range(len(levels)-1):
        for j in range(m-1):
            k=n+i*m+j;tri.extend(((k,k+m,k+1),(k+1,k+m,k+m+1)))
    mesh.patch(pts,ws,tri,dst)
    # Turn the cut hem into a thin facing. The facing inherits the exact
    # displacement of its edge, so no duplicate lines emerge at slider endpoints.
    for chain in ([0]+[n+i*m for i in range(len(levels))],
                  [n-1]+[n+i*m+m-1 for i in range(len(levels))],
                  list(range(n+(len(levels)-1)*m,n+len(levels)*m))):
        q=[];d=[];cs=[];t=[]
        for i in chain:
            p=np.asarray(pts[i]); q.extend((p,p+[-np.sign(p[0])*.002,.003,-np.sign(p[2]-.02)*.006]))
            d.extend((dst[i],dst[i]));cs.extend((base.solid('apron'),)*2)
        for j in range(0,len(q)-2,2):t.extend(((j,j+2,j+1),(j+1,j+2,j+3)))
        mesh.patch(q,cs,t,d)

if __name__=='__main__':
    mesh=base.Garment()
    build_coat(mesh)
    mesh.emit('w115_classic_lab_coat')
