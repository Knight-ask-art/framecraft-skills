#!/usr/bin/env python3
"""Optional authored target-space OKLCH display-color guide, not a LUT or relighting model.
Uses the existing visible-region and value guide. Only for new, explicitly colored still scenes.
"""
import argparse
import json
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from visual_engine import validate_graph, graph_hash, export_guide, file_hash, exact, finite, fail
from image_evidence import linearize
from light_color import read_json


def linear_rgb(L,a,b):
    l=(L+0.3963377774*a+0.2158037573*b)**3
    m=(L-0.1055613458*a-0.0638541728*b)**3
    s=(L-0.0894841775*a-1.2914855480*b)**3
    return np.stack([4.0767416621*l-3.3077115913*m+0.2309699292*s,
                    -1.2684380046*l+2.6097574011*m-0.3413193965*s,
                    -0.0041960863*l-0.7034186147*m+1.7076147010*s],axis=-1)


def map_color(L,C,h):
    """Reduce chroma at fixed L/h by binary search into display sRGB gamut."""
    hr=math.radians(h); a,b=math.cos(hr),math.sin(hr)
    lo=np.zeros_like(L); hi=np.full_like(L,C)
    for _ in range(19):
        mid=(lo+hi)*.5; rgb=linear_rgb(L,mid*a,mid*b)
        good=np.all((rgb>=-1e-7)&(rgb<=1+1e-7),axis=-1)
        lo=np.where(good,mid,lo);hi=np.where(good,hi,mid)
    rgb=np.clip(linear_rgb(L,lo*a,lo*b),0,1)
    enc=np.where(rgb<=.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055)
    return np.rint(enc*255).astype(np.uint8),lo


def validate_profile(g,p,base):
    validate_graph(g,base)
    exact(p,('version','graph_sha256','color_intent','regions'),'color guide profile')
    if p['version']!='0.7' or p['graph_sha256']!=graph_hash(g): fail('color profile must bind current graph')
    if p['color_intent']!='explicitly_authorized_color':fail('explicit color authorization required')
    st=g['state']
    if not g['guide'] or st['medium']=='video' or 'color' in st['protected'] or st['path'] not in ('generate','transfer') or any(r['role']=='source' for r in st['references']):fail('guide only supports authorized colored new still targets, not color-locked media, grade, video or source edits')
    if g['transfer'] and g['transfer']['contract']['scope']=='lighting': fail('lighting-only migration cannot introduce a color guide')
    roles={x['region'] for x in g['guide']['layers']}
    if not isinstance(p['regions'],dict) or not p['regions'] or not set(p['regions'])<=roles:fail('profile must name actual guide roles')
    for k,v in p['regions'].items():
        exact(v,('chroma','hue_degrees','reason'),k)
        if not finite(v['chroma']) or not 0<=v['chroma']<=.4 or not finite(v['hue_degrees']) or not 0<=v['hue_degrees']<360 or not isinstance(v['reason'],str) or not v['reason'].strip():fail('bounded authored OKLCH chroma/hue and purpose required')


def export(g,p,outdir,base=Path('.')):
    validate_profile(g,p,base)
    out=Path(outdir); manifest=export_guide(g,out,base)
    # Inherit the neutral encoded display L guide, including its 8-bit quantization.
    rgba=np.asarray(Image.open(out/'value-guide.png').convert('RGBA'))
    L=np.cbrt(linearize(rgba[:,:,0].astype(float)/255))
    color=np.zeros_like(rgba); rows=[]
    for entry in manifest['regions']:
        k=entry['role']
        if k not in p['regions']:continue
        mask=np.asarray(Image.open(out/entry['path']).convert('L'))>127
        vals=p['regions'][k]; rgb,actual=map_color(L[mask],vals['chroma'],vals['hue_degrees'])
        color[mask,:3]=rgb;color[mask,3]=255
        rows.append({'role':k,'requested':vals,'realized_median_chroma':float(np.median(actual)),
                     'compressed_fraction':float(np.mean(actual<vals['chroma']-.0001))})
    Image.fromarray(color,'RGBA').save(out/'color-guide.png')
    result={'status':'authored_display_color_guide_not_executed','graph_sha256':graph_hash(g),
        'value_manifest_sha256':file_hash(out/'manifest.json'),'profile':p,
        'color_guide':{'path':'color-guide.png','sha256':file_hash(out/'color-guide.png')},
        'colored_fraction':float((color[:,:,3]>0).mean()),'regions':rows,
        'limitations':['Explicit target display-color design at the existing 8-bit guide L, not a source palette extractor, measured light, recovered albedo, calibrated grade or physical relighting map.', 'Partial palette areas remain transparent. Chroma compression preserves approximate hue and L before 8-bit quantization. Do not use as depth/normal input or automatically attach to a model. Confirm the actual tool accepts this control and record its binding.']}
    (out/'color-manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    return result


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('graph',type=Path);ap.add_argument('profile',type=Path);ap.add_argument('outdir',type=Path);a=ap.parse_args()
    try: print(json.dumps(export(read_json(a.graph),read_json(a.profile),a.outdir,a.graph.parent),ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,KeyError,TypeError,OSError,ImportError) as e: print(str(e),file=sys.stderr);return 1
    return 0
if __name__=='__main__':raise SystemExit(main())
