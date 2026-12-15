#!/usr/bin/env python3
"""Bind a native-coordinate finish review to an exact image. Metrics are descriptive only."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops, ImageFilter


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(path, spec):
    with Image.open(path) as src:
        if src.mode != 'RGB':
            raise ValueError('Use the exact opaque RGB output for review.')
        im = src.copy()
    if not isinstance(spec, dict) or spec.get('schema') != 1 or spec.get('image_sha256') != sha(path) or spec.get('size') != list(im.size):
        raise ValueError('Finish review is not bound to the exact output and dimensions.')
    regions = spec.get('regions')
    if not isinstance(regions, list) or not 3 <= len(regions) <= 12:
        raise ValueError('Review 3-12 distinct native-coordinate regions.')
    ids, boxes = set(), set()
    for r in regions:
        if not isinstance(r, dict) or not isinstance(r.get('id'), str) or not r['id'].strip() or r['id'] in ids or not isinstance(r.get('surface'), str) or not r['surface'].strip():
            raise ValueError('Each region requires a unique ID and surface.')
        ids.add(r['id']); b = r.get('box')
        if not isinstance(b,list) or len(b)!=4 or any(type(x) is not int for x in b) or not (0<=b[0]<b[2]<=im.width and 0<=b[1]<b[3]<=im.height) or b[2]-b[0]<16 or b[3]-b[1]<16 or tuple(b) in boxes:
            raise ValueError('Invalid or duplicate region bounds.')
        boxes.add(tuple(b))
        if r.get('status') not in ('pass','fail','uncertain') or not isinstance(r.get('evidence'),str) or not r['evidence'].strip():
            raise ValueError('Explicit visual verdict and evidence are required.')
    return im, regions


def review(path, spec):
    im, regions = validate(path,spec)
    results=[]
    for r in regions:
        gray=im.crop(tuple(r['box'])).convert('L')
        n=gray.width*gray.height; h=gray.histogram()
        dark=gray.point(lambda x:255 if x<=48 else 0)
        thick=dark.filter(ImageFilter.MinFilter(5)).histogram()[255]
        results.append({**r,'near_white_pct':round(100*sum(h[250:])/n,3),'dark_pct':round(100*sum(h[:49])/n,3),'dark_core_pct':round(100*thick/n,3)})
    status='fail' if any(r['status']=='fail' for r in regions) else 'unverified' if any(r['status']=='uncertain' for r in regions) else 'pass'
    return {'schema':1,'image_sha256':sha(path),'size':list(im.size),'status':status,'regions':results,'note':'Regional human/vision review attestations, not automatic identification of shadows or quality. Metrics cannot override a fail or uncertain verdict.'}


def sheet(path,spec,out):
    im,regions=validate(path,spec)
    # Full shot plus native-size crops; never rescale the crops.
    thumb=im.copy(); thumb.thumbnail((960,640));
    scale=thumb.width/im.width; sy=thumb.height/im.height
    d=ImageDraw.Draw(thumb)
    for i,r in enumerate(regions,1):
        b=r['box']; box=(round(b[0]*scale),round(b[1]*sy),round(b[2]*scale),round(b[3]*sy)); d.rectangle(box,outline=(180,45,35),width=2); d.text((box[0]+4,box[1]+4),str(i),fill=(180,45,35),stroke_width=1,stroke_fill='white')
    crops=[im.crop(tuple(r['box'])) for r in regions]
    width=max(thumb.width,max(c.width for c in crops))+24
    height=thumb.height+sum(c.height+38 for c in crops)+45
    canvas=Image.new('RGB',(width,height),'white'); canvas.paste(thumb,(12,20)); draw=ImageDraw.Draw(canvas); y=thumb.height+34
    for i,(r,c) in enumerate(zip(regions,crops),1):
        draw.text((12,y),f"{i}. {r['id']} | {r['status']} | native crop",fill='black'); canvas.paste(c,(12,y+16)); y+=c.height+38
    canvas.save(out)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('image',type=Path); p.add_argument('spec',type=Path); p.add_argument('--sheet',type=Path); args=p.parse_args(); spec=json.loads(args.spec.read_text())
    result=review(args.image,spec)
    if args.sheet:
        if args.sheet.exists() or args.sheet.resolve()==args.image.resolve(): raise ValueError('Write a new evidence sheet, never overwrite the input.')
        sheet(args.image,spec,args.sheet)
    print(json.dumps(result,indent=2,ensure_ascii=False))

if __name__=='__main__': main()
