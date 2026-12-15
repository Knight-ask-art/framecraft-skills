#!/usr/bin/env python3
"""Small deterministic orthogonal-room benchmark, not a photo-to-3D solver.
Rasterize explicit 3D box geometry once, and derive line/depth/normal and two
lighting previews from the same camera and visible surfaces. No model API.
Requires NumPy, Pillow, OpenCV. All geometry is authored synthetic test data.
"""
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
from PIL import Image
import cv2

PALETTE={'concrete':(0.67,0.65,0.61),'floor':(0.52,0.50,0.46),'steel':(.22,.25,.27),'wood':(.56,.39,.25),'glassframe':(.31,.34,.34),'wall':(.79,.77,.72)}
# x,y,z min/max, semantic object group and material. No people or decorative light edges.
def room():
    boxes=[]
    def b(name,a,c,m='concrete'):
        boxes.append((name,np.array(a,float),np.array(c,float),m))
    b('floor',(-4,0,-.18),(4,9,0),'floor');b('left-wall',(-4.18,0,0),(-4,9.18,4.5),'wall');b('back-wall',(-4,9,0),(4,9.18,4.5),'wall')
    # Right wall with actual open window apertures and deep reveals.
    b('right-wall',(4,0,0),(4.2,9,1.0),'wall');b('right-wall',(4,0,3.55),(4.2,9,4.5),'wall')
    for y0,y1 in [(0,1.25),(3.25,3.57),(5.56,5.88),(7.87,9)]:b('right-wall',(4,y0,1),(4.2,y1,3.55),'wall')
    for y0,y1 in [(1.25,3.25),(3.57,5.56),(5.88,7.87)]:
        for y in (y0,y1-.045):b('window-frame',(3.96,y,1.03),(4.04,y+.045,3.53),'glassframe')
        for z in (1.03,3.47):b('window-frame',(3.96,y0,z),(4.04,y1,z+.055),'glassframe')
        mid=(y0+y1)/2;b('window-frame',(3.96,mid,1.03),(4.04,mid+.045,3.53),'glassframe')
    b('ceiling',(-4,0,4.5),(4,9,4.64),'wall')
    for y in (1.6,4.3,7.2):b('roof-beam',(-4,y,4.13),(4,y+.18,4.5),'concrete')
    # Structural mezzanine and connected stairs.
    b('mezzanine',(-4,6.6,2.25),(-.65,9,2.47));b('support-column',(-.87,6.6,0),(-.65,6.82,2.25),'steel');b('support-column',(-.87,8.65,0),(-.65,8.87,2.25),'steel')
    n=13; start=2.18; run=(6.6-start)/n
    for i in range(n):
        y=start+i*run; z=2.47*(i+1)/n;b('stair',(-3.83,y,0),(-2.2,y+run,z))
    # Mezzanine guard, leave entry above stairs clear. Vertical posts and two bars.
    for x in (-2.16,-1.4,-.70):b('guard-post',(x-.035,6.63,2.47),(x+.035,6.70,3.45),'steel')
    for z in (3.42,3.02):b('guard-bar',(-2.16,6.64,z),(-.65,6.70,z+.055),'steel')
    for y in (7.75,8.85):b('guard-post',(-.72,y,2.47),(-.65,y+.07,3.45),'steel')
    for z in (3.42,3.02):b('guard-bar',(-.72,6.64,z),(-.65,8.92,z+.055),'steel')
    # Work table, storage bench. Real surfaces/legs instead of floating shapes.
    b('tabletop',(.5,4.0,.90),(2.65,5.35,1.00),'wood')
    for x in (.56,2.48):
        for y in (4.06,5.18):b('table-leg',(x,y,0),(x+.11,y+.11,.90),'steel')
    b('bench-top',(1.1,7.58,.83),(3.55,8.62,.93),'wood')
    for x in (1.17,3.4):
        for y in (7.66,8.43):b('bench-leg',(x,y,0),(x+.10,y+.10,.83),'steel')
    b('cabinet',(.55,8.43,0),(.98,8.96,1.55),'steel')
    return boxes

def unit(a): return a/np.linalg.norm(a)

