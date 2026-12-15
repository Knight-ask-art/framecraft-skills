#!/usr/bin/env python3
"""v0.5.3 compact, role-coupled delivery and local display evidence.
A manifest validates declared coverage, not semantic truth or physical illumination.
"""
import argparse, hashlib, json, math
from pathlib import Path
from light_color import read_json, LOCK_LABELS
from surface_transfer import compile_surface, role_pixels, finite
from reference_transfer import ident, string, source_content_hits


def compile_coupled(s,c,p,b,look,sbase=Path('.'),cbase=Path('.')):
    out=compile_surface(s,c,p,b,sbase,cbase)
    st=c['target_state']
    if not isinstance(look,dict) or set(look)!={'version','task_id','signature_id','blocks','anchors'} or look['version']!='0.5.3' or look['task_id']!=st['task_id'] or look['signature_id']!=s['signature_id']:
        raise ValueError('coupling manifest must bind the actual task and signature')
    if not isinstance(look['blocks'],list) or not isinstance(look['anchors'],list):raise ValueError('blocks and anchors must be lists')
    # Grade-only or video stays on the established path; never invent extra lights or drop temporal requirements.
    if out['prompt'] is None or st['medium']=='video':
        if look['blocks'] or look['anchors']:raise ValueError('grade/video uses existing full plan; extra compact blocks not permitted')
        out['coupling_status']='legacy_full_path';return out
    obs={o['id']:o for o in b['obligations']}; regs={r['id']:r for r in st['regions'] if r['evidence']!='unknown'}; lights={l['id']:l for l in st['lights'] if l['evidence']!='unknown'}
    covered=set(); rr=set(); ll=set(); ids=set(); lines=[]
    for item in look['blocks']:
        if not isinstance(item,dict) or set(item)!={'id','obligations','regions','lights','text'} or not ident(item['id']) or item['id'] in ids or not string(item['text']):raise ValueError('invalid compact block')
        ids.add(item['id'])
        for k,allowed in [('obligations',obs),('regions',regs),('lights',lights)]:
            v=item[k]
            if not isinstance(v,list) or len(set(v))!=len(v) or not all(isinstance(x,str) and x in allowed for x in v):raise ValueError('unknown or repeated block binding: '+k)
        for o in item['obligations']:
            if not set(obs[o]['receivers'])<=set(item['regions']):raise ValueError('block omits receiving region for '+o)
            # Bind lighting sources explicitly whenever they are known for this light/surface obligation.
            if obs[o]['axis'] in ('light','surface','medium'):
                needed={l for r in obs[o]['receivers'] for l in regs.get(r,{}).get('sources',[]) if l in lights}
                if not needed<=set(item['lights']):raise ValueError('block omits contributing source for '+o)
        covered.update(item['obligations']);rr.update(item['regions']);ll.update(item['lights']);lines.append(item['text'].strip())
    if covered!=set(obs) or rr!=set(regs) or ll!=set(lights):raise ValueError('compact manifest omits obligations, regions or known sources')
    # Each highlight carrier is a design declaration; visual/physical plausibility still needs review.
    anchor_ids=set()
    for a in look['anchors']:
        if not isinstance(a,dict) or set(a)!={'id','region','neighbor','light','carrier','mechanism','provenance','instruction','review'} or not ident(a['id']) or a['id'] in anchor_ids:raise ValueError('invalid highlight anchor')
        anchor_ids.add(a['id'])
        if c['scope']=='tone':raise ValueError('tone-only path cannot redesign a light-driven carrier')
        if a['region'] not in regs or a['neighbor'] not in regs or a['region']==a['neighbor'] or a['light'] not in lights or a['light'] not in regs[a['region']]['sources']:raise ValueError('anchor needs receiving surface, distinct neighbor and associated known source')
        if a['mechanism'] not in ('specular','diffuse','transmitted','emissive') or a['provenance'] not in ('existing','new_scene_design') or not all(string(a[k]) for k in ('carrier','instruction','review')):raise ValueError('declare material mechanism, carrier provenance and visual criterion')
        if a['provenance']=='new_scene_design' and (st['path'] not in ('generate','transfer') or any(r['role']=='source' for r in st['references'])):raise ValueError('new carrier only in authorized new-scene design, never protected edit')
        lines.append(a['instruction'].strip())
    parts=[st['scene'],f"{st['medium']}; {st['style']}. Focus: {st['focus']}",*lines]
    if st['changes']:parts.append('Allowed changes: '+', '.join(LOCK_LABELS[k] for k in st['changes']))
    if st['protected']:parts.append('Preserve: '+', '.join(LOCK_LABELS[k] for k in st['protected']))
    if out['input_references']:parts.append('Reference roles: '+'; '.join(r['role']+' '+r['id']+': '+r['use'] for r in out['input_references']))
    prompt='\n'.join(dict.fromkeys(parts));hits=source_content_hits(prompt,set(s['excluded_content'])-set(c['allowed_source_content']))
    if hits:raise ValueError('possible source content leakage: '+', '.join(hits))
    out['full_prompt_for_review']=out['prompt'];out['prompt']=prompt;out['detail']='coupled_v053';out['delivery_sha256']=hashlib.sha256(prompt.encode()).hexdigest();out['manifest_coverage']={'obligations':sorted(covered),'regions':sorted(rr),'lights':sorted(ll),'anchors':sorted(anchor_ids)};out['anchor_review']=look['anchors'];out['semantic_coverage']='review_required';out['visual_validation']='not_performed'
    return out


