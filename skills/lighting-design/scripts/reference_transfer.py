#!/usr/bin/env python3
"""LCSig and target-specific transfer contracts. Plans and evidence, not inverse rendering."""
import argparse
import copy
import hashlib
import json
import re
import sys
from pathlib import Path
from light_color import read_json, validate, plan, gate, verify_file, record_path, LOCK_LABELS

MODES = {'environment', 'human'}
ASPECTS = {'light', 'value', 'color', 'material', 'medium', 'transition', 'perception', 'output'}
DIMENSIONS = {'identity','anatomy','expression','geometry','framing','camera','intrinsic_color','material','medium','light_field','shadow_geometry','value','color','output'}
REL_DIMS = {'light':{'light_field','shadow_geometry','value','color'}, 'value':{'value'}, 'color':{'color'}, 'material':{'value','color'}, 'medium':{'light_field','shadow_geometry','value','color'}, 'transition':{'value','color','light_field','shadow_geometry'}, 'perception':{'value','color'}, 'output':{'value','color','output'}}
GATES = ('ownership','value_topology','color_topology','mapping','material_skin','content_independence','diversity')
ID = re.compile(r'[A-Za-z0-9_-]+\Z')


def string(v): return isinstance(v,str) and bool(v.strip())
def choice(v, options): return isinstance(v,str) and v in options
def ident(v): return string(v) and ID.fullmatch(v) is not None

def check_object(v, required, optional, at, errors):
    if not isinstance(v,dict): errors.append(f'{at}: expected object'); return False
    missing=set(required)-set(v); extra=set(v)-set(required)-set(optional)
    if missing: errors.append(f'{at}: missing {sorted(missing)}')
    if extra: errors.append(f'{at}: unknown {sorted(extra)}')
    return not missing and not extra


def strings(v, at, errors, min_count=0):
    if not isinstance(v,list) or len(v)<min_count or not all(string(x) for x in v):
        errors.append(f'{at}: expected at least {min_count} nonblank strings'); return False
    if len(set(v))!=len(v): errors.append(f'{at}: duplicate values'); return False
    return True


def rows(v, at, errors, minimum=1):
    if not isinstance(v,list) or len(v)<minimum:
        errors.append(f'{at}: expected at least {minimum} rows'); return []
    return v


def text_fields(v, keys, at, errors):
    for k in keys:
        if not string(v.get(k)): errors.append(f'{at}.{k}: nonblank text required')


def file_shape(record, at, errors):
    if not check_object(record, ['path','sha256'], [], at, errors): return False
    if not string(record['path']) or not isinstance(record['sha256'],str) or not re.fullmatch(r'[a-fA-F0-9]{64}',record['sha256']):
        errors.append(f'{at}: path and SHA256 required'); return False
    return True


