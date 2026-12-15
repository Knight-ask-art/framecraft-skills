#!/usr/bin/env python3
"""Propose isolated ink marks for explicit semantic review, then erase only reviewed marks.
A connected component is a geometric proposal, not proof of redundant detail.
Requires OpenCV, Pillow and NumPy. Do not apply to photographs or full-frame backgrounds.
"""
import argparse, json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw
from local_repair import rgb, digest, luminance, audit


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_json(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def region_mask(size, regions):
    w,h=size
    m=Image.new('L',(w,h)); d=ImageDraw.Draw(m)
    require(isinstance(regions,list) and 1<=len(regions)<=12,'Require 1-12 reviewed regions')
    for b in regions:
        require(isinstance(b,list) and len(b)==4 and all(type(v) is int for v in b),'Region must be native xyxy')
        x0,y0,x1,y1=b
        require(0<=x0<x1<=w and 0<=y0<y1<=h,'Region out of bounds')
        d.rectangle((x0,y0,x1-1,y1-1),fill=255)
    a=np.asarray(m)>0
    require(0<a.mean()<=.25,'Review at most 25 percent of the image per repair')
    return a


def components(gray, threshold):
    # 8-neighbor connectivity at a reviewed ink threshold; labels are deterministic for this image.
    return cv2.connectedComponentsWithStats((gray<=threshold).astype(np.uint8), connectivity=8, ltype=cv2.CV_32S)


def propose(base, regions, threshold=205, min_area=3, max_area=220, radius=2, support_threshold=235, max_support_area=450, max_extent=42):
    require(type(threshold) is int and 100<=threshold<=235,'Ink threshold outside range')
    require(type(min_area) is int and type(max_area) is int and 2<=min_area<=max_area<=1000,'Invalid component area range')
    require(type(radius) is int and 1<=radius<=4,'Radius must be 1-4 px')
    require(type(support_threshold) is int and threshold<=support_threshold<=248,'Support threshold must include core threshold')
    require(type(max_support_area) is int and max_area<=max_support_area<=2000,'Invalid support area bound')
    require(type(max_extent) is int and 4<=max_extent<=100,'Invalid extent bound')
    b=rgb(base); h,w=b.shape[:2]; gray=luminance(b); m=region_mask((w,h),regions)
    n,labels,stats,_=components(gray,threshold)
    ns,sl,ss,_=components(gray,support_threshold)
    # Bound proposals to the reviewed region and a clearance ring around other ink.
    kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*radius+1,2*radius+1))
    candidates=[]
    for i in range(1,n):
        x,y,bw,bh,area=map(int,stats[i]);
        if not (min_area<=area<=max_area and max(bw,bh)>=4):continue
        core_local=labels[y:y+bh,x:x+bw]==i
        support_ids=np.unique(sl[y:y+bh,x:x+bw][core_local]); support_ids=support_ids[support_ids!=0]
        if len(support_ids)!=1:continue
        sid=int(support_ids[0]); sx,sy,sw,sh,sa=map(int,ss[sid])
        # A light continuation into another core or a long/large support stroke is not isolated.
        if sa>max_support_area or max(sw,sh)>max_extent:continue
        x0,y0,x1,y1=max(0,sx-radius),max(0,sy-radius),min(w,sx+sw+radius),min(h,sy+sh+radius)
        ll=labels[y0:y1,x0:x1]; local_support=sl[y0:y1,x0:x1]==sid
        if np.any(local_support & (ll!=0) & (ll!=i)):continue
        support=cv2.dilate(local_support.astype(np.uint8),kernel)>0
        if not np.all(m[y0:y1,x0:x1][support]):continue
        if np.any(support & (sl[y0:y1,x0:x1]!=0) & ~local_support):continue
        if np.any(support & (ll!=0) & (ll!=i)):continue
        candidates.append({'id':i,'box':[x,y,x+bw,y+bh],'support_id':sid,'support_box':[sx,sy,sx+sw,sy+sh],'support_area':sa,'area':area,'extent':max(bw,bh),'mean_ink':round(float(gray[y:y+bh,x:x+bw][core_local].mean()),2)})
    return {'schema':2,'base_sha256':digest(base),'size':[w,h],'regions':regions,'threshold':threshold,'min_area':min_area,'max_area':max_area,'radius':radius,'support_threshold':support_threshold,'max_support_area':max_support_area,'max_extent':max_extent,'candidates':candidates,'note':'Unreviewed isolated ink proposals; do not assume they are unnecessary.'}


def overlay(base,spec,out):
    im=Image.open(base).convert('RGB'); require(spec['base_sha256']==digest(base),'Wrong proposal source')
    # Native-coordinate evidence crop at 3x with IDs; no annotations enter any generation input.
    for j,box in enumerate(spec['regions']):
        x0,y0,x1,y1=box; scale=3
        crop=im.crop(box).resize(((x1-x0)*scale,(y1-y0)*scale));d=ImageDraw.Draw(crop)
        for c in spec['candidates']:
            x,y,xx,yy=c['support_box'];
            if not (x0<=x<xx<=x1 and y0<=y<yy<=y1):continue
            p=((x-x0)*scale,(y-y0)*scale,(xx-x0)*scale,(yy-y0)*scale)
            d.rectangle(p,outline=(220,20,20),width=2);d.text((p[2]+2,max(0,p[1]-9)),str(c['id']),fill=(160,0,0),stroke_width=1,stroke_fill='white')
        crop.save(Path(out)/f'proposal-{j+1}.png')


