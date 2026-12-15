#!/usr/bin/env python3
"""Audit source-registered structural guides; not an automatic artistic judge.
Use human-reviewed visible polylines. Never infer geometric truth from brightness.
Pillow + NumPy. All coordinates are in the original source pixel frame.
"""
import argparse, json, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from local_repair import digest, rgb


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_spec(source, spec):
    s=json.loads(Path(spec).read_text(encoding='utf-8')); a=rgb(source); h,w=a.shape[:2]
    require(s.get('schema')==1 and s.get('source_sha256')==digest(source), 'Wrong source or changed source bytes')
    require(s.get('size')==[w,h], 'Source dimensions mismatch')
    require(isinstance(s.get('anchors'),list) and len(s['anchors'])>=3, 'At least three visible landmarks required')
    ids=set(); groups=set()
    for item in s['anchors']:
        require(isinstance(item,dict) and isinstance(item.get('id'),str) and re.fullmatch(r'[a-z0-9-]+',item['id']) and item['id'] not in ids, 'Invalid/duplicate anchor id')
        ids.add(item['id']); group=item.get('group'); require(isinstance(group,str) and group.strip(),'Missing landmark group');groups.add(group)
        pts=item.get('points'); require(isinstance(pts,list) and 2<=len(pts)<=200,'Invalid polyline')
        require(all(isinstance(p,list) and len(p)==2 and all(type(v) is int for v in p) and 0<=p[0]<w and 0<=p[1]<h for p in pts),'Out-of-frame coordinates')
        require(any(p!=pts[0] for p in pts[1:]),'Degenerate line')
        require(type(item.get('width')) is int and 1<=item['width']<=4,'Guide width must be 1-4 pixels')
        require(isinstance(item.get('evidence'),str) and item['evidence'].strip(),'Missing source observation')
    require(len(groups)>=3,'Use at least three independent landmark groups')
    return s,a


def guide(source,spec,output,overlay=None):
    s,a=load_spec(source,spec); w,h=s['size']; out=Path(output)
    require(not out.exists() and out.suffix.lower()=='.png','Output must be a new PNG')
    g=Image.new('L',(w,h),255); d=ImageDraw.Draw(g)
    for anchor in s['anchors']:
        d.line([tuple(p) for p in anchor['points']],fill=0,width=anchor['width'],joint='curve')
    g.convert('RGB').save(out)
    if overlay:
        o=Path(overlay);require(not o.exists() and o.suffix.lower()=='.png','Overlay must be a new PNG')
        im=Image.fromarray(a,'RGB');layer=Image.new('RGBA',(w,h));ld=ImageDraw.Draw(layer)
        for anchor in s['anchors']:
            ld.line([tuple(p) for p in anchor['points']],fill=(0,210,255,220),width=3,joint='curve')
        Image.alpha_composite(im.convert('RGBA'),layer).convert('RGB').save(o)
    return {'source_sha256':digest(source),'spec_sha256':digest(spec),'guide_sha256':digest(out),'anchor_count':len(s['anchors']),'note':'Human-marked control guide, not a final line-art render.'}


def audit(source,spec,candidate,tolerance=5,threshold=180,min_support=.75):
    s,a=load_spec(source,spec); c=rgb(candidate)
    require(type(tolerance) is int and 1<=tolerance<=12,'Tolerance must be 1-12 px');require(type(threshold) is int and 40<=threshold<=220,'Ink threshold must be 40-220');require(.5<=min_support<=1,'Invalid minimum support')
    result={'source_sha256':digest(source),'spec_sha256':digest(spec),'candidate_sha256':digest(candidate),'size':s['size'],'tolerance_px':tolerance,'min_support':min_support}
    if c.shape!=a.shape:return {**result,'pass':False,'reason':'dimensions-changed','anchors':[],'groups':{}}
    # Candidate must be a neutral line drawing; do not run on a colored relight.
    luma=c.astype(float)@np.array([.299,.587,.114]); ink=luma<=threshold
    near=np.asarray(Image.fromarray(ink.astype(np.uint8)*255).filter(ImageFilter.MaxFilter(2*tolerance+1)))>0
    records=[]; totals={}
    for p in s['anchors']:
        im=Image.new('L',tuple(s['size'])); ImageDraw.Draw(im).line([tuple(x) for x in p['points']],fill=255,width=1)
        m=np.asarray(im)>0; support=float(near[m].mean()); records.append({'id':p['id'],'group':p['group'],'support':support,'pass':support>=min_support})
        totals.setdefault(p['group'],[]).append(support)
    groups={k:{'minimum':min(v),'mean':sum(v)/len(v),'pass':min(v)>=min_support} for k,v in totals.items()}
    chroma=float((np.ptp(c.astype(np.int16),axis=2)>12).mean()); ink_fraction=float(ink.mean())
    ok=all(r['pass'] for r in records) and chroma<=.01 and ink_fraction<.25
    return {**result,'pass':ok,'reason':'anchor-support-only' if ok else 'anchor-or-line-domain-mismatch','anchors':records,'groups':groups,'mean_support':sum(x['support'] for x in records)/len(records),'ink_fraction':ink_fraction,'chroma_fraction':chroma,'note':'A passed guide is not proof of source identity, geometry, occlusion, image quality or relight fidelity. Visual review of every landmark remains mandatory; dense black noise can mimic support.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    for cmd in ('guide','audit'):
        t=sub.add_parser(cmd);t.add_argument('--source',required=True);t.add_argument('--spec',required=True)
        if cmd=='guide':t.add_argument('--output',required=True);t.add_argument('--overlay')
        else:t.add_argument('--candidate',required=True);t.add_argument('--tolerance',type=int,default=5);t.add_argument('--threshold',type=int,default=180);t.add_argument('--min-support',type=float,default=.75)
    a=p.parse_args();r=guide(a.source,a.spec,a.output,a.overlay) if a.cmd=='guide' else audit(a.source,a.spec,a.candidate,a.tolerance,a.threshold,a.min_support)
    print(json.dumps(r,indent=2,ensure_ascii=False));return 2 if r.get('pass') is False else 0

if __name__=='__main__':raise SystemExit(main())