def validate_signature(s, base=Path('.'), check_files=True):
    e=[]
    if not check_object(s,['version','signature_id','source_mode','source','profile','evidence','relations','uncertainties','excluded_content'],[], 'signature',e): return e
    if s['version']!='0.4': e.append('signature: version must be 0.4')
    if not ident(s['signature_id']): e.append('signature: invalid ID')
    if not choice(s['source_mode'],MODES): e.append('signature: invalid source mode')
    if file_shape(s['source'],'source',e) and check_files: verify_file(s['source'],'reference image',Path(base),e,True)
    if not choice(s['profile'],{'embedded_srgb','embedded_converted_to_srgb','assumed_srgb','unknown_display','known_other'}): e.append('signature: invalid source profile')
    strings(s['uncertainties'],'uncertainties',e,1)
    strings(s['excluded_content'],'excluded_content',e,0)
    ev={}
    for i,r in enumerate(rows(s['evidence'],'evidence',e)):
        at=f'evidence[{i}]'
        if not check_object(r,['id','region','observation','status','confidence'],['alternative'],at,e): continue
        text_fields(r,['region','observation'],at,e)
        if not ident(r['id']): e.append(at+': invalid ID'); continue
        if r['id'] in ev: e.append(at+': duplicate ID')
        ev[r['id']]=r
        if not choice(r['status'],{'observed','inferred','unknown'}): e.append(at+': invalid status')
        if not choice(r['confidence'],{'high','medium','low'}): e.append(at+': invalid confidence')
        if r['status']=='unknown' and r['confidence']!='low': e.append(at+': unknown must be low confidence')
        if r['status']=='inferred' and not string(r.get('alternative')): e.append(at+': inferred evidence requires alternative')
        if 'alternative' in r and not string(r['alternative']): e.append(at+': blank alternative')
    seen=set(); aspects=set()
    rr=rows(s['relations'],'relations',e,6)
    if len(rr)>10: e.append('relations: at most ten active relations; keep extra detail in evidence')
    for i,r in enumerate(rr):
        at=f'relations[{i}]'
        if not check_object(r,['id','aspect','relationship','evidence_ids','confidence','origin','recompute'],[],at,e): continue
        text_fields(r,['relationship','recompute'],at,e)
        if not ident(r['id']): e.append(at+': invalid ID'); continue
        if r['id'] in seen: e.append(at+': duplicate ID')
        seen.add(r['id'])
        if not choice(r['aspect'],ASPECTS): e.append(at+': invalid aspect')
        else: aspects.add(r['aspect'])
        if not choice(r['confidence'],{'high','medium','low'}): e.append(at+': invalid confidence')
        if not choice(r['origin'],{'lighting','material','medium','grade','mixed','unknown'}): e.append(at+': invalid origin')
        if strings(r['evidence_ids'],at+'.evidence_ids',e,1):
            if not set(r['evidence_ids'])<=set(ev): e.append(at+': unknown evidence ID')
            linked=[ev[x] for x in r['evidence_ids'] if x in ev]
            if linked and all(x['status']=='unknown' for x in linked): e.append(at+': unknown evidence cannot establish a relation')
            if r['confidence']=='high' and not any(x['confidence']=='high' and x['status']!='unknown' for x in linked): e.append(at+': high confidence lacks high confidence evidence')
        if r['origin']=='unknown' and r['confidence']=='high': e.append(at+': unresolved origin cannot be high confidence')
    if not {'light','value','color'}<=aspects: e.append('signature: light, value and color relations required (otherwise report insufficient evidence)')
    return e


def source_content_hits(text,tokens):
    # An exact phrase diagnostic only. Visual copying/paraphrases still require human review.
    text=text.casefold(); hits=[]
    for token in tokens:
        t=token.casefold().strip()
        if not t: continue
        if re.fullmatch(r'[a-z0-9 _-]+',t): found=re.search(r'(?<![a-z0-9])'+re.escape(t)+r'(?![a-z0-9])',text)
        else: found=t in text
        if found: hits.append(token)
    return hits


def _same_path(a,abase,b,bbase):
    try: return (Path(abase)/a).resolve()==(Path(bbase)/b).resolve()
    except (OSError,ValueError): return False


