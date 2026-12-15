#!/usr/bin/env python3
"""v0.5 transfer priority, target-bound compilation and paired display-image diagnostics.
No automatic segmentation, inverse lighting estimation or aesthetic approval.
"""
import argparse
import json
import math
from pathlib import Path
from reference_transfer import (validate_contract, compile_transfer, transfer_gate,
                                source_content_hits, string, ident, strings)
from light_color import read_json, LOCK_LABELS, record_path


def validate_priority(s, c, p, sbase=Path('.'), cbase=Path('.')):
    errors=validate_contract(s,c,sbase,cbase)
    if errors: return errors
    if not isinstance(p,dict) or set(p)!={'version','signature_id','critical_relations','reason'}:
        return ['priority: expected version, signature_id, critical_relations, reason']
    if p['version']!='0.5' or p['signature_id']!=s['signature_id'] or not string(p['reason']):
        errors.append('priority: invalid version, signature binding or reason')
    if not strings(p['critical_relations'],'critical_relations',errors,1): return errors
    rels={r['id']:r for r in s['relations']}; maps={m['relation_id']:m for m in c['mappings']}
    chosen=set(p['critical_relations']); aspects=set()
    for rid in chosen:
        if rid not in rels or maps[rid]['action']=='omit':
            errors.append('critical relation absent or omitted: '+rid);continue
        if not maps[rid]['regions']:
            errors.append('critical relation needs concrete receiving region: '+rid)
        if c['scope']!='tone' and rels[rid]['aspect']=='light' and not maps[rid]['lights']:
            errors.append('critical light needs target source binding: '+rid)
        aspects.add(rels[rid]['aspect'])
    req={'joint':{'light','value','color'},'lighting':{'light'},'tone':{'color'}}[c['scope']]
    if not req<=aspects: errors.append('critical list must cover requested aspects: '+', '.join(sorted(req-aspects)))
    return errors


def priority_plan(s,c,p,sbase=Path('.'),cbase=Path('.')):
    errors=validate_priority(s,c,p,sbase,cbase)
    if errors: raise ValueError('\n'.join(errors))
    out=compile_transfer(s,c,sbase,cbase,detail='full')
    state=c['target_state']; mappings={m['relation_id']:m for m in c['mappings']}
    critical=p['critical_relations']; active=[m for m in c['mappings'] if m['action']!='omit']
    out['critical_relations']=critical
    if out['prompt'] is not None:
        # Retain ALL specified target lights/regions in the compactness decision.
        # v0.4 compact mode could discard them. Group critical relations first.
        parts=[state['scene'],state['intent'],f"{state['medium']}; {state['style']}. Focus: {state['focus']}"]
        if state['changes']: parts.append('Allowed changes: '+', '.join(LOCK_LABELS[k] for k in state['changes']))
        if state['protected']: parts.append('Preserve: '+', '.join(LOCK_LABELS[k] for k in state['protected']))
        refs=[r['role']+' '+r['id']+': '+r['use'] for r in out['input_references']]
        if refs: parts.append('Reference roles: '+'; '.join(refs))
        parts.extend(mappings[r]['instruction'] for r in critical)
        for l in state['lights']:
            if l['evidence']=='unknown': continue
            parent=f"; reflected from {l['parent']}" if l.get('parent') else ''
            parts.append(f"Light {l['id']}: {l['position']}; {l['quality']}; {l['strength']}; {l['color']}{parent}.")
        for r in state['regions']:
            if r['evidence']=='unknown': continue
            parts.append(f"{r['spatial']} / {r['semantic']}: {r['value']}; {r['color']}; {r['response']}; source {', '.join(r['sources']) or 'unspecified'}; transition {r['transition']}; preserve {r['anchor']}.")
        parts.extend(m['instruction'] for m in active if m['relation_id'] not in critical)
        parts.extend([state['appearance']['adaptation'],state['appearance']['surround'],state['appearance']['density'],state['appearance']['look']])
        if state['medium']=='video':
            t=state['temporal'];parts+=['World lighting: '+t['world']]+[x['time']+': '+x['event'] for x in t['events']]+['Continuity: '+t['continuity']]
        out['prompt']='\n'.join(dict.fromkeys(parts))
        hits=source_content_hits(out['prompt'],set(s['excluded_content'])-set(c['allowed_source_content']))
        if hits: raise ValueError('possible source content leakage: '+', '.join(hits))
    else:
        out['grade_actions']=[mappings[r]['instruction'] for r in critical]+[m['instruction'] for m in active if m['relation_id'] not in critical]
    out['detail']='priority_with_target_state';out['visual_validation']='not_performed'
    return out


