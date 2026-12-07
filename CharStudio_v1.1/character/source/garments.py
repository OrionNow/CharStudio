"""Build fitted shells. Clipped corners interpolate the same body morphs as the skin."""
import json
import struct
from functools import lru_cache
import make_body as m

keys=m.NAMES+m.MOTION+m.IDLE+list(m.thickness)+['UpperTorsoPlus','UpperTorsoMinus','ShoulderWidthPlus','ShoulderWidthMinus','CalvesPlus','CalvesMinus']
body=m.body
neutral=[m.base_pos(p,False) for p in body.vertices]
triangles=[tri for face in body.faces for tri in body.tris(face)]

def clip(poly,dist):
    result=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        da,db=dist(a),dist(b)
        if da>=0:result.append(a)
        if (da>0 and db<0) or (da<0 and db>0):
            t=da/(da-db)
            result.append(tuple(x+(y-x)*t for x,y in zip(a,b)))
    return result

def mix(points,weights):
    return tuple(sum(p[j]*w for p,w in zip(points,weights)) for j in range(3))

def garment_cut(asset):
    return {"cadet_fatigues":"field","cadet_fatigues_pants":"cargo",
            "cadet_parade_pants":"cargo"}.get(asset,asset.removeprefix("cadet_"))

SKIRT_KEYS=('Thighs','Hips','Butt')
def skirt_delta(p,key,delta):
    """The lab coat and dress hang from the hip seam, but the legs they cover sit lower.
    Below the seam, take the widest outward morph of the hip, upper-thigh and mid-thigh
    rows so the skirt follows hip, butt and thigh edits instead of letting the legs through."""
    d=delta(p,key,False)
    s=m.ramp(648-p[1],312,332)
    if s==0 or not key.startswith(SKIRT_KEYS):return d
    x,h,z=p;sx=1 if x>=0 else -1;sz=1 if z>8 else -1
    rows=[d]+[delta((x,648-r,z),key,False) for r in (355,392)]
    dx=max(c[0]*sx for c in rows)
    dz=max(c[2]*sz for c in rows)
    dx,dz=[v*(1.2 if v>0 else 1.0) for v in (dx,dz)]
    dx*=sx;dz*=sz
    return (d[0]*(1-s)+dx*s,d[1],d[2]*(1-s)+dz*s)

@lru_cache(None)
def shell_positions(key,item):
    asset=item
    cadet=item.startswith('cadet_')
    if cadet:
        import male_model
        points=male_model.neutral_body
        delta=male_model.displacement
        item=garment_cut(asset)
    else:
        points=neutral
        delta=m.target_delta
    if item in ('lab','dress'):
        pts=[tuple(x+d for x,d in zip(base,skirt_delta(p,key,delta))) if key else base for base,p in zip(points,body.vertices)]
    else:
        pts=[tuple(x+d for x,d in zip(base,delta(p,key,False))) if key else base for base,p in zip(points,body.vertices)]
    normals=[[0,0,0] for p in pts]
    for tri in triangles:
        a,b,c=[pts[i] for i in tri]
        n=m.unit(m.cross(m.sub(b,a),m.sub(c,a)))
        for i in tri:
            for j in range(3):normals[i][j]+=n[j]
    out=[]
    for i,(x,h,z) in enumerate(pts):
        n=m.unit(normals[i]);px,ph,pz=body.vertices[i];row=648-ph
        if item=='jacket':
            pad=.014+.012*m.ramp(row,231,270)
        elif item=='suit':
            # Tailor the trouser shell independently of the cuffs and jacket.
            pad=m.curve(row,[(305,.018),(345,.024),(392,.026),(459,.019),
                             (507,.029),(550,.025),(579,.021),(603,.024)])
        elif item in ('coat','field','officer'):
            chest=m.ramp(row,176,204)*(1-m.ramp(row,247,275))
            front=m.ramp(pz,-3,16)*(1-m.ramp(abs(px),44,59))
            pad=.019-.0135*chest*front+.021*m.ramp(row,290,350)
        else:pad=.009+.005*m.ramp(row,618,642)
        if item=='field':
            pad=.005+.003*m.ramp(row,265,307)+.002*m.ramp(abs(px),55,110)
        if item=='cargo':
            pad=m.curve(row,[(293,.006),(365,.009),(469,.007),(523,.011),(578,.013),(605,.020)])
        if item=='officer':
            # Extend the tunic from the hips to keep a continuous skirt hem.
            extension=m.ramp(row,288,337)
            h-=(.042 if cadet else .117)*extension
            pad+=(.008 if cadet else .023)*extension
        if asset in ('field','cadet_fatigues'):
            pad+=.011*m.ramp(row,280,312)
        if asset in ('cargo','cadet_fatigues_pants','cadet_parade_pants'):
            pad=.003+.002*m.ramp(row,465,553)
        if item=='combat':
            pad=.012+.007*m.ramp(row,604,632)+.005*(1-m.ramp(row,544,553))
        if item in ('lab','dress'):
            coat=item=='lab'
            pad=(.018 if coat else .006)+(.008 if coat else .004)*m.ramp(row,280,332)
            skirt=m.ramp(row,323,346)
            h-=(.43 if coat else .33)*skirt
            x*=1+(.16 if coat else .04)*skirt
            z+=n[2]*(.033 if coat else .024)*skirt
        drape=0.
        if item=='jacket':
            drape=.025*m.ramp(row,233,268)*m.ramp(pz,7,23)
        out.append((x+n[0]*pad,h+n[1]*pad,z+n[2]*pad+drape))
    return out