def apply(base, proposal_path, selection_path, out, mask_out, protect_out):
    p=load_json(proposal_path); r=load_json(selection_path)
    require(r.get('schema')==1 and r.get('proposal_sha256')==digest(proposal_path) and r.get('base_sha256')==digest(base),'Selection is not bound to exact proposal and base')
    require(p.get('schema')==2,'Require dual-threshold proposal schema 2')
    expected=propose(base,p['regions'],p['threshold'],p['min_area'],p['max_area'],p['radius'],p['support_threshold'],p['max_support_area'],p['max_extent']); require(p==expected,'Proposal has changed or is stale')
    marks=r.get('selected'); require(isinstance(marks,list) and 1<=len(marks)<=100,'Require explicit reviewed stroke selection')
    ids=set(); valid={c['id'] for c in p['candidates']}
    for mark in marks:
        require(type(mark.get('id')) is int and mark['id'] in valid and mark['id'] not in ids,'Unknown or duplicate selected component')
        require(mark.get('decision')=='erase' and isinstance(mark.get('evidence'),str) and mark['evidence'].strip(),'Require semantic erase decision and evidence')
        ids.add(mark['id'])
    strength=r.get('strength',1.0); require(type(strength) in (int,float) and .25<=strength<=1,'Invalid strength')
    b=rgb(base); gray=luminance(b); h,w=gray.shape; _,labels,_,_=components(gray,p['threshold']); permitted=region_mask((w,h),p['regions'])
    _,sl,_,_=components(gray,p['support_threshold'])
    sids={c['support_id'] for c in p['candidates'] if c['id'] in ids}
    selected=np.isin(sl,list(sids)); other=(sl!=0)&~selected
    radius=p['radius']; kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*radius+1,2*radius+1))
    support=cv2.dilate(selected.astype(np.uint8),kernel)>0
    # Protect every non-selected light-support stroke and its antialias neighborhood.
    protect=cv2.dilate(other.astype(np.uint8),np.ones((3,3),np.uint8))>0
    require(not np.any(support&~permitted),'Selected stroke support leaves permission mask')
    require(not np.any(selected&protect),'Selected core overlaps another protected stroke')
    # Full erase at selected core, smooth falloff in selected immediate neighborhood.
    distance=cv2.distanceTransform((~selected).astype(np.uint8),cv2.DIST_L2,5)
    alpha=np.clip(1-distance/(radius+1),0,1)*strength; alpha[selected]=strength
    alpha*=support&permitted&~protect
    c=np.rint(b.astype(float)+(255-b.astype(float))*alpha[:,:,None]).astype(np.uint8)
    changed=np.any(b!=c,axis=2)
    require(changed.any() and not np.any(changed&~permitted) and not np.any(changed&protect),'No change or protection failure')
    require(np.any(protect&permitted),'Need meaningful protected ink within reviewed regions')
    paths=[Path(x) for x in (out,mask_out,protect_out)]
    require(len(set(q.resolve() for q in paths))==3 and all(q.suffix.lower()=='.png' and not q.exists() for q in paths),'Outputs must be distinct new PNGs')
    Image.fromarray(c,'RGB').save(out);Image.fromarray(permitted.astype(np.uint8)*255).save(mask_out);Image.fromarray(protect.astype(np.uint8)*255).save(protect_out)
    result=audit(base,out,mask_out)
    return {**result,'proposal_sha256':digest(proposal_path),'selection_sha256':digest(selection_path),'protect_sha256':digest(protect_out),'protected_anchor_changed_pixels':int((changed&protect).sum()),'selected_ids':sorted(ids),'selected_ink_pixels':int(selected.sum()),'strength':strength,'note':'Reviewed isolated-stroke attenuation only. Visual geometry and realism review still required.'}


def main():
    a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('propose');q.add_argument('--base',required=True);q.add_argument('--regions',required=True);q.add_argument('--out',required=True);q.add_argument('--overlay-dir');q.add_argument('--threshold',type=int,default=205);q.add_argument('--radius',type=int,default=2);q.add_argument('--max-area',type=int,default=220);q.add_argument('--support-threshold',type=int,default=235);q.add_argument('--max-extent',type=int,default=42)
    q=sub.add_parser('apply');
    for k in ('base','proposal','selection','out','mask','protect'):q.add_argument('--'+k,required=True)
    args=a.parse_args()
    if args.cmd=='propose':
        require(not Path(args.out).exists(),'Proposal output must be new');p=propose(args.base,load_json(args.regions),threshold=args.threshold,radius=args.radius,max_area=args.max_area,support_threshold=args.support_threshold,max_extent=args.max_extent);Path(args.out).write_text(json.dumps(p,indent=2));
        if args.overlay_dir:Path(args.overlay_dir).mkdir(parents=True,exist_ok=True);overlay(args.base,p,args.overlay_dir)
        print(json.dumps({'candidates':len(p['candidates']),'out':args.out}))
    else:print(json.dumps(apply(args.base,args.proposal,args.selection,args.out,args.mask,args.protect),indent=2))

if __name__=='__main__':main()