def real_number(x): return isinstance(x,(float,int)) and not isinstance(x,bool) and math.isfinite(x)


def compare_images(source,candidate,source_regions=None,candidate_regions=None,relations=None):
    from image_evidence import measure
    if (source_regions is None)!=(candidate_regions is None):
        raise ValueError('supply both region files or neither')
    a=measure(source,source_regions);b=measure(candidate,candidate_regions)
    if a['sha256']==b['sha256']: raise ValueError('source and candidate are identical')
    if a['global']['status']!='measured' or b['global']['status']!='measured': raise ValueError('need opaque display image evidence')
    ag,bg=a['global'],b['global']
    bands=[{'range':x['L_range'],'source':x['fraction'],'candidate':y['fraction'],'delta_percentage_points':round((y['fraction']-x['fraction'])*100,3), 'source_chroma_median':x['chroma_median'],'candidate_chroma_median':y['chroma_median']} for x,y in zip(ag['bands'],bg['bands'])]
    checks=[]; seen=set()
    if relations is None: relations=[]
    if not isinstance(relations,list): raise ValueError('relations must be a list')
    for r in relations:
        required={'id','a','b','metric','min_source_gap','min_retained_fraction','critical','reason'}
        if not isinstance(r,dict) or set(r)!=required or not ident(r['id']) or r['id'] in seen or not string(r['reason']): raise ValueError('invalid relation definition')
        seen.add(r['id'])
        if r['metric'] not in ('oklab_L','oklab_chroma') or not isinstance(r['critical'],bool): raise ValueError('invalid metric or critical flag')
        if not real_number(r['min_source_gap']) or not 0<r['min_source_gap']<=1 or not real_number(r['min_retained_fraction']) or not 0<r['min_retained_fraction']<=1: raise ValueError('invalid reviewer-specified tolerances')
        if not all(string(r[k]) for k in ('a','b')) or r['a']==r['b']: raise ValueError('distinct named roles required')
        if any(k not in d['regions'] or d['regions'][k]['status']!='measured' for d in (a,b) for k in (r['a'],r['b'])): raise ValueError('missing or empty paired region: '+r['id'])
        v=[(d['regions'][r['a']][r['metric']]['p50'],d['regions'][r['b']][r['metric']]['p50']) for d in (a,b)]
        gaps=[x-y for x,y in v]; source_gap,target_gap=gaps
        retained=target_gap/source_gap if abs(source_gap)>=r['min_source_gap'] else None
        status='inconclusive_source' if retained is None else ('preserved' if retained>=r['min_retained_fraction'] else ('reversed' if retained<0 else 'weakened'))
        checks.append(dict(r,source_values=v[0],candidate_values=v[1],source_gap=round(source_gap,5),candidate_gap=round(target_gap,5),retained_fraction=None if retained is None else round(retained,4),status=status))
    alerts=[r['id'] for r in checks if r['critical'] and r['status']!='preserved']
    return {'source_sha256':a['sha256'],'candidate_sha256':b['sha256'],'source_profile':a['image'],'candidate_profile':b['image'],'source_L':ag['oklab_L'],'candidate_L':bg['oklab_L'],'bands':bands,'source_chroma':ag['oklab_chroma'],'candidate_chroma':bg['oklab_chroma'],'source_regions':a['regions'],'candidate_regions':b['regions'],'relation_checks':checks,'critical_alerts':alerts,'status':'diagnostic_only','limitations':['Global distributions are advisory only: new content/framing alters area fractions.','Manual pairs compare selected visible output roles, not physical illumination, albedo, skin tone or atmospheric density.','Thresholds are reviewer-selected per target before generation, not universal perceptual thresholds.','A preserved numerical order does not prove correct source ownership, appearance, structure or aesthetic quality.']}