def validate_contract(s,c,sbase=Path('.'),cbase=Path('.'),check_files=True):
    e=validate_signature(s,sbase,check_files)
    if e: return e
    if not check_object(c,['version','signature_id','reference_ids','delivery','scope','target_state','mappings','allowed_source_content','reuse_reason'],[], 'contract',e): return e
    if c['version']!='0.4' or c['signature_id']!=s['signature_id']: e.append('contract: version/signature mismatch')
    if not choice(c['delivery'],{'signature_only','image_guided'}): e.append('contract: invalid delivery')
    if not choice(c['scope'],{'joint','lighting','tone'}): e.append('contract: invalid scope'); return e
    if not strings(c['reference_ids'],'reference_ids',e,1): return e
    if not strings(c['allowed_source_content'],'allowed_source_content',e): return e
    if not set(c['allowed_source_content'])<=set(s['excluded_content']): e.append('contract: source content overrides must name known exclusions')
    if not isinstance(c['reuse_reason'],str) or (c['allowed_source_content'] and not c['reuse_reason'].strip()): e.append('contract: content override requires explicit user reason')
    state=c['target_state']
    se=validate(state)
    if se: return e+['target state: '+x for x in se]
    if state['path'] not in ('transfer','grade'): e.append('contract: target path must be transfer or grade')
    if state['path']=='grade' and (c['scope']!='tone' or c['delivery']!='signature_only'): e.append('grade: signature-only tone scope required; do not relight')
    byref={r['id']:r for r in state['references']}
    selected=set(c['reference_ids']); roles=set()
    for rid in selected:
        r=byref.get(rid)
        if not r or r['role'] not in ('lighting','tone','style'):
            e.append('reference role mismatch: '+rid); continue
        roles.add(r['role'])
        if not _same_path(r['locator'],cbase,s['source']['path'],sbase): e.append('reference locator mismatch: '+rid)
    required_roles={'lighting','tone'} if c['scope']=='joint' else {c['scope']}
    if not required_roles<=roles: e.append('contract: explicit lighting/tone roles required by scope')
    if 'style' in roles: e.append('contract: style/medium reference needs a separate, explicitly authorized role, not a light-color signature binding')
    # All references to the signature image must be explicitly classified; no hidden style or identity binding.
    for r in state['references']:
        if r['id'] not in selected and _same_path(r['locator'],cbase,s['source']['path'],sbase):
            if r['role'] in ('lighting','tone','style'): e.append('unbound light/color reference to signature image: '+r['id'])
            if r['role'] in ('identity','structure','source') and not string(c['reuse_reason']): e.append('separate content/source role on reference image requires explicit user reason: '+r['id'])
    rels={r['id']:r for r in s['relations']}; seen=set(); active=set()
    zones={r['id'] for r in state['regions']}; lights={r['id'] for r in state['lights']}
    locks=set(state['protected']); changes=set(state['changes']); editing=any(r['role']=='source' for r in state['references'])
    for i,m in enumerate(rows(c['mappings'],'mappings',e)):
        at=f'mappings[{i}]'
        if not check_object(m,['relation_id','action','regions','lights','dimensions','instruction','reason'],[],at,e): continue
        rid=m['relation_id']
        if not ident(rid) or rid not in rels: e.append(at+': unknown relation ID'); continue
        if rid in seen: e.append(at+': duplicate relation mapping')
        seen.add(rid)
        if not choice(m['action'],{'apply','adapt','omit'}): e.append(at+': invalid action'); continue
        text_fields(m,['reason'],at,e)
        if not isinstance(m['instruction'],str): e.append(at+': instruction must be text'); continue
        if not all([strings(m['regions'],at+'.regions',e),strings(m['lights'],at+'.lights',e),strings(m['dimensions'],at+'.dimensions',e)]): continue
        dims=set(m['dimensions']); rel=rels[rid]
        if m['action']=='omit':
            if m['regions'] or m['lights'] or dims or m['instruction'].strip(): e.append(at+': omitted relation cannot execute')
            continue
        active.add(rid)
        if not m['instruction'].strip() or not (m['regions'] or m['lights']) or not dims: e.append(at+': active relation needs target mapping, dimensions and instruction')
        if not set(m['regions'])<=zones or not set(m['lights'])<=lights: e.append(at+': unknown target region/light')
        if not dims<=DIMENSIONS or not dims<=REL_DIMS[rel['aspect']]: e.append(at+': incompatible dimensions for relation')
        if dims & locks: e.append(at+': protected dimension conflict')
        if editing and not dims<=changes: e.append(at+': unauthorized edit dimension')
        if c['scope']=='tone' and not dims<={'value','color','output'}: e.append(at+': tone scope cannot move light/shadows')
        if c['scope']=='lighting' and (rel['aspect']=='output' or (rel['origin'] in ('material','grade') and 'color' in dims)): e.append(at+': lighting scope cannot transfer unrelated material palette or output look')
        if rel['confidence']=='low' and m['action']=='apply': e.append(at+': low confidence requires explicit adaptation or omission')
        if rel['origin']=='unknown' and m['action']=='apply' and dims&{'light_field','shadow_geometry'}: e.append(at+': unknown origin cannot directly establish physical lighting')
        if state['path']=='grade' and m['lights']: e.append(at+': grade maps display regions, not light sources')
    if seen!=set(rels): e.append('contract: every signature relation needs explicit disposition')
    if not active: e.append('contract: no active relations')
    active_aspects={rels[r]['aspect'] for r in active}
    if c['scope']=='joint' and not {'light','value','color'}<=active_aspects: e.append('joint transfer must retain light, value and color relations')
    if c['scope']=='tone' and not 'color' in active_aspects: e.append('tone transfer must retain color relationship')
    if c['scope']=='lighting' and not 'light' in active_aspects: e.append('lighting transfer must retain lighting relationship')
    # Only active input and target descriptions, never source evidence or omitted relations.
    target_strings=[state[k] for k in ('scene','intent','focus','style')]
    target_strings += [json.dumps(r,ensure_ascii=False) for r in state['lights']+state['regions']]
    target_strings += list(state['appearance'].values())
    target_strings += [m['instruction'] for m in c['mappings'] if isinstance(m,dict) and m.get('action') in ('apply','adapt') and isinstance(m.get('instruction'),str)] if isinstance(c['mappings'],list) else []
    target_strings += [r['use'] for r in state['references'] if r['role']!='baseline' and r['id'] not in selected]
    hits=source_content_hits('\n'.join(target_strings),set(s['excluded_content'])-set(c['allowed_source_content']))
    if hits: e.append('possible unauthorized reference content in target: '+', '.join(sorted(hits)))
    return e