def raster(boxes,width=1152,height=768):
    if type(width) is not int or type(height) is not int or not (64<=width<=2048 and 64<=height<=2048 and width*height<=2_000_000):
        raise ValueError('Fixture resolution must be 64-2048 pixels per side and at most two megapixels')
    eye=np.array([1.05,-2.05,1.78]); forward=unit(np.array([-.18,5.8,1.87])-eye);right=unit(np.cross(forward,[0,0,1]));up=unit(np.cross(right,forward));f=width/(2*math.tan(math.radians(68/2)))
    depth=np.full((height,width),np.inf); obj=np.full((height,width),-1,np.int32); normal=np.zeros((height,width,3),np.float32);base=np.zeros((height,width,3),np.float32)
    # outward normal, consistently ordered box face vertices
    faces=[([0,4,6,2],[-1,0,0]),([1,3,7,5],[1,0,0]),([0,1,5,4],[0,-1,0]),([2,6,7,3],[0,1,0]),([0,2,3,1],[0,0,-1]),([4,5,7,6],[0,0,1])]
    groups={n:i for i,n in enumerate(dict.fromkeys(x[0] for x in boxes))}
    for name,lo,hi,mat in boxes:
        corners=np.array([[hi[0] if i&1 else lo[0],hi[1] if i&2 else lo[1],hi[2] if i&4 else lo[2]] for i in range(8)])
        rel=corners-eye; z=rel@forward
        if np.any(z<=.05):raise ValueError('Fixture crosses near plane')
        p=np.stack((width/2+f*(rel@right)/z,height/2-f*(rel@up)/z),axis=1)
        for ids,n in faces:
            n=np.array(n,float)
            if np.dot(n,eye-corners[ids[0]])<=0:continue
            for tri in ((ids[0],ids[1],ids[2]),(ids[0],ids[2],ids[3])):
                a,b,c=p[list(tri)];x0=max(0,math.floor(min(a[0],b[0],c[0])));x1=min(width-1,math.ceil(max(a[0],b[0],c[0])));y0=max(0,math.floor(min(a[1],b[1],c[1])));y1=min(height-1,math.ceil(max(a[1],b[1],c[1])))
                if x1<x0 or y1<y0:continue
                xx,yy=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5);v0=b-a;v1=c-a;det=v0[0]*v1[1]-v0[1]*v1[0]
                if abs(det)<1e-9:continue
                u=((xx-a[0])*v1[1]-(yy-a[1])*v1[0])/det;v=(v0[0]*(yy-a[1])-v0[1]*(xx-a[0]))/det;w=1-u-v;inside=(u>=-1e-6)&(v>=-1e-6)&(w>=-1e-6)
                iz=w/z[tri[0]]+u/z[tri[1]]+v/z[tri[2]];zz=1/np.maximum(iz,1e-9);sl=np.s_[y0:y1+1,x0:x1+1];m=inside&(zz<depth[sl]-1e-6)
                depth[sl][m]=zz[m];obj[sl][m]=groups[name];normal[sl][m]=n;base[sl][m]=PALETTE[mat]
    return {'depth':depth,'object':obj,'normal':normal,'base':base,'eye':eye,'forward':forward,'right':right,'up':up,'f':f}

def lines(g):
    z=g['depth'];o=g['object'];n=g['normal']; valid=o>=0;h,w=o.shape
    major=np.zeros((h,w),np.uint8);minor=major.copy()
    # A steep projected slope on the same physical plane is not an occlusion.
    xx=(np.arange(w)+.5-w/2)/g['f']; yy=(np.arange(h)+.5-h/2)/g['f']
    ray_dot=n@g['forward']+(n@g['right'])*xx[None,:]-(n@g['up'])*yy[:,None]
    plane=np.zeros_like(z);np.multiply(z,ray_dot,out=plane,where=valid);plane+=n@g['eye']
    for axis in (0,1):
        a=np.s_[:-1,:] if axis==0 else np.s_[:,:-1];b=np.s_[1:,:] if axis==0 else np.s_[:,1:];va,vb=valid[a],valid[b]
        both=va&vb; delta=np.zeros_like(z[a]);np.subtract(z[a],z[b],out=delta,where=both);delta=np.abs(delta)
        # Relative depth jump, surface-normal crease and meaningful object border.
        d=np.zeros_like(z[a]);np.minimum(z[a],z[b],out=d,where=both)
        same_normal=np.sum(n[a]*n[b],axis=-1)>.999
        same_plane=same_normal&(np.abs(plane[a]-plane[b])<.002)
        sil=(va^vb)|(both&~same_plane&(delta>.045+.018*d)); crease=both&((~same_normal)|(o[a]!=o[b]))&~sil
        major[a]|=sil.astype(np.uint8);minor[a]|=crease.astype(np.uint8)
    # Separate roles, no light or shading edges. Preserve a neutral white field.
    broad=cv2.dilate(major,cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3)))
    return 255-np.maximum(broad*105,np.maximum(major*255,minor*235)).astype(np.uint8)

