"""Peaked officer cap, in the same head coordinates as the body."""
import json, math, struct
from make_body import ASSETS,S

def build(visor=False):
    points=[]; colors=[]; normals=[]
    def face(poly,color):
        for i in range(1,len(poly)-1):
            a,b,c=poly[0],poly[i],poly[i+1]
            u=[b[j]-a[j] for j in range(3)];v=[c[j]-a[j] for j in range(3)]
            n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
            l=math.sqrt(sum(k*k for k in n)) or 1
            for p in (a,b,c):
                points.append(tuple(k*S for k in p));colors.append(color);normals.append(tuple(k/l for k in n))
    def ring(w,d,row,tilt):
        return [(w*math.sin(a),648-row+tilt*math.cos(a),d*math.cos(a)-4) for a in [math.tau*i/16 for i in range(16)]]
    rings=[ring(*spec) for spec in [(39,43,91,-2),(40,44,84,-1),(41,45,81,-1),(48,49,68,4),(43,46,59,6),(28,31,55,5)]]
    cream=(.67,.60,.61);navy=(.048,.052,.080);gold=(.65,.43,.17)
    for lower,upper,col in zip(rings,rings[1:],[navy,gold,cream,cream,cream]):
        for j in range(16):
            k=(j+1)%16;face([lower[j],lower[k],upper[k],upper[j]],col)
    face(list(reversed(rings[-1])),cream)
    brim=ring(42,60,94,-3)
    for j in range(-3,3):face([rings[0][j],brim[j],brim[j+1],rings[0][j+1]],navy)
    face([(-4,566,41),(0,562,42),(4,566,41),(0,574,43)],gold)
    if visor:
        points.clear();colors.clear();normals.clear()
        # A swept ceramic brow, dark lens, and cheek fins follow both temples.
        shell=(.77,.79,.81);lens=(.052,.092,.118);edge=(.35,.40,.45)
        for sign in (-1,1):
            def band(rows,color):
                for a,b in zip(rows,rows[1:]):
                    poly=[]
                    for point,row in ((a,a[2]),(b,b[2]),(b,b[3]),(a,a[3])):
                        poly.append((sign*point[0],498+(150-row)*.91,point[1]))
                    face(poly,color)
            band([(0,44,102,111),(12,40,100,110),(24,32,97,108),(32,16,96,107),(32,0,98,106)],shell)
            band([(0,44,111,115),(12,40,110,119),(24,32,108,116),(32,16,107,111)],lens)
            band([(0,44,115,124),(7,42,117,119),(15,38,118,121),(24,32,116,119),(32,16,111,119),(32,0,106,110)],shell)
            band([(0,44.2,110,111),(12,40.2,109,110),(24,32.2,107,108),(32,16.2,106,107)],edge)
    stem='visor' if visor else 'cap'
    buf=bytearray(); views=[];access=[]
    def put(values):
        start=len(buf)
        for v in values:buf.extend(struct.pack('<3f',*v))
        views.append(dict(buffer=0,byteOffset=start,byteLength=len(buf)-start))
        access.append(dict(bufferView=len(views)-1,componentType=5126,count=len(values),type='VEC3',min=list(map(min,zip(*values))),max=list(map(max,zip(*values)))))
        return len(access)-1
    pr=dict(attributes=dict(POSITION=put(points),NORMAL=put(normals),COLOR_0=put(colors)),material=0,targets=[dict(POSITION=put([(0,v,0)]*len(points))) for v in (.22,-.18)])
    start=len(buf)
    for (x,y,z),col in zip(points,colors):
        panel=0 if col==navy else 1 if col==cream else 2
        buf.extend(struct.pack('<2f',x+z*.3,panel+.25+(y-1.6)*.2))
    views.append(dict(buffer=0,byteOffset=start,byteLength=len(buf)-start))
    access.append(dict(bufferView=len(views)-1,componentType=5126,count=len(points),type='VEC2'))
    pr['attributes']['TEXCOORD_0']=len(access)-1
    mesh=dict(name='Cap',primitives=[pr],weights=[0,0],extras=dict(targetNames=['HeightPlus','HeightMinus']))
    doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[mesh],materials=[dict(doubleSided=True,pbrMetallicRoughness=dict(metallicFactor=0,roughnessFactor=1))],buffers=[dict(uri=stem+'.bin',byteLength=len(buf))],bufferViews=views,accessors=access)
    (ASSETS/(stem+'.bin')).write_bytes(buf);(ASSETS/(stem+'.gltf')).write_text(json.dumps(doc))
if __name__=='__main__':build()
