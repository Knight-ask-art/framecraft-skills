#!/usr/bin/env python3
"""Single target relation graph, deterministic request compiler and authored guide export.
No automatic reconstruction, segmentation, rendering, model execution or visual approval.
"""
import argparse
import copy
import hashlib
import json
import math
import sys
from pathlib import Path
from light_color import read_json, require_valid, plan, LOCK_LABELS, gate as legacy_gate, verify_file, record_path
from reference_transfer import ident, string, validate_contract, compile_transfer, source_content_hits, GATES

VERSION = '0.6'  # stable target relation graph wire format
ENGINE_VERSION = '0.8.7'
AXES = {'light','surface','value','color','medium','attention','texture'}
SCALES = ('macro','meso','micro')
# Permitted changes for new instructions in an existing image. Observe/preserve edges are not edits.
AX_DIMS = {'light': {'light_field','shadow_geometry','value','color'}, 'surface': {'light_field','shadow_geometry','value','color'},
           'value': {'value'}, 'color': {'color'}, 'medium': {'light_field','shadow_geometry','value','color'},
           'attention': {'value','color'}, 'texture': {'output','value','color'}}


def fail(msg):
    raise ValueError(msg)


def exact(obj, keys, at):
    if not isinstance(obj,dict) or set(obj)!=set(keys):
        fail(at+': wrong fields')


def seq_ids(values, allowed, at, minimum=0):
    if not isinstance(values,list) or len(values)<minimum or not all(ident(v) for v in values):
        fail(at+': invalid IDs')
    if len(set(values))!=len(values) or not set(values)<=set(allowed):
        fail(at+': duplicate or unbound IDs')
    return set(values)


def finite(x):
    return type(x) in (int,float) and math.isfinite(x)


def unit(x):
    return finite(x) and 0<=x<=1


def text_hash(t):
    return hashlib.sha256(t.encode('utf-8')).hexdigest()