def light(g,boxes,kind):
    """Lambertian preview and hard directional shadow from explicit boxes."""
    if kind not in ('warm','cool'):raise ValueError('Unknown fixture lighting preset')
    o=g['object'];valid=o>=0;h,w=o.shape;n=g['normal'][valid].astype(float);z=g['depth'][valid]; yy,xx=np.where(valid)
    rays=g['forward']+(xx+.5-w/2)[:,None]/g['f']*g['right']-(yy+.5-h/2)[:,None]/g['f']*g['up'];pts=g['eye']+rays*z[:,None]+n*.004
    direction,ambient,key,sky=(unit(np.array([-.5,-.65,.62])),np.array([.30,.40,.52]),np.array([1.05,.88,.66]),[.84,.88,.92]) if kind=='warm' else (unit(np.array([.85,-.3,.46])),np.array([.39,.30,.25]),np.array([.65,.88,1.15]),[.63,.74,.88])
    lit=np.maximum(n@direction,0.); shadows=np.zeros(len(pts),bool); eligible=np.flatnonzero(lit>.01)
    # Treat the front of the fixture as an open stage. A skylight is implicit in
    # the preview: remove ceiling and roof from shadow blockers only. This is a
    # synthetic lighting test, not an architectural lighting simulation.
    q=pts[eligible]
    for name,lo,hi,_ in boxes:
        if name in ('ceiling','roof-beam'):continue
        t1=(lo-q)/direction;t2=(hi-q)/direction;near=np.maximum.reduce(np.minimum(t1,t2),axis=1);far=np.minimum.reduce(np.maximum(t1,t2),axis=1);hit=(far>=np.maximum(near,.012))&(far>.012);shadows[eligible]|=hit
    intensity=ambient+lit[:,None]*(~shadows)[:,None]*key*.72
    color=np.clip(g['base'][valid]*intensity,0,1)**(1/2.2);im=np.broadcast_to(np.array(sky),(h,w,3)).copy();im[valid]=color
    return np.uint8(np.clip(im*255,0,255))

def run(out,width=1152,height=768):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    paths={k:out/(k+'.png') for k in ('lineart','warm','cool','depth','normal')}
    if any(p.exists() for p in paths.values()) or (out/'receipt.json').exists():raise ValueError('Fixture outputs must be new')
    boxes=room();g=raster(boxes,width,height);l=lines(g);Image.fromarray(l).convert('RGB').save(paths['lineart'])
    a=light(g,boxes,'warm');b=light(g,boxes,'cool');Image.fromarray(a).save(paths['warm']);Image.fromarray(b).save(paths['cool'])
    v=g['object']>=0;z=g['depth'];d=np.zeros(z.shape,np.uint8);d[v]=np.uint8(255*(1-(z[v]-z[v].min())/max(z[v].max()-z[v].min(),1e-6)));Image.fromarray(d).save(paths['depth']);norm=np.zeros((*z.shape,3),np.uint8);norm[v]=np.uint8((g['normal'][v]+1)*127.5);Image.fromarray(norm).save(paths['normal'])
    geom=hashlib.sha256(g['object'].tobytes()+g['normal'].tobytes()+g['depth'].tobytes()).hexdigest()
    result={'fixture':'authored empty workshop blockout','boxes':len(boxes),'size':[width,height],'geometry_sha256':geom,'same_geometry_for_all_outputs':True,'lineart_sha256':hashlib.sha256(l.tobytes()).hexdigest(),'light_change_fraction':float(np.mean(np.any(np.abs(a.astype(int)-b.astype(int))>15,axis=2))),'note':'Explicit 3D fixture with two synthetic directional lighting previews; not generative relighting or photorealism validation.'}
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True);p.add_argument('--width',type=int,default=1152);p.add_argument('--height',type=int,default=768);a=p.parse_args();print(json.dumps(run(a.out,a.width,a.height),indent=2))
