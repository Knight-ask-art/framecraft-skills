#!/usr/bin/env python3
"""Compose an explicitly registered local patch, with immutable anchors and context.
This is a deterministic QA/compositing utility, not a generative structural editor.
"""
import argparse, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from local_repair import digest, rgb, mask_array, audit


def require(ok,msg):
    if not ok: raise ValueError(msg)


def png_rgb(path):
    with Image.open(path) as im:
        require(im.format=='PNG' and im.mode=='RGB' and not im.is_animated,'Require a single opaque RGB PNG')
        require(im.getexif().get(274,1)==1,'Noncanonical orientation')
    return rgb(path)


def binary(path,shape):
    with Image.open(path) as im:
        require(im.format=='PNG' and im.mode=='L' and not im.is_animated,'Require single grayscale PNG mask');a=np.asarray(im).copy()
    require(a.shape==shape and np.all((a==0)|(a==255)),'Mask must be binary and source-sized')
    return a==255


def compose(base,patch,mask,protect,contract,output):
    b=png_rgb(base);p=png_rgb(patch);h,w=b.shape[:2];m=mask_array(mask,(h,w));pinned=binary(protect,(h,w))
    q=json.loads(Path(contract).read_text(encoding='utf-8')); require(q.get('schema')==1,'Wrong patch contract schema')
    for k,path in [('base',base),('patch',patch),('permission',mask),('protect',protect)]:require(q.get(k+'_sha256')==digest(path),'Stale or mismatched '+k+' hash')
    rect=q.get('rect'); require(isinstance(rect,list) and len(rect)==4 and all(type(v)is int for v in rect),'Invalid crop bounds');x0,y0,x1,y1=rect
    require(0<=x0<x1<=w and 0<=y0<y1<=h and p.shape[:2]==(y1-y0,x1-x0),'Patch must match exact native crop')
    require(np.any(pinned) and np.any(pinned&m) and not np.any(m&~np.pad(np.ones((y1-y0,x1-x0),bool),((y0,h-y1),(x0,w-x1)))),'Require in-mask protected anchors and permission contained in crop')
    crop=b[y0:y1,x0:x1]; mc=m[y0:y1,x0:x1]; pc=pinned[y0:y1,x0:x1]; edit=mc&~pc
    # Lock a 2px seam inside permission perimeter, in addition to all context and protected anchor pixels.
    eroded=np.asarray(Image.fromarray(mc.astype(np.uint8)*255).filter(ImageFilter.MinFilter(5)))==255
    # The filter replicates at crop edges; require an explicit intact 2px crop border.
    require(not mc[:2].any() and not mc[-2:].any() and not mc[:,:2].any() and not mc[:,-2:].any(),'Require two-pixel unedited crop margin')
    edit &= eroded; require(edit.any(),'No editable interior')
    changed=np.any(crop!=p,axis=2);outside=int((changed&~edit).sum()); require(outside==0,'Patch changed locked context, seam or structural anchor pixels')
    require((changed&edit).any(),'Patch has no meaningful pixel change')
    out=Path(output); require(not out.exists() and out.suffix.lower()=='.png','Output must be a new PNG')
    c=b.copy();c[y0:y1,x0:x1][edit]=p[edit]; Image.fromarray(c,'RGB').save(out)
    r=audit(base,out,mask); require(r['pass'] and not np.any(np.any(c!=b,axis=2)&pinned),'Composite violates protection')
    return {**r,'route':'registered-patch','patch_sha256':digest(patch),'protect_sha256':digest(protect),'contract_sha256':digest(contract),'crop':rect,'protected_anchor_changed_pixels':0,'context_or_seam_changed_pixels':outside,'note':'Only exact registration and pixel protection verified. Inspect in-mask geometry and overall realism before promotion.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('base','patch','mask','protect','contract','output'):p.add_argument('--'+k,required=True)
    a=p.parse_args();print(json.dumps(compose(a.base,a.patch,a.mask,a.protect,a.contract,a.output),indent=2));return 0

if __name__=='__main__':raise SystemExit(main())
