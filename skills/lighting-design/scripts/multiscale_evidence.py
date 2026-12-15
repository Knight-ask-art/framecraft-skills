#!/usr/bin/env python3
"""Multi-scale display evidence on independently reviewed corresponding regions.
No segmentation, irradiance estimation, film grain attribution or aesthetic scoring.
Requires numpy/Pillow and the original image_evidence module.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from image_evidence import load_image, load_regions, digest, linearize, oklab, roundf
from visual_engine import finite, ident, string, exact, fail
from light_color import read_json

METRICS={'median_L','p95_L','span_L','dark_share','mid_share','bright_share','neutral_bright_share','dark_chroma','mid_chroma','largest_bright_patch_share','fine_contrast','medium_contrast','coarse_contrast'}
TEXTURE={'fine_contrast','medium_contrast','coarse_contrast'}


def resample(a,size):
    return np.asarray(Image.fromarray(a.astype(np.float32),'F').resize(size,Image.Resampling.BOX),dtype=np.float64)


def box_sum(a,r):
    h,w=a.shape
    p=np.pad(a,((r,r),(r,r)),mode='constant')
    q=np.pad(p.cumsum(0,dtype=np.float64).cumsum(1,dtype=np.float64),((1,0),(1,0)),mode='constant')
    k=2*r+1
    return q[k:k+h,k:k+w]-q[:h,k:k+w]-q[k:k+h,:w]+q[:h,:w]


def largest_patch(m):
    # 4-connected footprint only; never interpret as semantic object or physical light beam.
    p=np.pad(m.astype(np.uint8),1); h,w=p.shape
    f=p.ravel(); largest=0
    for start in np.flatnonzero(f):
        if not f[start]: continue
        f[start]=0; q=[int(start)]; n=0
        while q:
            a=q.pop();n+=1
            for b in (a-1,a+1,a-w,a+w):
                if f[b]: f[b]=0;q.append(b)
        largest=max(n,largest)
    return largest


def band_contrast(L,mask,radii):
    v=mask.astype(float); smooth=[L]; support=[mask]
    for r in radii:
        n=box_sum(v,r); mean=np.divide(box_sum(L*v,r),n,out=np.zeros_like(L),where=n>0)
        smooth.append(mean);support.append(mask & (n>=.98*(2*r+1)**2))
    out={}
    for i,key in enumerate(('fine_contrast','medium_contrast','coarse_contrast')):
        valid=support[i]&support[i+1]; n=int(valid.sum())
        out[key]=roundf(np.percentile(np.abs(smooth[i]-smooth[i+1])[valid],75)) if n>=100 else None
        out[key+'_samples']=n
    return out


def role_metrics(lab,m,radii,texture_ok):
    n=int(m.sum());out={k:None for k in METRICS};out['samples']=n
    if n<100:return out
    L=lab[:,:,0];C=np.linalg.norm(lab[:,:,1:],axis=2);v=L[m];c=C[m]
    hi=v>=.8; dark=(v>=.2)&(v<.4); mid=(v>=.4)&(v<.6)
    out.update(median_L=roundf(np.median(v)),p95_L=roundf(np.percentile(v,95)),span_L=roundf(np.percentile(v,90)-np.percentile(v,10)),
        dark_share=roundf((v<.2).mean()),mid_share=roundf(mid.mean()),bright_share=roundf(hi.mean()),
        neutral_bright_share=roundf((hi&(c<.055)).mean()),
        dark_chroma=roundf(np.median(c[dark])) if dark.sum()>=100 else None,
        mid_chroma=roundf(np.median(c[mid])) if mid.sum()>=100 else None,
        largest_bright_patch_share=roundf(largest_patch(m&(L>=.8))/n))
    if texture_ok: out.update(band_contrast(L,m,radii))
    return out


def measure_frame(path,regions=None,long_edge=512):
    if type(long_edge) is not int or not 256<=long_edge<=1024: fail('analysis long edge 256-1024 required')
    rgb,alpha,meta=load_image(path); h,w=alpha.shape
    # Normalize the display scale without upsampling tiny files. Alpha-weighted linear RGB avoids hidden dark fringes.
    scale=min(1,long_edge/max(w,h)); size=(max(1,round(w*scale)),max(1,round(h*scale)))
    opaque=(alpha==255); weight=resample(opaque,size)
    valid=weight>=.99; linear=linearize(rgb.astype(np.float64)/255)
    resized=np.stack([np.divide(resample(linear[:,:,k]*opaque,size),weight,out=np.zeros_like(weight),where=weight>1e-8) for k in range(3)],axis=-1)
    lab=oklab(np.clip(resized,0,1)); radii=[max(1,round(long_edge*r/512)) for r in (2,8,24)]
    texture_ok=max(w,h)>=long_edge and min(size)>=2*radii[-1]+1
    result={'status':'display_evidence_only','image_sha256':digest(path),'source':meta,'analysis_size':list(size),'long_edge':long_edge,
            'radii_pixels':radii,'texture_sampling_supported':texture_ok,'roles':{},'selections':{}}
    result['roles']['__frame__']=role_metrics(lab,valid,radii,texture_ok)
    for name,m,selection in load_regions(regions,opaque.shape):
        if name=='__frame__': fail('reserved region name')
        rm=(resample(m&opaque,size)>=.99)&valid
        result['roles'][name]=role_metrics(lab,rm,radii,texture_ok);result['selections'][name]=selection
    result['limitations']=['All values are relative display OKLab, not scene exposure, irradiance, material albedo, absolute HDR, or recovered lighting.','Fine/medium/coarse contrast are 75th-percentile differences between masked local averages at fixed display scales. They include content and compression and do not measure lens MTF, film grain, or camera settings.','Small, mixed or noncomparable roles remain pending; no upscaling to invent fine detail. Four-connected bright patches are pixel footprints, not semantic light sources.','ROIs are reviewed per image; whole-frame metrics are descriptive, never required to match across distinct content.']
    return result


def validate_checks(checks):
    if not isinstance(checks,list) or not checks: fail('nonempty prespecified checks required')
    seen=set()
    for x in checks:
        exact(x,('id','region','metric','anchor','anchor_metric','tolerance','critical','comparable','reason'),'check')
        if not ident(x['id']) or x['id'] in seen or not string(x['region']) or x['metric'] not in METRICS or not finite(x['tolerance']) or not 0<x['tolerance']<=1 or type(x['critical']) is not bool or type(x['comparable']) is not bool or not string(x['reason']): fail('invalid or repeated check')
        seen.add(x['id'])
        if x['anchor'] is None:
            if x['anchor_metric'] is not None:fail('anchor metric without anchor')
        elif not string(x['anchor']) or x['anchor']==x['region'] or x['anchor_metric'] not in METRICS:fail('invalid paired metric')
        # Never permit arbitrary units across contrast and chroma in a pair. Only display L measures are commensurable with one another.
        if x['anchor'] is not None and x['anchor_metric']!=x['metric'] and not {x['anchor_metric'],x['metric']}<={'median_L','p95_L'}:fail('paired metrics must use comparable units')
        if x['critical'] and (x['region']=='__frame__' or x['anchor']=='__frame__'):fail('frame-wide distributions cannot be a critical cross-content role check')


def compare(source,candidate,checks):
    validate_checks(checks)
    if source['image_sha256']==candidate['image_sha256']: fail('identical source/candidate')
    if source['long_edge']!=candidate['long_edge'] or source['radii_pixels']!=candidate['radii_pixels']:fail('identical analysis scale required')
    def value(a,x):
        roles=a['roles']; v=roles.get(x['region'],{}).get(x['metric'])
        if x['anchor'] is not None:
            q=roles.get(x['anchor'],{}).get(x['anchor_metric']);v=None if v is None or q is None else v-q
        return v
    out=[]
    for x in checks:
        a,b=value(source,x),value(candidate,x)
        delta=None if not x['comparable'] or a is None or b is None else b-a
        status='pending' if delta is None else ('within_review_bounds' if abs(delta)<=x['tolerance'] else 'outside_review_bounds')
        out.append(dict(x,source_value=a,candidate_value=b,delta=None if delta is None else roundf(delta),status=status))
    return {'status':'diagnostic_only','source':source,'candidate':candidate,'checks':out,
            'critical_alerts':[x['id'] for x in out if x['critical'] and x['status']!='within_review_bounds'],
            'note':'Numerical diagnostics only. Inspect scene fidelity, protected content, anchor function, spatial coherence and normal-size appearance separately.'}


def history(candidate,baseline,drift):
    if candidate['source']!=baseline['source']:fail('freeze the same source measurement and selections')
    if candidate['candidate']['image_sha256']==baseline['candidate']['image_sha256']:fail('candidate is identical to baseline')
    fields=('id','region','metric','anchor','anchor_metric','tolerance','critical','comparable','reason')
    a,b=candidate['checks'],baseline['checks']
    if [{k:x[k] for k in fields} for x in a]!=[{k:x[k] for k in fields} for x in b]:fail('freeze checks before generation')
    needed={x['id'] for x in a if x['critical']}
    if not needed or not isinstance(drift,dict) or set(drift)!=needed or not all(finite(x) and 0<=x<=1 for x in drift.values()):fail('prespecified drift for every critical role metric required')
    rows=[]
    for x,y in zip(a,b):
        if not x['critical']:continue
        d0,d1=y['delta'],x['delta']; increase=None if d0 is None or d1 is None or x['status']=='pending' or y['status']=='pending' else abs(d1)-abs(d0)
        status='pending' if increase is None else ('regression' if increase>drift[x['id']] else 'no_measured_regression')
        rows.append({'id':x['id'],'distance_increase':None if increase is None else roundf(increase),'allowed_drift':drift[x['id']],'status':status})
    return {'status':'diagnostic_only','checks':rows,'alerts':[x['id'] for x in rows if x['status']!='no_measured_regression'],'note':'No weighted compensation; no promotion without separate actual visual review and tool evidence.'}


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('measure');q.add_argument('image');q.add_argument('--regions');q.add_argument('--long-edge',type=int,default=512)
    q=sub.add_parser('compare');q.add_argument('source');q.add_argument('candidate');q.add_argument('checks')
    q=sub.add_parser('audit');q.add_argument('source');q.add_argument('candidate');q.add_argument('checks');q.add_argument('--source-regions',required=True);q.add_argument('--candidate-regions',required=True);q.add_argument('--long-edge',type=int,default=512)
    q=sub.add_parser('history');q.add_argument('candidate');q.add_argument('baseline');q.add_argument('drift')
    a=p.parse_args()
    try:
        if a.cmd=='measure':out=measure_frame(a.image,a.regions,a.long_edge)
        elif a.cmd=='compare':out=compare(read_json(a.source),read_json(a.candidate),read_json(a.checks))
        elif a.cmd=='audit':out=compare(measure_frame(a.source,a.source_regions,a.long_edge),measure_frame(a.candidate,a.candidate_regions,a.long_edge),read_json(a.checks))
        else:out=history(read_json(a.candidate),read_json(a.baseline),read_json(a.drift))
        print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False));return 0
    except (OSError,ValueError,TypeError,KeyError,ImportError) as e:print(str(e),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