def file_hash(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def graph_hash(graph):
    return text_hash(json.dumps(graph,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False))


def validate_graph(g,base=Path('.')):
    exact(g,('version','state','transfer','relations','anchors','guide')+ (('knowledge_refs',) if isinstance(g,dict) and 'knowledge_refs' in g else ()), 'graph')
    if g['version']!=VERSION: fail('graph: wrong version')
    st=g['state']; require_valid(st)
    regions={r['id']:r for r in st['regions'] if r['evidence']!='unknown'}
    lights={l['id']:l for l in st['lights'] if l['evidence']!='unknown'}
    editing=st['path'] in ('edit','grade') or any(r['role']=='source' for r in st['references'])
    transfer=g['transfer']; active={}; critical=set(); signature=None; contract=None
    if transfer is not None:
        exact(transfer,('signature','contract','critical_relations'),'transfer')
        signature=transfer['signature']; contract=copy.deepcopy(transfer['contract'])
        if not isinstance(contract,dict) or 'target_state' in contract: fail('state must be defined once in graph')
        contract['target_state']=st
        errors=validate_contract(signature,contract,base,base,True)
        if errors: fail('\n'.join(errors))
        active={m['relation_id']:m for m in contract['mappings'] if m['action']!='omit'}
        critical=seq_ids(transfer['critical_relations'],active,'critical reference relationships',1)
    elif st['path']=='transfer':
        fail('reference transfer requires bound signature and contract; insufficient evidence can use an explicitly exploratory manual path outside graph')
    if not isinstance(g['relations'],list) or not g['relations']: fail('at least one target relationship required')
    covered_regions=set(); covered_lights=set(); seen=set(); links=set(); by_ref={x:[] for x in active}
    for r in g['relations']:
        exact(r,('id','axis','scale','regions','sources','reference_relations','intent','dimensions','instruction','review','critical'),'relation')
        rid=r['id']
        if not ident(rid) or rid in seen: fail('invalid or duplicate relationship ID')
        seen.add(rid)
        if r['axis'] not in AXES or r['scale'] not in SCALES or r['intent'] not in ('design','preserve') or type(r['critical']) is not bool: fail(rid+': invalid axis, scale or intent')
        if not string(r['instruction']) or not string(r['review']): fail(rid+': instruction and visual review required')
        rr=seq_ids(r['regions'],regions,rid+'.regions',1)
        ll=seq_ids(r['sources'],lights,rid+'.sources')
        refs=seq_ids(r['reference_relations'],active,rid+'.reference_relations')
        dims=seq_ids(r['dimensions'],AX_DIMS[r['axis']],rid+'.dimensions',1 if r['intent']=='design' else 0)
        if r['intent']=='preserve' and dims: fail(rid+': preservation edge cannot declare a change')
        if dims & set(st['protected']): fail(rid+': protected dimension conflict')
        if editing and not dims<=set(st['changes']): fail(rid+': proposed change outside authorized dimensions')
        for x in refs: by_ref[x].append(r)
        # Sources must actually reach at least one declared receiver; the link graph is not a list of arbitrary lights.
        legitimate={(l,k) for k in rr for l in regions[k]['sources'] if l in lights}
        if not ll<={l for l,_ in legitimate}: fail(rid+': source not associated with any receiving surface')
        if r['axis']=='light' and r['intent']=='design' and not ll: fail(rid+': designed light relationship requires a source')
        if r['axis'] in ('light','surface','medium'):
            links.update((l,k) for l,k in legitimate if l in ll)
        if st['path']=='grade' and r['intent']=='design' and (not dims<={'value','color','output'} or r['axis'] in ('light','surface','medium') or ll):
            fail(rid+': grade is not a relighting/material redesign path')
        if transfer and contract['scope']=='tone' and r['intent']=='design' and (not dims<={'value','color','output'} or r['axis'] not in ('color','value','attention','texture') or ll): fail(rid+': tone-only transfer cannot redesign physical lighting')
        if transfer and contract['scope']=='lighting' and r['intent']=='design' and ('output' in dims or ('color' in dims and not ll and not any('color' in active[k]['dimensions'] for k in refs))): fail(rid+': lighting-only transfer cannot add unrelated output or palette changes')
        covered_regions.update(rr); covered_lights.update(ll)
    if not any(r['critical'] for r in g['relations']): fail('at least one visually important relationship required')
    if covered_regions!=set(regions): fail('unrepresented known target regions')
    physical_edit = not editing or bool(set(st['changes']) & {'light_field','shadow_geometry'})
    if st['path']!='grade' and physical_edit and not (transfer and contract['scope']=='tone'):
        # Require all known receiving links, but not unobserved/unassigned lights. Such lights stay in the ledger for review.
        expected={(l,k) for k,r in regions.items() for l in r['sources'] if l in lights}
        if not expected<=links: fail('unrepresented light-to-receiver links: '+str(sorted(expected-links)))
    for ref,m in active.items():
        related=by_ref[ref]
        if not related: fail('active source relationship lost: '+ref)
        if not set(m['regions'])<=set().union(*(set(r['regions']) for r in related)) or not set(m['lights'])<=set().union(*(set(r['sources']) for r in related)):
            fail('target mapping receivers/sources lost: '+ref)
        if not set(m['dimensions'])<=set().union(*(set(r['dimensions']) for r in related)):
            fail('target mapping dimensions lost: '+ref)
        if ref in critical and not any(r['critical'] for r in related): fail('critical reference relationship downgraded: '+ref)
    if not isinstance(g['anchors'],list): fail('anchors must be list')
    anchor_ids=set()
    for a in g['anchors']:
        exact(a,('id','region','neighbors','light','mechanism','carrier','provenance','attention_role','instruction','review'),'anchor')
        if not ident(a['id']) or a['id'] in anchor_ids: fail('invalid anchor ID')
        anchor_ids.add(a['id']); region=a['region']
        if not ident(region) or region not in regions: fail('anchor receiver missing')
        nn=seq_ids(a['neighbors'],set(regions)-{region},'anchor neighbors',1)
        if a['attention_role'] not in ('focal','support','background') or a['mechanism'] not in ('specular','diffuse','transmitted','emissive') or a['provenance'] not in ('existing','new_scene_design') or not all(string(a[k]) for k in ('carrier','instruction','review')): fail('invalid anchor mechanism/role or missing review')
        if a['light'] not in lights or a['light'] not in regions[region]['sources']: fail('anchor lacks light bound to receiver')
        if editing and a['provenance']=='new_scene_design': fail('protected edit cannot invent carrier')
        if st['path']=='grade' or (transfer and contract['scope']=='tone'): fail('grade/tone-only must not redesign optical carriers')
        if editing and 'light_field' not in st['changes']: fail('anchor redesign requires lighting permission')
        if not any(r['axis']=='attention' and region in r['regions'] and nn<=set(r['regions']) for r in g['relations']): fail('anchor needs explicit focal/context relationship')
    if signature:
        target='\n'.join([r['instruction'] for r in g['relations']]+[a[k] for a in g['anchors'] for k in ('carrier','instruction')])
        hits=source_content_hits(target,set(signature['excluded_content'])-set(contract['allowed_source_content']))
        if hits: fail('possible unauthorized source content: '+', '.join(sorted(hits)))
    if g['guide'] is not None:
        validate_guide(g['guide'],regions,st,base)
    if 'knowledge_refs' in g:
        from knowledge_base import validate_enriched
        validate_enriched(g)
    return {'state':st,'regions':regions,'lights':lights,'signature':signature,'contract':contract,
            'links':sorted(links),'unassigned_lights':sorted(set(lights)-covered_lights)}


def active_light_ids(v):
    """Only linked lights and their known ancestor chain become design commands."""
    active={l for l,_ in v['links']}
    # Anchors are bound to receiving relationships via graph validation.
    while True:
        parents={v['lights'][l].get('parent') for l in active if l in v['lights']}
        expanded=active | (parents & set(v['lights']))
        if expanded==active: return active
        active=expanded


def impact_graph(g, light_id, base=Path('.')):
    """Trace semantic dependencies, including attention neighbors. Never change state."""
    from light_color import affected
    v=validate_graph(g,base); st=v['state']; delta=affected(st,light_id)
    lights=set(delta['lights']); regions=set(delta['regions'])
    relations=[r for r in g['relations'] if lights.intersection(r['sources']) or regions.intersection(r['regions'])]
    anchors=[a for a in g['anchors'] if a['light'] in lights or a['region'] in regions or regions.intersection(a['neighbors'])]
    neighbors=set().union(*(set(r['regions']) for r in relations),*(set(a['neighbors'])|{a['region']} for a in anchors)) if relations or anchors else set()
    guide_regions={x['region'] for x in g['guide']['layers']} if g['guide'] else set()
    return {'status':'recheck_plan_only','graph_sha256':graph_hash(g),'changed_light':light_id,
            'affected_lights':delta['lights'],'direct_receivers':delta['regions'],
            'context_review_regions':sorted(neighbors-regions),'relations':[r['id'] for r in relations],
            'anchors':[a['id'] for a in anchors],'guide_regions_to_recheck':sorted(guide_regions & (regions|neighbors)),
            'protected':st['protected'],'allowed_changes':st['changes'],
            'note':'Semantic dependencies and review scope only, not a new edit authorization, physical light transport or computed pixels. Recompile after actual authorized state changes.'}


def compile_graph(g,base=Path('.')):
    v=validate_graph(g,base); st=v['state']; s=v['signature']; c=v['contract']
    p=compile_transfer(s,c,base,base,True,'full') if s else plan(st)
    # Keep original full plan for inspection, and preserve original video temporal/output path.
    original=p.get('prompt')
    ordered=sorted(g['relations'],key=lambda r:(not r['critical'],SCALES.index(r['scale'])))
    existing_source=any(r['role']=='source' for r in st['references'])
    scope=c['scope'] if c else 'all'
    permitted=set(st['changes']) if existing_source else set(LOCK_LABELS)-set(st['protected'])
    if scope=='tone': permitted&={'value','color','output'}
    elif scope=='lighting': permitted&={'light_field','shadow_geometry','value','color'}
    physical=bool(permitted & {'light_field','shadow_geometry'}) and scope!='tone'
    active=active_light_ids(v)
    if original is None:
        p['grade_actions']=list(dict.fromkeys([('Preserve existing relationship: ' if r['intent']=='preserve' else '')+r['instruction'] for r in ordered]+p.get('grade_actions',[])))
        delivery='\n'.join(p['grade_actions'])
    else:
        parts=[st['scene'],st['intent'],f"{st['medium']}; {st['style']}. Focus: {st['focus']}"]
        if st['changes']: parts.append('Allowed changes: '+', '.join(LOCK_LABELS[k] for k in st['changes']))
        if st['protected']: parts.append('Preserve: '+', '.join(LOCK_LABELS[k] for k in st['protected']))
        if p['input_references']: parts.append('Reference roles (bind actual files separately): '+'; '.join(r['role']+' '+r['id']+': '+r['use'] for r in p['input_references']))
        if physical:
            for l in v['lights'].values():
                if l['id'] not in active: continue
                parent='; reflected from '+l['parent'] if l.get('parent') in active else ''
                receivers=[r['semantic'] for r in v['regions'].values() if l['id'] in r['sources']]
                reaches='; reaches '+', '.join(receivers) if receivers else '; ancestor of a bound indirect contribution'
                parts.append(f"Light {l['id']}: {l['position']}; {l['quality']}; {l['strength']}; {l['color']}{parent}{reaches}")
        # A regional state is evidence as well as intent. Never emit unapproved edit fields as new instructions.
        for r in v['regions'].values():
            fields=[]
            if physical: fields.extend([r['response'],r['transition']])
            if 'value' in permitted: fields.append(r['value'])
            if 'color' in permitted: fields.append(r['color'])
            fields=[f for f in fields if f.strip().lower()!='unknown']
            if not fields: continue
            srcs=[l for l in r['sources'] if l in active]
            src_label='; receiving '+', '.join(srcs) if srcs and physical else ''
            parts.append(f"{r['semantic']} ({r['spatial']}{src_label}): "+'; '.join(dict.fromkeys(fields))+'. Keep unchanged: '+r['anchor']+'.')
        for r in ordered:
            parts.append(('Preserve existing relationship (not a new edit): ' if r['intent']=='preserve' else '')+r['instruction'].strip())
        if physical: parts.extend(a['instruction'].strip() for a in g['anchors'])
        a=st['appearance']
        if 'color' in permitted:
            for key,label in [('adaptation','Color appearance context'),('surround','Viewing surround')]:
                if a[key].strip().lower()!='unknown': parts.append(label+': '+a[key])
        if {'value','color'} <= permitted: parts.append(a['density'])
        # Broad look text can mix color, capture and contrast; do not send it as an unrestricted edit.
        if (not existing_source and scope=='all') or ('output' in permitted and {'value','color'}<=permitted): parts.append(a['look'])
        if st['medium']=='video':
            t=st['temporal']; parts.append('World lighting: '+t['world']); parts.extend(e['time']+': '+e['event'] for e in t['events']); parts.append('Continuity: '+t['continuity'])
        p['prompt']='\n'.join(dict.fromkeys(parts)); delivery=p['prompt']
    if s:
        hits=source_content_hits(delivery,set(s['excluded_content'])-set(c['allowed_source_content']))
        if hits: fail('possible source leakage in delivery: '+', '.join(sorted(hits)))
    pending=[{'region':r['id'],'unknown_sources':[l for l in r['sources'] if l not in v['lights']]} for r in v['regions'].values() if any(l not in v['lights'] for l in r['sources'])]
    p.update(detail='visual_engine',engine_version=ENGINE_VERSION,pending_light_evidence=pending,graph_sha256=graph_hash(g),delivery_sha256=text_hash(delivery),
             full_prompt_for_review=original,semantic_coverage='review_required',visual_validation='not_performed',
             light_receiver_links=[{'light':l,'region':r} for l,r in v['links']],
             unassigned_lights=v['unassigned_lights'],active_lights=sorted(active),withheld_lights=sorted(set(v['lights'])-active),review_criteria=[{k:r[k] for k in ('id','axis','scale','regions','sources','reference_relations','dimensions','critical','review')} for r in ordered],
             anchor_review=g['anchors'],guide_status='authored_spec_only' if g['guide'] else 'not_requested',
             status='plan_only')
    p['control_packet']={'status':'plan_only','target_regions':[dict(r) for r in v['regions'].values()],
                         'lights':[dict(l) for l in v['lights'].values()], 'active_light_ids':sorted(active), 'withheld_light_ids':sorted(set(v['lights'])-active), 'pending_light_evidence':pending, 'relationships':ordered,
                         'anchors':g['anchors'],'guide_binding':'not_bound',
                         'permissions':{'protected':st['protected'],'changes':st['changes']}}
    if 'knowledge_refs' in g:
        from knowledge_base import metadata
        p['knowledge']=metadata(g)
        p['control_packet']['knowledge']=p['knowledge']
    p['notes']=p.get('notes',[])+['Graph binding is structural, not proof that natural language encodes the relationship. Review full target state and actual submitted input.','A guide is not generated or consumed by compile. Never imply a model supports a guide just because the file exists.']
    return p


def delivery_check(p, actual):
    if p.get('detail')!='visual_engine' or not isinstance(actual,str): fail('current graph plan and actual text required')
    expected=p.get('prompt')
    if expected is None: expected='\n'.join(p.get('grade_actions',[]))
    if not string(expected) or text_hash(expected)!=p.get('delivery_sha256'): fail('plan delivery hash mismatch')
    h=text_hash(actual)
    return {'status':'text_matches' if h==p['delivery_sha256'] else 'text_mismatch','actual_sha256':h,'expected_sha256':p['delivery_sha256'],
            'note':'Only supplied text equality. A copied or reconstructed prompt is not a tool receipt.'}



def check_guide_execution(g,e,base,issues):
    """Record-level binding check, not provider attestation. Old no-guide records remain valid."""
    info=e.get('guide_execution')
    if info is None:
        if g['guide'] is not None: issues.append('authored guide requires explicit used/not_used execution record')
        return
    exact(info,{'status','reason','manifest','bindings'}|({'color_manifest'} if isinstance(info,dict) and 'color_manifest' in info else set()),'guide_execution')
    if not string(info['reason']) or info['status'] not in ('not_used','used'):
        issues.append('guide execution unresolved');return
    if info['status']=='not_used':
        if info['manifest'] is not None or info['bindings']!=[] or info.get('color_manifest') is not None: issues.append('unused guide cannot claim condition bindings')
        return
    if g['guide'] is None: issues.append('guide use claimed without authored guide');return
    if not verify_file(info['manifest'],'guide manifest',base,issues,True):return
    mp=record_path(info['manifest'],base); manifest=read_json(mp)
    if manifest.get('graph_sha256')!=graph_hash(g) or manifest.get('status')!='authored_target_guide_not_executed':
        issues.append('guide manifest not bound to current graph');return
    entries=[manifest['value_guide'],manifest['known_mask'],*manifest['regions']]
    allowed={x['path']:x['sha256'] for x in entries}
    color_record=info.get('color_manifest')
    if color_record is not None:
        if not verify_file(color_record,'color guide manifest',base,issues,True): return
        cp=record_path(color_record,base); cm=read_json(cp)
        if cp.resolve().parent!=mp.resolve().parent or cm.get('graph_sha256')!=graph_hash(g) or cm.get('value_manifest_sha256')!=file_hash(mp) or cm.get('status')!='authored_display_color_guide_not_executed':
            issues.append('color manifest not bound to graph and neutral guide'); return
        entry=cm.get('color_guide')
        if not isinstance(entry,dict) or entry.get('path')!='color-guide.png':
            issues.append('invalid color guide asset record'); return
        if not verify_file(entry,'color guide asset',cp.parent,issues,True): return
        allowed[entry['path']]=entry['sha256']
    bindings=info['bindings']
    if not isinstance(bindings,list) or not bindings: issues.append('used guide needs actual condition bindings');return
    seen=set()
    for b in bindings:
        exact(b,('asset','sha256','input_slot','binding_evidence'),'guide binding')
        asset=b['asset']
        if asset in seen or asset not in allowed or b['sha256']!=allowed.get(asset) or not string(b['input_slot']) or not string(b['binding_evidence']):
            issues.append('invalid guide condition binding');continue
        seen.add(asset)
        verify_file({'path':asset,'sha256':b['sha256']},'guide asset '+asset,mp.parent,issues,True)
    # A record claiming use must document every guide asset actually submitted; a mask-only
    # route is permitted if the real adapter takes masks rather than a value image.


def review_graph(g,review,graph_base=Path('.'),review_base=Path('.')):
    """Eligibility check only: does not assess image aesthetics or attest provider provenance."""
    p=compile_graph(g,graph_base); st=g['state']; issues=[]
    try:
        exact(review,('version','graph_sha256','legacy_review','execution','relations','anchors','transfer_checks'),'review')
        if review['version']!=VERSION or review['graph_sha256']!=p['graph_sha256']: fail('review not bound to this graph')
        legacy=review['legacy_review']; result=legacy_gate(legacy,review_base);issues.extend(result['issues'])
        try:
            if read_json(record_path(legacy['state'],review_base))!=st:issues.append('legacy state differs from graph')
        except (KeyError,TypeError,ValueError,OSError):issues.append('actual state file unavailable')
        cand=legacy.get('candidate') if isinstance(legacy,dict) else None
        output_hash=verify_file(cand,'candidate image',review_base,issues,True)
        if output_hash and st['medium']!='video':
            try:
                from PIL import Image
                with Image.open(record_path(cand,review_base)) as im:
                    im.verify()
            except (OSError,ValueError,ImportError,TypeError):issues.append('candidate is not a verifiable still image')
        if output_hash and g['transfer'] and output_hash==g['transfer']['signature']['source']['sha256']:issues.append('candidate equals the light-color source image')
        if output_hash and isinstance(legacy,dict):
            for key in ('original','baseline'):
                old=legacy.get(key)
                if isinstance(old,dict) and old.get('sha256')==output_hash:issues.append('candidate is identical to '+key+'; no new result')
        e=review['execution']; keys={'status','tool','input_record','submitted_text','reference_ids','output_sha256'}
        exact(e,keys|({'guide_execution'} if isinstance(e,dict) and 'guide_execution' in e else set()),'execution')
        check_guide_execution(g,e,review_base,issues)
        if e['status']!='executed' or not string(e['tool']):issues.append('actual executed tool and receipt required')
        verify_file(e['input_record'],'provider input record',review_base,issues,True)
        if verify_file(e['submitted_text'],'actual submitted text',review_base,issues,True):
            if delivery_check(p,record_path(e['submitted_text'],review_base).read_text(encoding='utf-8'))['status']!='text_matches':issues.append('actual text differs from compiled delivery')
        if not isinstance(e['reference_ids'],list) or not all(ident(x) for x in e['reference_ids']) or len(set(e['reference_ids']))!=len(e['reference_ids']) or set(e['reference_ids'])!={r['id'] for r in p['input_references']}:issues.append('actual attached reference IDs mismatch')
        if not output_hash or e['output_sha256']!=output_hash:issues.append('tool output hash mismatch')
        for name,expected in [('relations',{r['id'] for r in g['relations']}),('anchors',{a['id'] for a in g['anchors']}),('transfer_checks',set(GATES) if g['transfer'] else set())]:
            q=review[name]
            if not isinstance(q,dict) or set(q)!=expected:issues.append(name+': exact visual review IDs required');continue
            for k,v in q.items():
                if not isinstance(v,dict) or v.get('status')!='pass' or not string(v.get('evidence')):issues.append(name+': '+k+' not evidenced as pass')
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:issues.append(str(exc))
    return {'decision':'eligible_for_human_approval' if not issues else 'not_eligible','issues':issues,'visual_validation':'not_performed',
            'note':'Consistency of records and files only. Provider provenance, actual guide binding, numerical diagnostics and human visual review must be independently checked. Never auto-promote a baseline.'}


def validate_guide(g,regions,st,base):
    exact(g,('frame','width','height','layout_basis','layers'),'guide')
    if g['frame']!='target_design' or not string(g['layout_basis']): fail('guide must be explicitly authored in target coordinates')
    if st['path'] not in ('generate','transfer') or st['medium']=='video' or any(r['role']=='source' for r in st['references']):
        fail('this guide exporter is only for a new still scene; protected edits need real aligned target masks')
    w,h=g['width'],g['height']
    if type(w) is not int or type(h) is not int or not 64<=w<=2048 or not 64<=h<=2048 or w*h>2500000: fail('guide size must be bounded')
    if not isinstance(g['layers'],list) or not 1<=len(g['layers'])<=32: fail('guide layers required (1-32)')
    seen=set(); orders=set()
    for x in g['layers']:
        exact(x,('region','priority','shape','level'),'guide layer')
        rid=x['region']; order=x['priority']
        if not ident(rid) or rid not in regions or rid in seen: fail('guide layer needs unique known target role')
        if type(order) is not int or order in orders: fail('explicit unique overlay priorities required')
        seen.add(rid); orders.add(order)
        sh=x['shape']
        if not isinstance(sh,dict): fail('shape required')
        if set(sh)=={'polygon'}:
            pts=sh['polygon']
            if not isinstance(pts,list) or not 3<=len(pts)<=100 or not all(isinstance(p,list) and len(p)==2 and all(unit(n) for n in p) for p in pts): fail('normalized polygon required')
            if abs(sum(p[0]*q[1]-p[1]*q[0] for p,q in zip(pts,pts[1:]+pts[:1])))<1e-6: fail('degenerate polygon')
        elif set(sh)=={'mask','sha256'}:
            if not string(sh['mask']) or file_hash(base/sh['mask'])!=sh['sha256']: fail('target mask missing or changed')
            from PIL import Image
            with Image.open(base/sh['mask']) as im:
                if im.size!=(w,h) or getattr(im,'n_frames',1)!=1: fail('target mask must match guide dimensions')
                if im.mode not in ('L','1'): fail('target mask must be grayscale/binary')
        else: fail('choose a polygon or actual grayscale mask with hash')
        lev=x['level']
        if unit(lev): continue
        exact(lev,('from','to','levels'),'gradient')
        for k in ('from','to','levels'):
            if not isinstance(lev[k],list) or len(lev[k])!=2 or not all(unit(n) for n in lev[k]): fail('gradient needs two normalized points and two L levels')
        if lev['from']==lev['to']: fail('degenerate gradient')


def export_guide(g,outdir,base=Path('.')):
    """Render authored target-space masks and a neutral display-value guide, not light maps."""
    import numpy as np
    from PIL import Image, ImageDraw
    v=validate_graph(g,base); spec=g['guide']
    if spec is None: fail('no authorized target design guide')
    w,h=spec['width'],spec['height']; layers=sorted(spec['layers'],key=lambda x:x['priority'])
    lab=np.zeros((h,w),np.float32); owner=np.zeros((h,w),np.int16)
    yy,xx=np.mgrid[0:h,0:w]; xx=xx/max(1,w-1); yy=yy/max(1,h-1)
    for i,x in enumerate(layers,1):
        sh=x['shape']; lev=x['level']
        if 'polygon' in sh:
            im=Image.new('L',(w,h)); ImageDraw.Draw(im).polygon([(round(px*(w-1)),round(py*(h-1))) for px,py in sh['polygon']],fill=255)
            m=np.asarray(im)>127
        else:
            with Image.open(base/sh['mask']) as im: m=np.asarray(im.convert('L'))>127
        if not m.any(): fail('empty authored target mask: '+x['region'])
        if unit(lev): lab[m]=lev
        else:
            ax,ay=lev['from']; bx,by=lev['to']; d=(bx-ax)**2+(by-ay)**2
            t=np.clip(((xx-ax)*(bx-ax)+(yy-ay)*(by-ay))/d,0,1)
            lab[m]=(lev['levels'][0]+(lev['levels'][1]-lev['levels'][0])*t)[m]
        owner[m]=i
    # Neutral OKLab L to linear sRGB (L^3), then standard sRGB OETF. Outside is unknown, not black light.
    y=lab.astype(np.float64)**3; enc=np.where(y<=.0031308,12.92*y,1.055*y**(1/2.4)-.055)
    gray=np.rint(np.clip(enc,0,1)*255).astype(np.uint8)
    known=owner>0
    if not known.any(): fail('no visible authored guide regions')
    if any(not (owner==i).any() for i in range(1,len(layers)+1)): fail('a guide region is fully hidden; revise visible-layer ordering')
    out=Path(outdir)
    if out.exists() and (not out.is_dir() or any(out.iterdir())): fail('guide output directory must be empty')
    out.mkdir(parents=True,exist_ok=True)
    # Use alpha to mark unknown areas; do not silently fill them with a lighting target.
    rgba=np.stack([gray,gray,gray,known.astype(np.uint8)*255],axis=-1)
    Image.fromarray(rgba,'RGBA').save(out/'value-guide.png')
    Image.fromarray(known.astype(np.uint8)*255,'L').save(out/'known-mask.png')
    assets=[]
    for i,x in enumerate(layers,1):
        name='region-'+x['region']+'.png'; m=owner==i
        Image.fromarray(m.astype(np.uint8)*255,'L').save(out/name)
        assets.append({'role':x['region'],'path':name,'sha256':file_hash(out/name),'fraction':float(m.mean())})
    manifest={'status':'authored_target_guide_not_executed','graph_sha256':graph_hash(g),'size':[w,h],
              'layout_basis':spec['layout_basis'],'known_fraction':float(known.mean()),'regions':assets,
              'value_guide':{'path':'value-guide.png','sha256':file_hash(out/'value-guide.png')},
              'known_mask':{'path':'known-mask.png','sha256':file_hash(out/'known-mask.png')},
              'limitations':['Designed display-referred neutral value guide; not inferred geometry, depth, normals, irradiance, BRDF, HDR or rendered illumination.','Visible masks use explicit overlay order; unknown areas are transparent, and no claim is made that the downstream model accepts alpha/masks.','Verify the actual tool adapter and target structure before binding any exported file. Do not send this guide as a depth map or a source-style image.']}
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    return manifest


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    for cmd in ('validate','compile','guide','impact'):
        q=sub.add_parser(cmd);q.add_argument('graph')
        if cmd=='guide':q.add_argument('outdir')
        if cmd=='impact':q.add_argument('light_id')
    q=sub.add_parser('delivery-check');q.add_argument('plan');q.add_argument('actual_text')
    q=sub.add_parser('review');q.add_argument('graph');q.add_argument('review')
    a=p.parse_args()
    try:
        if a.cmd=='delivery-check': out=delivery_check(read_json(a.plan),Path(a.actual_text).read_text(encoding='utf-8'))
        else:
            g=read_json(a.graph);b=Path(a.graph).resolve().parent
            if a.cmd=='validate':
                v=validate_graph(g,b);out={'status':'structure_valid_only','graph_sha256':graph_hash(g),'links':v['links'],'unassigned_lights':v['unassigned_lights']}
            elif a.cmd=='compile':out=compile_graph(g,b)
            elif a.cmd=='impact':out=impact_graph(g,a.light_id,b)
            elif a.cmd=='review':out=review_graph(g,read_json(a.review),b,Path(a.review).resolve().parent)
            else:out=export_guide(g,a.outdir,b)
        print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
        if a.cmd=='review' and out['decision']=='not_eligible': return 1
        if a.cmd=='delivery-check' and out['status']=='text_mismatch': return 1
        return 0
    except (ValueError,TypeError,KeyError,OSError,AttributeError,ImportError) as e:print(str(e),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