def build(asset):
    item=garment_cut(asset)
    vertices=[];uv=[];indices=[];corners=[]
    for tri in triangles:
        raw=[body.vertices[i] for i in tri]
        if item=='jacket' and min(648-p[1] for p in raw)>280:continue
        if item=='boots' and max(648-p[1] for p in raw)<574:continue
        # Front opening runs continuously down each panel. Interpolate the
        # signed cuts per triangle so neighbouring panels meet at the same point.
        def limits(p):
            x,h,z=p;y=648-h
            if item=='suit':
                shoulder=m.curve(x,[(-112,156),(-23,156),(0,177),(36,210),(55,207),(77,190),(92,157)])
                opening=abs(x-3)-max(0,24-(y-183)*.35) if z>12 and y<260 else 8
                return [y-shoulder,607-y,110-abs(x),opening]
            if asset in ('field','cadet_fatigues'):
                opening=abs(x)-max(0,(177-y)*.45) if z>5 else 10
                return [y-150,322-y,195-abs(x),opening]
            if item=='pumps':return [y-625+min(7,max(0,-z*.3))]
            if item=='combat': return [y-544]
            if item=='dress': return [y-151,346-y,56-abs(x)]
            if item=='lab':
                opening=abs(x)-m.curve(y,[(151,12),(194,18),(236,22),(274,15),(304,21),(335,32)]) if z>5 else 15
                return [y-151,346-y,194-abs(x),opening]
            if item=='field':return [y-158,309-y,195-abs(x)]
            if item=='cargo':return [y-302,(603 if asset in ('cadet_cargo','cadet_parade_pants') else 553)-y]
            if item=='officer':return [y-156,337-y,192-abs(x)]
            if item=='coat':return [y-160,371-y,109-abs(x)]
            if item=='boots':return [y-575]
            return [y-163-10*(1-m.ramp(abs(x),10,27)),271-y,127-abs(x),
                    abs(x)-m.curve(y,[(160,16),(203,18),(241,21),(271,16)]) if z>12 else 12]
        per=[limits(p) for p in raw]
        poly=[(1,0,0),(0,1,0),(0,0,1)]
        for j in range(len(per[0])):
            poly=clip(poly,lambda w:sum(w[k]*per[k][j] for k in range(3)))
        if len(poly)<3:continue
        start=len(vertices)
        for w in poly:
            corners.append((tri,w))
            vertices.append(mix([shell_positions('',asset)[i] for i in tri],w))
            x,h,z=mix(raw,w);row=648-h
            if item=='jacket':
                u=sum(w[k]*per[k][-1] for k in range(3))
                v=min(271-row,127-abs(x))
            elif item in ('suit','coat','field','officer','cargo','combat','dress','lab','pumps'):
                if item in ("field","officer","lab") and abs(x)>101: x=(101+(abs(x)-101)*.23)*(1 if x>0 else -1)
                u=x if sum(p[2] for p in raw)>=0 else 300+x
                v=row
            else:
                u=abs(abs(x)-29);v=row-575
            uv.append((u/128,v/128))
        for j in range(1,len(poly)-1):indices.extend([start,start+j,start+j+1])
    blob=bytearray();views=[];access=[]
    def buf(data,fmt,kind):
        blob.extend(bytes(-len(blob)%4));offset=len(blob)
        for values in data:blob.extend(struct.pack('<'+fmt,*values))
        views.append(dict(buffer=0,byteOffset=offset,byteLength=len(blob)-offset))
        desc=dict(bufferView=len(views)-1,componentType=5123 if fmt=='H' else 5126,count=len(data),type=kind)
        if kind=='VEC3':desc.update(min=list(map(min,zip(*data))),max=list(map(max,zip(*data))))
        access.append(desc);return len(access)-1
    def panel_normals(points):
        sums=[[0.,0.,0.] for _ in points]
        for offset in range(0,len(indices),3):
            ids=indices[offset:offset+3]
            a,b,c=[points[i] for i in ids]
            normal=m.cross(m.sub(b,a),m.sub(c,a))
            for i in ids:
                for axis in range(3):sums[i][axis]+=normal[axis]
        if item not in ('suit','coat','field','officer','cargo','combat','dress','lab','pumps'):return [m.unit(n) for n in sums]
        # UV and panel boundaries duplicate corners. Share their normal to
        # keep the painted cloth from breaking into hard triangular patches.
        joined={}
        anchors=[tuple(round(v,7) for v in pos) for pos in vertices]
        for anchor,n in zip(anchors,sums):
            total=joined.setdefault(anchor,[0.,0.,0.])
            for i in range(3):total[i]+=n[i]
        return [m.unit(tuple(.84*a+.16*b for a,b in zip(m.unit(joined[k]),m.unit(n)))) for k,n in zip(anchors,sums)]
    neutral_normals=panel_normals(vertices)
    prim=dict(attributes=dict(POSITION=buf(vertices,'3f','VEC3'),NORMAL=buf(neutral_normals,'3f','VEC3'),TEXCOORD_0=buf(uv,'2f','VEC2')),indices=buf([(i,) for i in indices],'H','SCALAR'),targets=[])
    if asset=='cadet_parade_pants':
        # The gold braid follows the outer seam around each curved leg.
        braid=[]
        for tri,w in corners:
            x,h,z=mix([body.vertices[i] for i in tri],w)
            row=648-h
            side_depth=m.curve(row,[(302,8),(360,9),(420,8),(471,11),(507,-2),(553,-7)])
            braid.append((z-side_depth,abs(x)-29))
        prim['attributes']['TEXCOORD_1']=buf(braid,'2f','VEC2')
    names=[]
    for name in keys:
        pts=shell_positions(name,asset)
        delta=[m.sub(mix([pts[i] for i in ids],w),v) for (ids,w),v in zip(corners,vertices)]
        if max(abs(d) for p in delta for d in p)<1e-7:continue
        normals=panel_normals([tuple(a+b for a,b in zip(p,d)) for p,d in zip(vertices,delta)])
        normal_delta=[m.sub(n,b) for n,b in zip(normals,neutral_normals)]
        names.append(name)
        prim['targets'].append(dict(POSITION=buf(delta,'3f','VEC3'),NORMAL=buf(normal_delta,'3f','VEC3')))
    mesh=dict(name=item,primitives=[prim],weights=[0]*len(names),extras=dict(targetNames=names))
    doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name=item)],meshes=[mesh],accessors=access,bufferViews=views,buffers=[dict(uri=asset+'.bin',byteLength=len(blob))])
    (m.ASSETS/(asset+'.bin')).write_bytes(blob)
    (m.ASSETS/(asset+'.gltf')).write_text(json.dumps(doc,separators=(',',':')))
if __name__=='__main__':
    for item in ('jacket','boots','suit','coat','field','officer','cargo','combat','dress','lab','pumps'):build(item)
