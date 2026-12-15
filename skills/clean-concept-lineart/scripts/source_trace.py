#!/usr/bin/env python3
"""Source-registered, reviewed structural tracing. Not autonomous semantic extraction.
Propose line segments from pixels; explicitly select physical edges before rendering.
PNG and SVG contain only reviewed visible strokes. Requires Pillow + NumPy; propose needs OpenCV.
"""
import argparse, json, math, re, xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from local_repair import digest, rgb
from structure_anchor import load_spec

ROLE_WIDTH = {'L1':2.35, 'L2':1.55, 'L3':1.0, 'L4':0.70}

def need(ok, message):
    if not ok: raise ValueError(message)

def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def save(p, obj): Path(p).write_text(json.dumps(obj, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
def fresh(p, suffix):
    p=Path(p); need(p.suffix.lower()==suffix and not p.exists(), 'Output must be a new '+suffix+' file'); return p

def points_ok(points, w, h):
    return isinstance(points,list) and 2<=len(points)<=500 and all(isinstance(p,list) and len(p)==2 and all(type(v) is int for v in p) and 0<=p[0]<w and 0<=p[1]<h for p in points) and any(p!=points[0] for p in points[1:])

def bind(source,spec):
    a=rgb(source); h,w=a.shape[:2]; s=read(spec)
    need(s.get('schema')==1 and s.get('source_sha256')==digest(source) and s.get('size')==[w,h], 'Source hash or dimensions mismatch')
    return s,a,w,h

def propose(source, regions, output, overlay=None):
    import cv2
    s,a,w,h=bind(source,regions); out=fresh(output,'.json'); ov=fresh(overlay,'.png') if overlay else None
    g=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY); b=cv2.bilateralFilter(g,9,30,7)
    raw=cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(b)[0]; raw=[] if raw is None else raw.reshape(-1,4)
    result=[]; ids=set(); limit=0
    for region in s.get('regions',[]):
        rid=region['id']; need(re.fullmatch('[a-z0-9-]+',rid) and rid not in ids,'Invalid region id'); ids.add(rid)
        poly=region['polygon']; need(points_ok(poly,w,h) and len(poly)>=3,'Invalid region polygon')
        need(isinstance(region.get('angles'),list) and region['angles'] and all(isinstance(x,(int,float)) and 0<=x<180 for x in region['angles']),'Angles must be undirected degrees [0,180)')
        cap=region.get('cap',20); minlen=region.get('min_length',25); tol=region.get('angle_tolerance',8)
        need(type(cap) is int and 1<=cap<=100 and 5<=minlen<=max(w,h) and 0<tol<=30,'Invalid proposal settings')
        p=np.asarray(poly,np.float32); cand=[]
        for x,y,x2,y2 in raw:
            length=math.hypot(x2-x,y2-y); ang=math.degrees(math.atan2(y2-y,x2-x))%180
            if length<minlen or min(abs((ang-v+90)%180-90) for v in region['angles'])>tol: continue
            if any(cv2.pointPolygonTest(p,(float(x+(x2-x)*t),float(y+(y2-y)*t)),False)<0 for t in np.linspace(0,1,9)): continue
            pts=[[min(w-1,max(0,round(float(x)))),min(h-1,max(0,round(float(y))))],[min(w-1,max(0,round(float(x2)))),min(h-1,max(0,round(float(y2))))]]
            if points_ok(pts,w,h): cand.append((length,pts))
        # Prefer longer candidates; do not claim these are semantic or merge neighboring parallel edges.
        cand.sort(key=lambda item:(-item[0],item[1]))
        for n,(length,pts) in enumerate(cand[:cap],1): result.append({'id':f'{rid}-{n:03d}','region':rid,'points':pts,'length_px':round(length,2),'status':'unreviewed'})
        limit+=cap
    need(bool(ids) and limit<=500,'Provide 1+ regions and at most 500 candidate slots')
    report={'schema':1,'source_sha256':digest(source),'size':[w,h],'regions_sha256':digest(regions),'detector':'OpenCV LSD on bilateral-filtered source','candidates':result,'note':'Unreviewed suggestions; shadows, highlights, texture and missed edges are possible.'}
    save(out,report)
    if ov:
        image=Image.fromarray(a,'RGB'); d=ImageDraw.Draw(image)
        for c in result:
            pts=[tuple(x) for x in c['points']]; d.line(pts,fill=(0,230,255),width=2); x,y=pts[0];d.text((min(w-110,x+3),min(h-15,y+3)),c['id'],fill=(255,95,10),stroke_width=1,stroke_fill=(0,0,0))
        image.save(ov)
    return {'count':len(result),'proposals_sha256':digest(out),'source_sha256':digest(source),'note':report['note']}

def collect(source, spec, anchors=None, proposals=None):
    s,a,w,h=bind(source,spec); rows=[]; ids=set()
    def add(item):
        sid=item.get('id'); need(isinstance(sid,str) and re.fullmatch('[a-z0-9-]+',sid) and sid not in ids,'Invalid or duplicate stroke id')
        need(item.get('role') in ROLE_WIDTH and points_ok(item.get('points'),w,h),'Invalid role or coordinates: '+sid)
        need(item.get('decision')=='keep' and isinstance(item.get('evidence'),str) and item['evidence'].strip(),'Only individually reviewed physical strokes may render: '+sid)
        ids.add(sid);rows.append(item)
    if anchors:
        v,_=load_spec(source,anchors); need(s.get('anchors_sha256')==digest(anchors),'Wrong anchor version')
        overrides=s.get('anchor_roles',{}); excludes=s.get('anchor_exclusions',{})
        allids={i['id'] for i in v['anchors']}
        need(set(overrides)|set(excludes)<=allids and not set(overrides)&set(excludes),'Unknown or conflicting anchor override')
        need(all(isinstance(x,str) and x.strip() for x in excludes.values()),'Every excluded anchor needs a reason')
        for x in v['anchors']:
            if x['id'] in excludes: continue
            role=overrides.get(x['id'],{3:'L1',2:'L2',1:'L3',4:'L1'}[x['width']]);add({'id':x['id'],'points':x['points'],'role':role,'decision':'keep','evidence':x['evidence'],'origin':'reviewed anchor'})
    else: need('anchors_sha256' not in s,'Referenced anchors must be supplied')
    for x in s.get('strokes',[]): add({**x,'origin':'manual review'})
    if proposals:
        p,_,_,_=bind(source,proposals);need(s.get('proposals_sha256')==digest(proposals),'Wrong proposal version'); by={x['id']:x for x in p['candidates']}
        for x in s.get('selected_proposals',[]):
            sid=x.get('id');need(sid in by,'Unknown proposal id');add({**x,'points':by[sid]['points'],'origin':'reviewed detector proposal'})
    else: need(not s.get('selected_proposals') and 'proposals_sha256' not in s,'Selected proposals require actual proposal file')
    need(bool(rows),'No reviewed strokes');return s,a,w,h,rows

def render(source, spec, output, anchors=None, proposals=None, svg=None, overlay=None, supersample=4):
    s,a,w,h,rows=collect(source,spec,anchors,proposals); out=fresh(output,'.png'); sv=fresh(svg,'.svg') if svg else None;ov=fresh(overlay,'.png') if overlay else None
    need(type(supersample) is int and 2<=supersample<=4 and w*h*supersample**2<=80_000_000,'Render size exceeds safe supersampling limit')
    factor=min(w,h)/1024; k=supersample
    canvas=Image.new('L',(w*k,h*k),255); draw=ImageDraw.Draw(canvas)
    root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':f'0 0 {w} {h}','width':str(w),'height':str(h)})
    ET.SubElement(root,'rect',{'width':'100%','height':'100%','fill':'white'})
    for role in reversed(list(ROLE_WIDTH)):
        group=ET.SubElement(root,'g',{'id':role,'fill':'none','stroke':'black','stroke-width':str(round(ROLE_WIDTH[role]*factor,3)),'stroke-linecap':'round','stroke-linejoin':'round'})
        width=max(1,round(ROLE_WIDTH[role]*factor*k)); radius=(width-1)/2
        for item in rows:
            if item['role']!=role:continue
            pts=[(x*k,y*k) for x,y in item['points']];draw.line(pts,fill=0,width=width,joint='curve')
            for x,y in [pts[0],pts[-1]]: draw.ellipse((x-radius,y-radius,x+radius,y+radius),fill=0)
            ET.SubElement(group,'polyline',{'id':item['id'],'points':' '.join(f'{x},{y}' for x,y in item['points'])})
    canvas=canvas.resize((w,h),Image.Resampling.LANCZOS).convert('RGB');canvas.save(out)
    if sv:ET.ElementTree(root).write(sv,encoding='utf-8',xml_declaration=True)
    if ov:
        im=Image.fromarray(a,'RGB');d=ImageDraw.Draw(im)
        for x in rows: d.line([tuple(p) for p in x['points']],fill=(0,220,255),width=2,joint='curve')
        im.save(ov)
    return {'source_sha256':digest(source),'spec_sha256':digest(spec),'output_sha256':digest(out),'size':[w,h],'strokes':len(rows),'role_counts':{r:sum(x['role']==r for x in rows) for r in ROLE_WIDTH},'selected_detector_segments':sum(x['origin']=='reviewed detector proposal' for x in rows),'route':'reviewed-source-registered-trace','note':'Source-registered control/layout candidate; not autonomous conversion, a production acceptance, or a relighting test.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('propose');q.add_argument('--source',required=True);q.add_argument('--regions',required=True);q.add_argument('--output',required=True);q.add_argument('--overlay')
    q=sub.add_parser('render');q.add_argument('--source',required=True);q.add_argument('--spec',required=True);q.add_argument('--output',required=True);q.add_argument('--anchors');q.add_argument('--proposals');q.add_argument('--svg');q.add_argument('--overlay')
    a=p.parse_args();kw=vars(a);cmd=kw.pop('cmd');print(json.dumps(propose(**kw) if cmd=='propose' else render(**kw),indent=2,ensure_ascii=False))
if __name__=='__main__':main()