def compile_transfer(s,c,sbase=Path('.'),cbase=Path('.'),check_files=True,detail='compact'):
    if detail not in ('compact','full'): raise ValueError('detail must be compact or full')
    e=validate_contract(s,c,sbase,cbase,check_files)
    if e: raise ValueError('\n'.join(e))
    state=c['target_state']; selected=set(c['reference_ids'])
    actual=copy.deepcopy(state)
    # For signature-only transfer the reference is read for analysis, not attached to generator.
    # A text-conditioned new image is still a transfer experiment, not a claim of native image guidance.
    if c['delivery']=='signature_only': actual['references']=[r for r in actual['references'] if r['id'] not in selected]
    if actual['path']=='transfer' and not any(r['role'] in ('lighting','tone','style') for r in actual['references']):
        actual['path']='edit' if any(r['role']=='source' for r in actual['references']) else 'generate'
    for r in actual['references']:
        if r['id'] in selected: r['use']='Light-color relationships only; do not transfer reference content, composition, identity or objects.'
    p=plan(actual)
    p['logical_path']=state['path']; p['execution_path']=actual['path']; p['signature_id']=s['signature_id']; p['delivery']=c['delivery']; p['scope']=c['scope']
    active=[m for m in c['mappings'] if m['action']!='omit']
    # Only rewritten target-specific instructions reach the image prompt; no source scene or analysis notes.
    instructions=[m['instruction'] for m in active]
    if p['prompt'] is not None:
        if detail=='full':
            p['prompt']+='\nTarget light-color relationships:\n'+'\n'.join(instructions)
        else:
            # Keep the explicit current target and a small set of rewritten relations.
            # The caller must check the condensed text covers required LCS details.
            parts=[state['scene'],state['intent'],f"{state['medium']}; {state['style']}. Focus: {state['focus']}"]
            if state['changes']: parts.append('Allowed changes: '+', '.join(LOCK_LABELS[k] for k in state['changes']))
            if state['protected']: parts.append('Preserve: '+', '.join(LOCK_LABELS[k] for k in state['protected']))
            refs=[r['role']+' '+r['id']+': '+r['use'] for r in actual['references'] if r['role']!='baseline']
            if refs: parts.append('Reference roles (actual binding separately): '+'; '.join(refs))
            parts+=instructions+[state['appearance']['density'],state['appearance']['look']]
            if state['medium']=='video':
                t=state['temporal'];parts+=['World lighting: '+t['world']]+[x['time']+': '+x['event'] for x in t['events']]+['Continuity: '+t['continuity']]
            p['prompt']='\n'.join(dict.fromkeys(parts))
    else: p['grade_actions']=instructions
    p['detail']=detail
    p['notes']=p.get('notes',[])+['Check the compiled prompt covers essential target LCS details; use full detail for complex cases.']
    p['mapping_review']=[{k:m[k] for k in ('relation_id','action','regions','lights','dimensions','reason')} for m in c['mappings']]
    p['analysis_references']=[{'id':r['id'],'role':r['role'],'locator':r['locator']} for r in state['references'] if r['id'] in selected]
    p['status']='plan_only'; p['visual_validation']='not_performed'
    p['note']='Compiled from reviewed semantic evidence, not automatic inversion. Confirm actual tool bindings, visual output and non-regression.'
    return p