def fidelity_gate(s,c,p,review,source,candidate,source_regions,candidate_regions,relations,base=Path('.'),sbase=Path('.'),cbase=Path('.')):
    issues=validate_priority(s,c,p,sbase,cbase)
    if issues:return {'decision':'not_eligible','issues':issues}
    original=transfer_gate(s,c,review,base,sbase,cbase)
    issues=list(original['issues'])
    audit=compare_images(source,candidate,source_regions,candidate_regions,relations)
    if audit['source_sha256']!=s['source']['sha256']:issues.append('measured source differs from signature')
    legacy=review.get('legacy_review') if isinstance(review,dict) else None
    rec=legacy.get('candidate') if isinstance(legacy,dict) else None
    if not isinstance(rec,dict) or audit['candidate_sha256']!=rec.get('sha256'):issues.append('measured candidate differs from reviewed file')
    issues.extend('critical measured relation requires review: '+k for k in audit['critical_alerts'])
    # At least one actual role comparison for the critical value transfer if comparable;
    # inability to establish a valid pair must remain pending, not be marked pass.
    if c['scope']=='joint' and not any(r['critical'] and r['metric']=='oklab_L' for r in audit['relation_checks']):issues.append('joint transfer requires a reviewer-selected critical value pair; otherwise keep pending')
    return {'decision':'not_eligible' if issues else 'eligible_for_human_approval','issues':issues,'audit':audit,'visual_validation':'not_performed','note':'No automatic visual approval. Reviewer must inspect both images and all protected relationships.'}


def main():
    ap=argparse.ArgumentParser(description=__doc__);sp=ap.add_subparsers(dest='cmd',required=True)
    a=sp.add_parser('compare');a.add_argument('source');a.add_argument('candidate');a.add_argument('--source-regions');a.add_argument('--candidate-regions');a.add_argument('--relations')
    for command in ('plan','compile','gate'):
        a=sp.add_parser(command);a.add_argument('signature');a.add_argument('contract');a.add_argument('priority')
        if command=='gate':
            a.add_argument('review');a.add_argument('source');a.add_argument('candidate');a.add_argument('--source-regions',required=True);a.add_argument('--candidate-regions',required=True);a.add_argument('--relations',required=True)
    a=ap.parse_args()
    try:
        if a.cmd=='compare': out=compare_images(a.source,a.candidate,a.source_regions,a.candidate_regions,read_json(Path(a.relations)) if a.relations else None)
        else:
            s,c,p=(read_json(Path(x)) for x in (a.signature,a.contract,a.priority));sb,cb=Path(a.signature).parent,Path(a.contract).parent
            if a.cmd=='gate':out=fidelity_gate(s,c,p,read_json(Path(a.review)),a.source,a.candidate,a.source_regions,a.candidate_regions,read_json(Path(a.relations)),Path(a.review).parent,sb,cb)
            else:
                out=priority_plan(s,c,p,sb,cb)
                if a.cmd=='compile':print(out['prompt'] or '\n'.join(out['grade_actions']));return 0
        print(json.dumps(out,ensure_ascii=False,indent=2));return int(out.get('decision')=='not_eligible')
    except (OSError,ValueError,TypeError,KeyError,AttributeError,ImportError) as exc:
        print(str(exc),file=__import__('sys').stderr);return 1

if __name__=='__main__':raise SystemExit(main())
