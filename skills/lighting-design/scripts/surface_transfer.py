#!/usr/bin/env python3
"""v0.5.2 target-bound appearance obligations and selected-region display diagnostics.
No automatic segmentation, light reconstruction, image generation or visual approval.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from fidelity_transfer import priority_plan, validate_priority
from reference_transfer import ident, string, source_content_hits
from light_color import read_json

AXES = ('light','surface','value','color','medium','texture')
SCOPE_AXES = {'joint':set(AXES), 'lighting':{'light','surface','value','medium'}, 'tone':{'value','color','texture'}}


def compile_surface(s,c,p,brief,sbase=Path('.'),cbase=Path('.')):
    """Validate target obligations and retain the actual target-state compiler output."""
    errors=validate_priority(s,c,p,sbase,cbase)
    if errors: raise ValueError('; '.join(errors))
    if not isinstance(brief,dict) or set(brief)!={'version','signature_id','task_id','axes','obligations'} or brief['version']!='0.5.2' or brief['signature_id']!=s['signature_id'] or brief['task_id']!=c['target_state']['task_id']:
        raise ValueError('brief version/source/target binding mismatch')
    axes=brief['axes']; obligations=brief['obligations']
    if not isinstance(axes,dict) or set(axes)!=set(AXES) or not isinstance(obligations,list) or not obligations:
        raise ValueError('six explicit axis dispositions and nonempty obligations required')
    mappings={m['relation_id']:m for m in c['mappings'] if m['action']!='omit'}
    evidence={e['id']:e for e in s['evidence']}
    rels={r['id']:r for r in s['relations']}
    active=set(); ids=set(); covered=set(); lines=[]
    for axis,a in axes.items():
        if not isinstance(a,dict) or set(a)!={'status','reason'} or a['status'] not in ('apply','not_applicable','unknown') or not string(a['reason']):
            raise ValueError('invalid axis disposition: '+axis)
        if a['status']=='apply':
            if axis not in SCOPE_AXES[c['scope']]: raise ValueError('axis outside permitted scope: '+axis)
            active.add(axis)
    mandatory={'joint':{'light','surface','value','color'},'lighting':{'light','surface','value'},'tone':{'color'}}[c['scope']]
    if any(axes[k]['status']=='not_applicable' for k in mandatory): raise ValueError('required axis cannot be marked not applicable')
    for o in obligations:
        required={'id','axis','relation_id','evidence_ids','receivers','instruction','review','critical'}
        if not isinstance(o,dict) or set(o)!=required or not ident(o['id']) or o['id'] in ids or o['axis'] not in active or type(o['critical']) is not bool:
            raise ValueError('invalid obligation')
        ids.add(o['id']); covered.add(o['axis']); rid=o['relation_id']; m=mappings.get(rid)
        if not m or not isinstance(o['evidence_ids'],list) or not o['evidence_ids'] or not all(isinstance(e,str) and e in rels[rid]['evidence_ids'] and evidence[e]['status']!='unknown' for e in o['evidence_ids']):
            raise ValueError('obligation needs active mapped relation and actual linked evidence: '+o['id'])
        receivers=o['receivers']
        if not isinstance(receivers,list) or not receivers or not all(isinstance(z,str) and z in m['regions'] for z in receivers): raise ValueError('obligation lacks mapped receiving surface: '+o['id'])
        if not string(o['instruction']) or not string(o['review']): raise ValueError('instruction and visible review criterion required')
        if o['critical'] and rid not in p['critical_relations']: raise ValueError('critical obligation must be a priority relation')
        dims=set(m['dimensions']); ax=o['axis']
        if ax in ('light','medium') and not dims&{'light_field','shadow_geometry'}: raise ValueError('physical light/medium obligation must bind authorized light dimensions')
        if ax=='surface' and not dims&{'light_field','shadow_geometry','value'}: raise ValueError('surface illumination needs permitted light/value dimensions')
        if ax=='value' and 'value' not in dims: raise ValueError('value obligation lacks permission')
        if ax=='color' and 'color' not in dims: raise ValueError('color obligation lacks permission')
        if ax=='texture' and 'output' not in dims: raise ValueError('texture/output obligation lacks permission; hand off to photography or omit')
        lines.append((o['critical'],o['instruction'].strip()))
    if covered!=active: raise ValueError('each applied axis needs a mapped obligation')
    if not set(p['critical_relations'])<={o['relation_id'] for o in obligations if o['critical']}:
        raise ValueError('all critical relations need explicit visible obligations')
    out=priority_plan(s,c,p,sbase,cbase)
    text=list(dict.fromkeys(t for _,t in sorted(lines,key=lambda x:not x[0])))
    if out['prompt'] is None:
        out['grade_actions']=list(dict.fromkeys(text+out['grade_actions']))
        delivery='\n'.join(out['grade_actions'])
    else:
        # Priority requirements lead after the current target description, never a history of failures.
        orig=out['prompt'].splitlines()
        out['prompt']='\n'.join(dict.fromkeys(orig[:3]+text+orig[3:]))
        delivery=out['prompt']
    hits=source_content_hits(delivery,set(s['excluded_content'])-set(c['allowed_source_content']))
    if hits: raise ValueError('possible source content leakage: '+', '.join(hits))
    out['detail']='surface_bound_v052'; out['delivery_sha256']=hashlib.sha256(delivery.encode('utf-8')).hexdigest()
    out['obligation_ids']=[o['id'] for o in obligations]; out['review_criteria']=[{'id':o['id'],'axis':o['axis'],'critical':o['critical'],'review':o['review']} for o in obligations]
    out['pending_axes']=[a for a in AXES if axes[a]['status']=='unknown']; out['visual_validation']='not_performed'
    return out


def finite(x): return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)


def role_pixels(path,regions):
    import numpy as np
    from image_evidence import load_image, load_regions, linearize, oklab, digest
    rgb,alpha,meta=load_image(path); out={}; selections={}
    for rid,mask,selection in load_regions(regions,alpha.shape):
        v=rgb[mask & (alpha==255)]
        # Bounded deterministic sample; preserve area proportions, not interpolated pixels.
        if len(v)>200000: v=v[(np.arange(200000,dtype=np.int64)*len(v))//200000]
        out[rid]=oklab(linearize(v.astype('float64')/255)) if len(v) else np.empty((0,3))
        selections[rid]=selection
    return out,{'sha256':digest(path),'image':meta,'selections':selections}


def metric(roles,check):
    import numpy as np
    v=roles.get(check['region']); b=roles.get(check['anchor'])
    if v is None or len(v)<100: return None,0
    L=v[:,0]; C=np.linalg.norm(v[:,1:],axis=1); name=check['metric']; param=check['parameter']
    if name in ('coverage','local_peak'):
        if b is None or len(b)<100: return None,0
        med=float(np.median(b[:,0]))
        if name=='coverage': return float((L>=med+param).mean()),len(v)
        return float(np.percentile(L,95)-med),len(v)
    lo,hi=param
    take=(L>=lo)&(L<hi)
    if name=='band_hue': take &= C>=.025
    n=int(take.sum())
    if n<100:return None,n
    if name=='band_chroma':return float(np.median(C[take])),n
    # Weighted circular mean: hue is undefined at low chroma or a dispersed hue mixture.
    a=v[take,1]; b=v[take,2]; norm=C[take].sum(); x=float(a.sum());y=float(b.sum())
    if norm<=0 or math.hypot(x,y)/norm<.5:return None,n
    return math.degrees(math.atan2(y,x))%360,n


def audit(source,candidate,source_regions,candidate_regions,checks):
    """Compare coverage, local highlight separation, and band-limited color on selected roles."""
    a,am=role_pixels(source,source_regions); b,bm=role_pixels(candidate,candidate_regions)
    if am['sha256']==bm['sha256']: raise ValueError('identical source/candidate')
    if not isinstance(checks,list) or not checks: raise ValueError('nonempty checks required')
    seen=set(); results=[]
    for c in checks:
        req={'id','metric','region','anchor','parameter','tolerance','critical','comparable','reason'}
        if not isinstance(c,dict) or set(c)!=req or not ident(c['id']) or c['id'] in seen or not string(c['region']) or not string(c['reason']) or type(c['critical']) is not bool or type(c['comparable']) is not bool: raise ValueError('invalid check definition')
        seen.add(c['id']); name=c['metric']; param=c['parameter']; tol=c['tolerance']
        if name not in ('coverage','local_peak','band_chroma','band_hue') or not finite(tol) or not 0<tol<=(180 if name=='band_hue' else 1): raise ValueError('invalid metric/tolerance')
        if name in ('coverage','local_peak'):
            if not string(c['anchor']) or c['anchor']==c['region'] or not finite(param) or not 0<=param<=1 or (name=='local_peak' and param!=0): raise ValueError('relative metric requires distinct anchor and valid offset; local_peak offset must be zero')
        elif c['anchor'] is not None or not isinstance(param,list) or len(param)!=2 or not all(finite(x) for x in param) or not 0<=param[0]<param[1]<=1.00001: raise ValueError('band metric requires L interval and no anchor')
        x,n=metric(a,c);y,m=metric(b,c); delta=None
        if not c['comparable'] or x is None or y is None: status='pending_noncomparable_or_missing'
        else:
            delta=(y-x+180)%360-180 if name=='band_hue' else y-x
            status='within_review_bounds' if abs(delta)<=tol else ('outside_review_bounds' if name=='band_hue' else ('below_reference_band' if delta<0 else 'above_reference_band'))
        results.append(dict(c,source_value=x,candidate_value=y,source_samples=n,candidate_samples=m,delta=delta,status=status))
    return {'status':'diagnostic_only','source':am,'candidate':bm,'checks':results,'critical_alerts':[r['id'] for r in results if r['critical'] and r['status']!='within_review_bounds'],'limitations':['Role ROIs are manually selected and must cover comparable receiving surfaces, not only bright edges.','Coverage uses an image-local dark anchor and reviewer-selected OKLab L offset, not measured irradiance or surface area in 3D.','Local peak is p95 minus adjacent-region median, not optical specular intensity or edge sharpness.','Band color describes display pixels at comparable L; hue requires coherent chromatic samples. Thresholds are per case, not universal.','Visual position, material equivalence, texture, actual tool compliance and non-regression need independent visual review.']}


def delivery_check(plan, actual_text):
    """Compare a tool-exposed submitted text with the compiled text; no provenance attestation."""
    if plan.get('detail') not in ('surface_bound_v052','coupled_v053') or not isinstance(actual_text,str):raise ValueError('compiled surface/coupled plan and text required')
    expected=plan.get('prompt')
    if expected is None:expected='\n'.join(plan.get('grade_actions',[]))
    if not string(expected):raise ValueError('plan has no delivery content')
    h=hashlib.sha256(expected.encode('utf-8')).hexdigest()
    if h!=plan.get('delivery_sha256'):raise ValueError('plan delivery hash mismatch')
    actual=hashlib.sha256(actual_text.encode('utf-8')).hexdigest()
    return {'status':'text_matches' if h==actual else 'text_mismatch','expected_sha256':h,'actual_sha256':actual,'note':'Only compares supplied text. Require real tool input evidence; copied plans or reconstructed text do not establish execution.'}


def history_check(candidate_audit,baseline_audit,allowed_drift):
    """Diagnostic per-role distance to reference, compared with the same case's prior best.
    No weighted compensation and no image promotion.
    """
    if candidate_audit['source']!=baseline_audit['source']:raise ValueError('reference and source selections must be identical')
    a=candidate_audit['checks']; b=baseline_audit['checks']; fields=('id','metric','region','anchor','parameter','tolerance','critical','comparable','reason')
    if [{k:r[k] for k in fields} for r in a]!=[{k:r[k] for k in fields} for r in b]:raise ValueError('fixed identical checks required')
    critical={r['id'] for r in a if r['critical']}
    if not critical or not isinstance(allowed_drift,dict) or set(allowed_drift)!=critical or not all(finite(x) and x>=0 for x in allowed_drift.values()):raise ValueError('declare nonnegative per-critical-metric drift bounds before new generation')
    results=[]
    for x,y in zip(a,b):
        if not x['critical']:continue
        d0,d1=y['delta'],x['delta']; pending=any(r['status'].startswith('pending') for r in (x,y)) or d0 is None or d1 is None
        increase=None if pending else abs(d1)-abs(d0)
        status='pending' if pending else ('regression' if increase>allowed_drift[x['id']] else 'no_measured_regression')
        results.append({'id':x['id'],'baseline_distance':None if d0 is None else abs(d0),'candidate_distance':None if d1 is None else abs(d1),'distance_increase':increase,'allowed_drift':allowed_drift[x['id']],'status':status})
    return {'status':'diagnostic_only','checks':results,'alerts':[r['id'] for r in results if r['status']!='no_measured_regression'],'note':'Numerical role evidence only; inspect actual protected content and overall reference fidelity before promotion.'}


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    c=sub.add_parser('compile')
    for k in ('signature','contract','priority','brief'):c.add_argument(k)
    a=sub.add_parser('audit');a.add_argument('source');a.add_argument('candidate')
    for k in ('source-regions','candidate-regions','checks'):a.add_argument('--'+k,required=True)
    d=sub.add_parser('delivery-check');d.add_argument('plan');d.add_argument('actual_text')
    h=sub.add_parser('history');h.add_argument('candidate_audit');h.add_argument('baseline_audit');h.add_argument('allowed_drift')
    args=p.parse_args()
    try:
        if args.cmd=='compile':
            out=compile_surface(*(read_json(getattr(args,k)) for k in ('signature','contract','priority','brief')),Path(args.signature).parent,Path(args.contract).parent)
        elif args.cmd=='audit':out=audit(args.source,args.candidate,args.source_regions,args.candidate_regions,read_json(args.checks))
        elif args.cmd=='delivery-check':out=delivery_check(read_json(args.plan),Path(args.actual_text).read_text(encoding='utf-8'))
        else:out=history_check(read_json(args.candidate_audit),read_json(args.baseline_audit),read_json(args.allowed_drift))
        print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False));return 0
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as e:print(str(e),file=__import__('sys').stderr);return 1

if __name__=='__main__':raise SystemExit(main())
