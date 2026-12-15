#!/usr/bin/env python3
"""Render a reviewed vector trace with explicit depth and stroke finish.
This is a vector presentation layer, not image editing or semantic extraction.
No new centerlines are inferred. All per-stroke decisions are trace-hash bound.
"""
import argparse, json, math, xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
from source_trace import collect, need, read, fresh, ROLE_WIDTH
from local_repair import digest

PROFILES = {'balanced':{'L1':2.65,'L2':1.52,'L3':0.98,'L4':0.70},
            'selective':{'L1':3.0,'L2':1.55,'L3':0.87,'L4':0.67}}
DEPTH={'near':1.12,'middle':1.0,'far':0.78}


def setup(source,trace,finish,anchors=None,proposals=None):
    _,_,w,h,rows=collect(source,trace,anchors,proposals)
    s=read(finish)
    need(s.get('schema')==1 and s.get('trace_sha256')==digest(trace) and s.get('source_sha256')==digest(source),'Wrong source or trace for ink finish')
    need(s.get('profile') in PROFILES,'Unknown ink profile')
    overrides=s.get('strokes',{});need(isinstance(overrides,dict),'Stroke overrides must be an object')
    by={x['id']:x for x in rows};need(set(overrides)<=set(by),'Unknown stroke id')
    # A free terminal cannot be on/near another reviewed centerline.
    # Exact/near connections are intentionally not stylized away.
    def endpoint_clear(point,sid):
        p=np.array(point,dtype=float)
        for other in rows:
            if other['id']==sid: continue
            for a,b in zip(other['points'],other['points'][1:]):
                a=np.asarray(a,float);b=np.asarray(b,float);v=b-a
                t=np.clip(np.dot(p-a,v)/max(np.dot(v,v),1e-9),0,1)
                if np.linalg.norm(p-(a+t*v))<=4*min(w,h)/1024: return False
        return True
    result=[]
    for row in rows:
        opt=overrides.get(row['id'],{})
        need(isinstance(opt,dict) and set(opt)<={'depth','free_start','free_end','evidence'},'Invalid stroke finish fields')
        depth=opt.get('depth','middle');need(depth in DEPTH,'Invalid reviewed depth')
        fs=opt.get('free_start',False);fe=opt.get('free_end',False)
        need(type(fs) is bool and type(fe) is bool,'Free-end flags must be bool')
        if opt: need(isinstance(opt.get('evidence'),str) and opt['evidence'].strip(),'Finish overrides need evidence')
        if fs or fe:
            need(row['role'] in ('L3','L4'),'Primary and structural strokes cannot taper')
            if fs:need(endpoint_clear(row['points'][0],row['id']),'Start endpoint intersects another stroke')
            if fe:need(endpoint_clear(row['points'][-1],row['id']),'End endpoint intersects another stroke')
        width=PROFILES[s['profile']][row['role']]*DEPTH[depth]*min(w,h)/1024
        # Preserve the line roles even after depth adjustment. Minimum 0.65 px at 1024.
        width=max(0.65*min(w,h)/1024,width)
        result.append({**row,'depth':depth,'width':width,'free_start':fs,'free_end':fe})
    return s,w,h,result


def fragments(row):
    """Subdivide along unchanged polylines. Taper only reviewed free terminals."""
    pts=np.asarray(row['points'],float);lens=np.linalg.norm(np.diff(pts,axis=0),axis=1)
    total=float(lens.sum());need(total>0,'Zero-length path')
    span=min(14.,total*.19)
    def width_at(d):
        weight=1.
        if row['free_start']:weight=min(weight,0.62+0.38*min(d/span,1.))
        if row['free_end']:weight=min(weight,0.62+0.38*min((total-d)/span,1.))
        return row['width']*weight
    d0=0.
    for a,b,l in zip(pts,pts[1:],lens):
        if l<=0:continue
        n=max(1,math.ceil(l/2)) if row['free_start'] or row['free_end'] else 1
        for i in range(n):
            t0=i/n;t1=(i+1)/n
            yield a+(b-a)*t0,a+(b-a)*t1,width_at(d0+l*(t0+t1)/2)
        d0+=l


def render(source,trace,finish,output,anchors=None,proposals=None,svg=None):
    s,w,h,rows=setup(source,trace,finish,anchors,proposals)
    out=fresh(output,'.png'); sv=fresh(svg,'.svg') if svg else None
    k=4;need(w*h*k*k<=80_000_000,'Render too large')
    im=Image.new('L',(w*k,h*k),255);d=ImageDraw.Draw(im)
    root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':f'0 0 {w} {h}','width':str(w),'height':str(h)})
    ET.SubElement(root,'rect',{'width':'100%','height':'100%','fill':'white'})
    for role in reversed(list(ROLE_WIDTH)):
        group=ET.SubElement(root,'g',{'id':role,'fill':'none','stroke':'black','stroke-linecap':'round','stroke-linejoin':'round'})
        for r in rows:
            if r['role']!=role:continue
            if not(r['free_start'] or r['free_end']):
                pts=[(x*k,y*k) for x,y in r['points']];width=max(1,round(r['width']*k));d.line(pts,fill=0,width=width,joint='curve')
                rad=(width-1)/2
                for x,y in (pts[0],pts[-1]):d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=0)
                ET.SubElement(group,'polyline',{'id':r['id'],'points':' '.join(f'{x},{y}' for x,y in r['points']),'stroke-width':f"{r['width']:.4f}"})
            else:
                g=ET.SubElement(group,'g',{'id':r['id']})
                for a,b,width in fragments(r):
                    p=tuple(a*k);q=tuple(b*k);ww=max(1,round(width*k));d.line([p,q],fill=0,width=ww);rad=(ww-1)/2
                    for x,y in (p,q):d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=0)
                    ET.SubElement(g,'line',{'x1':f'{a[0]:.4f}','y1':f'{a[1]:.4f}','x2':f'{b[0]:.4f}','y2':f'{b[1]:.4f}','stroke-width':f'{width:.4f}'})
    im.resize((w,h),Image.Resampling.LANCZOS).convert('RGB').save(out)
    if sv:ET.ElementTree(root).write(sv,encoding='utf-8',xml_declaration=True)
    return {'source_sha256':digest(source),'trace_sha256':digest(trace),'finish_sha256':digest(finish),'output_sha256':digest(out),'profile':s['profile'],'size':[w,h],'centerline_count':len(rows),'tapered_paths':sum(x['free_start'] or x['free_end'] for x in rows),'depth_counts':{z:sum(x['depth']==z for x in rows) for z in DEPTH},'note':'Presentation variant of reviewed vector control map; not an independently accepted finished line art.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','trace','finish','output'):p.add_argument('--'+name,required=True)
    for name in ('anchors','proposals','svg'):p.add_argument('--'+name)
    print(json.dumps(render(**vars(p.parse_args())),indent=2))
