#!/usr/bin/env python3
"""Export separated, source-bound evidence for a reconstruction experiment.
Photometric proposals are NOT semantic edges. A reviewed guide is approximate 2D
source registration, not recovered depth, a finished drawing or an acceptance.
"""
import argparse, hashlib, json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from source_trace import render

def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def export(source, spec, output):
    source, spec, output = map(Path, (source, spec, output))
    if output.exists():
        raise ValueError('Output directory must be new; do not overwrite evidence')
    with Image.open(source) as im:
        if im.mode not in ('RGB', 'L'):
            raise ValueError('Provide an opaque RGB or grayscale reference')
        a=np.asarray(im.convert('RGB'))
    h,w=a.shape[:2]
    manifest=json.loads(spec.read_text(encoding='utf-8'))
    if manifest.get('source_sha256')!=digest(source) or manifest.get('size')!=[w,h]:
        raise ValueError('Source identity or dimensions do not match reviewed specification')
    output.mkdir(parents=True)
    receipt=render(source,spec,output/'guide.png',svg=output/'guide.svg',overlay=output/'overlay.png')
    g=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
    raw=cv2.Canny(g,50,120)>0
    bands=[cv2.Canny(cv2.GaussianBlur(g,(0,0),sigma),24,60)>0 for sigma in (1.2,2.4,4.8)]
    kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7))
    votes=sum(cv2.dilate(b.astype('uint8'),kernel) for b in bands)
    persistent=bands[0] & (votes>=2)
    for name,edge in [('raw',raw),('persistent',persistent)]:
        Image.fromarray(255-255*edge.astype('uint8')).convert('RGB').save(output/f'{name}-proposals.png')
    record={'source_sha256':digest(source),'spec_sha256':digest(spec),'size':[w,h],
            'guide_receipt':receipt,'raw_edge_fraction':float(raw.mean()),
            'persistent_edge_fraction':float(persistent.mean()),
            'raw_and_persistent_role':'unreviewed photometric proposals; never auto-accept',
            'guide_role':'approximate reviewed 2D landmark guide; not 3D truth',
            'reconstruction_status':'not_executed','promotion_status':'not_eligible'}
    record['artifact_hashes']={p.name:digest(p) for p in sorted(output.iterdir()) if p.is_file()}
    (output/'receipt.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    return record

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True);p.add_argument('--spec',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    print(json.dumps(export(a.source,a.spec,a.output),indent=2))
