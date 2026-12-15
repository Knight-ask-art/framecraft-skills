#!/usr/bin/env python3
"""Bounded, deterministic light-tone cleanup and exact outside-mask verification.
Never infer which lines are structure. Use only a manually inspected interior mask.
Requires Pillow and NumPy. All inputs remain immutable.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rgb(p):
    with Image.open(p) as im:
        im.load()
        if im.mode != 'RGB':
            raise ValueError('Require opaque RGB input; prepare a separate lossless copy first.')
        return np.asarray(im).copy()


def mask_array(p, shape):
    with Image.open(p) as im:
        if im.mode != 'L':
            raise ValueError('Mask must be an 8-bit grayscale PNG.')
        m = np.asarray(im).copy()
    if m.shape != shape or not np.all((m == 0) | (m == 255)):
        raise ValueError('Mask must be binary, same dimensions as source.')
    allowed = m == 255
    if not 0 < allowed.mean() <= .25:
        raise ValueError('Local mask must cover >0 and <=25% of the image. Split larger jobs.')
    return allowed


def luminance(a):
    return (a.astype(np.float64) @ np.array([.299,.587,.114])).round().astype(np.uint8)


def audit(base, candidate, mask):
    b, c = rgb(base), rgb(candidate)
    m = mask_array(mask, b.shape[:2])
    result = {'base_sha256':digest(base),'candidate_sha256':digest(candidate),'mask_sha256':digest(mask),
              'size':[b.shape[1], b.shape[0]],'mask_pixels':int(m.sum()),'mask_fraction':float(m.mean())}
    if b.shape != c.shape:
        return {**result,'pass':False,'reason':'dimensions-changed'}
    diff = np.any(b != c,axis=2)
    inside, outside = int((diff & m).sum()),int((diff & ~m).sum())
    bl, cl = luminance(b),luminance(c)
    dark = (bl <= 110) & m
    result.update({'inside_changed_pixels':inside,'outside_changed_pixels':outside,
                   'outside_changed_fraction':outside/int((~m).sum()),
                   'mask_mean_luma_before':float(bl[m].mean()),'mask_mean_luma_after':float(cl[m].mean()),
                   'dark_pixels_in_mask_before':int(dark.sum()),'dark_pixels_changed':int((dark & diff).sum()),
                   'pass':outside==0 and inside>0,
                   'reason':'outside-mask-changed' if outside else 'no-change' if not inside else 'bounded-change-only'})
    return result


def cleanup(base,mask,output,strength=.65,cutoff=150,feather=4):
    if not 0 < strength <= 1 or not 130 <= cutoff <= 230 or not 1 <= feather <= 12:
        raise ValueError('Invalid conservative cleanup settings.')
    out = Path(output)
    if out.exists() or out.suffix.lower() != '.png' or out.resolve() in {Path(base).resolve(),Path(mask).resolve()}:
        raise ValueError('Output must be a new PNG; never overwrite source or candidate.')
    b = rgb(base); m = mask_array(mask,b.shape[:2]); luma=luminance(b)
    # Feather strictly inside permission mask. Preserve darker strokes and their neighboring antialiasing.
    mimg = Image.fromarray(m.astype(np.uint8)*255)
    eroded = mimg.filter(ImageFilter.MinFilter(2*feather+1))
    blend = np.asarray(eroded.filter(ImageFilter.GaussianBlur(feather/2)),dtype=np.float64)/255
    protect = Image.fromarray((luma <= 110).astype(np.uint8)*255).filter(ImageFilter.MaxFilter(5))
    w = np.clip((luma.astype(float)-cutoff)/(235-cutoff),0,1) if cutoff<235 else (luma>=cutoff).astype(float)
    w=w*w*(3-2*w)
    blend *= w*strength*m*(np.asarray(protect)==0)
    c = np.rint(b.astype(float)+(255-b.astype(float))*blend[:,:,None]).astype(np.uint8)
    c[~m]=b[~m]
    out.parent.mkdir(parents=True,exist_ok=True)
    Image.fromarray(c,'RGB').save(out,format='PNG')
    receipt = audit(base,out,mask)
    if not receipt['pass'] or receipt['dark_pixels_changed']:
        raise ValueError('Cleanup failed safe pixel checks; do not promote: '+str(receipt))
    return {**receipt,'route':'deterministic-light-tone-cleanup','strength':strength,'cutoff':cutoff,'feather':feather,
            'note':'Pixel evidence only; inspect actual geometry and line utility; never treat this as structural repair.'}


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    for cmd in ('audit','cleanup'):
        s=sub.add_parser(cmd); s.add_argument('--base',required=True);s.add_argument('--mask',required=True)
        if cmd=='audit':s.add_argument('--candidate',required=True)
        else:
            s.add_argument('--output',required=True);s.add_argument('--strength',type=float,default=.65);s.add_argument('--cutoff',type=int,default=150);s.add_argument('--feather',type=int,default=4)
    a=p.parse_args()
    result=audit(a.base,a.candidate,a.mask) if a.cmd=='audit' else cleanup(a.base,a.mask,a.output,a.strength,a.cutoff,a.feather)
    print(json.dumps(result,indent=2))
    return 0 if result['pass'] else 2

if __name__=='__main__':
    raise SystemExit(main())