def transfer_gate(s,c,review,base=Path('.'),sbase=Path('.'),cbase=Path('.')):
    """Eligibility based on actual recorded evidence; never automatically approves visual results."""
    e=validate_contract(s,c,sbase,cbase,True)
    if e: return {'decision':'not_eligible','issues':e,'visual_validation':'not_performed'}
    if not isinstance(review,dict): return {'decision':'not_eligible','issues':['review object required'],'visual_validation':'not_performed'}
    result=gate(review.get('legacy_review'),Path(base)); e.extend(result['issues'])
    if review.get('signature_id')!=s['signature_id']: e.append('review/signature mismatch')
    legacy=review.get('legacy_review')
    if isinstance(legacy,dict) and isinstance(legacy.get('state'),dict):
        try:
            recorded=read_json(record_path(legacy['state'],Path(base)))
            if recorded!=c['target_state']: e.append('review state does not match target contract')
        except (OSError,ValueError,TypeError,KeyError): e.append('cannot read recorded target state')
    if isinstance(legacy,dict):
        src=legacy.get('candidate')
        if isinstance(src,dict) and src.get('sha256')==s['source']['sha256']: e.append('candidate is identical to light-color reference; not a new transfer')
    execution=review.get('execution')
    if check_object(execution,['status','tool','input_record','attached_reference_ids','output_sha256'],[],'execution',e):
        if execution['status']!='executed' or not string(execution['tool']): e.append('execution: actual tool and executed status required')
        verify_file(execution['input_record'],'actual input record',Path(base),e,True)
        if strings(execution['attached_reference_ids'],'execution.attached_reference_ids',e):
            expected={r['id'] for r in compile_transfer(s,c,sbase,cbase)['input_references']}
            if set(execution['attached_reference_ids'])!=expected: e.append('execution: submitted reference roles differ from compiled contract')
        if not isinstance(legacy,dict) or not isinstance(legacy.get('candidate'),dict) or execution['output_sha256']!=legacy['candidate'].get('sha256'):
            e.append('execution: candidate hash does not match recorded output')
    checks=review.get('transfer_checks')
    if not isinstance(checks,dict) or set(checks)!=set(GATES): e.append('all seven transfer dimensions must be recorded'); checks={}
    for k,v in checks.items():
        if not isinstance(v,dict) or v.get('status')!='pass' or not string(v.get('evidence')): e.append('transfer check not evidenced as pass: '+k)
    rc=review.get('relation_checks')
    active={m['relation_id'] for m in c['mappings'] if m['action']!='omit'}
    if not isinstance(rc,dict) or set(rc)!=active: e.append('review needs exactly the active mapped relation checks'); rc={}
    for k,v in rc.items():
        if not isinstance(v,dict) or v.get('status')!='pass' or not string(v.get('evidence')): e.append('mapped relation not evidenced as pass: '+k)
    return {'decision':'eligible_for_human_approval' if not e else 'not_eligible','issues':e,'visual_validation':'not_performed','note':'Record/file consistency only. No image scoring and no baseline overwrite.'}


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('validate-signature'); a.add_argument('signature')
    for name in ('validate-contract','compile','plan','gate'):
        a=sub.add_parser(name); a.add_argument('signature'); a.add_argument('contract')
        if name=='gate': a.add_argument('review')
        if name in ('compile','plan'): a.add_argument('--detail',choices=('compact','full'),default='compact')
    a=p.parse_args()
    try:
        sp=Path(a.signature); s=read_json(sp)
        if a.cmd=='validate-signature': out={'issues':validate_signature(s,sp.parent)}
        else:
            cp=Path(a.contract); c=read_json(cp)
            if a.cmd=='validate-contract': out={'issues':validate_contract(s,c,sp.parent,cp.parent)}
            elif a.cmd=='gate': rp=Path(a.review); out=transfer_gate(s,c,read_json(rp),rp.parent,sp.parent,cp.parent)
            else:
                out=compile_transfer(s,c,sp.parent,cp.parent,detail=a.detail)
                if a.cmd=='compile': print(out['prompt'] or '\n'.join(out['grade_actions'])); return 0
        print(json.dumps(out,ensure_ascii=False,indent=2))
        return 1 if out.get('issues') else 0
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print(str(exc),file=sys.stderr); return 1

if __name__=='__main__': sys.exit(main())