def local_audit(source,candidate,source_regions,candidate_regions,checks):
    """Case-specific local tone and color diagnostics, not irradiance or material inversion."""
    import numpy as np
    a,am=role_pixels(source,source_regions);b,bm=role_pixels(candidate,candidate_regions)
    if am['sha256']==bm['sha256']:raise ValueError('identical input images')
    def value(roles,c):
        r=roles.get(c['region']); q=roles.get(c['anchor']);kind=c['metric'];param=c['parameter']
        if r is None or len(r)<100:return None
        L=r[:,0];C=np.linalg.norm(r[:,1:],axis=1)
        if kind=='peak_gap':return float(np.percentile(L,param)-np.median(q[:,0])) if q is not None and len(q)>=100 else None
        if kind=='neutral_bright_share':return float(((L>=param[0])&(C<=param[1])).mean())
        if kind=='contrast_span':return float(np.percentile(L,param[1])-np.percentile(L,param[0]))
        if kind=='median_gap':return float(np.median(L)-np.median(q[:,0])) if q is not None and len(q)>=100 else None
        raise ValueError('unknown metric')
    if not isinstance(checks,list) or not checks:raise ValueError('nonempty checks required')
    ids=set();rows=[]
    for c in checks:
        if not isinstance(c,dict) or set(c)!={'id','metric','region','anchor','parameter','tolerance','critical','comparable','reason'} or not ident(c['id']) or c['id'] in ids or not string(c['region']) or not string(c['reason']) or not finite(c['tolerance']) or not 0<c['tolerance']<=1 or type(c['critical']) is not bool or type(c['comparable']) is not bool:raise ValueError('invalid check')
        ids.add(c['id']);k=c['metric'];v=c['parameter']
        if k in ('peak_gap','median_gap'):
            if not string(c['anchor']) or c['anchor']==c['region'] or not finite(v) or not (50<=v<=100 if k=='peak_gap' else v==0):raise ValueError('invalid gap metric')
        elif k in ('neutral_bright_share','contrast_span'):
            if c['anchor'] is not None or not isinstance(v,list) or len(v)!=2 or not all(finite(x) for x in v) or not (0<=v[0]<=1 and 0<=v[1]<=1 if k=='neutral_bright_share' else 0<=v[0]<v[1]<=100):raise ValueError('invalid local metric')
        else:raise ValueError('unknown metric')
        x=value(a,c);y=value(b,c);d=None if x is None or y is None or not c['comparable'] else y-x
        status='pending' if d is None else ('within_review_bounds' if abs(d)<=c['tolerance'] else 'outside_review_bounds')
        rows.append(dict(c,source_value=x,candidate_value=y,delta=d,status=status))
    return dict(status='diagnostic_only',source=am,candidate=bm,checks=rows,critical_alerts=[r['id'] for r in rows if r['critical'] and r['status']!='within_review_bounds'],limitations=['Manual role ROIs and display-referred OKLab only. Bright carrier area depends on framing and material; do not match mechanically.','Local percentile contrast is not true illumination, film grain, sharpness, or spatial-frequency analysis. Review visible transitions and depth-specific detail at matched display size.','No automatic visual approval; verify carrier identity, light ownership, spatial distribution and non-regression separately.'])


def main():
    ap=argparse.ArgumentParser(description=__doc__);sp=ap.add_subparsers(dest='cmd',required=True)
    cp=sp.add_parser('compile')
    for k in ('signature','contract','priority','brief','coupling'):cp.add_argument(k)
    au=sp.add_parser('audit');au.add_argument('source');au.add_argument('candidate');au.add_argument('--source-regions',required=True);au.add_argument('--candidate-regions',required=True);au.add_argument('--checks',required=True)
    a=ap.parse_args()
    try:
        if a.cmd=='compile':out=compile_coupled(*(read_json(getattr(a,k)) for k in ('signature','contract','priority','brief','coupling')),Path(a.signature).parent,Path(a.contract).parent)
        else:out=local_audit(a.source,a.candidate,a.source_regions,a.candidate_regions,read_json(a.checks))
        print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False));return 0
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as e:print(str(e),file=__import__('sys').stderr);return 1
if __name__=='__main__':raise SystemExit(main())
