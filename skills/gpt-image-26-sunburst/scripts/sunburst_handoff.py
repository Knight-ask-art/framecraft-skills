#!/usr/bin/env python3
"""Sunburst receiver for Light-Color Handoff 2.0 RC2.

Offline preparation, explicit review, preflight and receipt checks only. No image
calls, remote fetches, backend inspection, visual judgment or rule promotion.
Local manifests use the same integer-only digest utility, but are NOT wire records.
"""
import argparse
import json
from pathlib import Path
import re
import sys

import handoff_contract as hc
from check_record import check as host_qa

ROOT = Path(__file__).resolve().parent.parent
COMPILER = 'gpt-image-26-sunburst'
MODEL = 'gpt-image-2.6-sunburst'
INTERFACE = 'native-chatgpt'
CAPS = ('text', 'image_reference', 'edit_source', 'multiple_references', 'mask',
        'regional_guidance', 'reference_roles_native', 'exact_color_values', 'exact_locality')
DIMS = ('identity','anatomy','expression','geometry','framing','camera','intrinsic_color',
        'material','medium','light_field','shadow_geometry','value','color','output')
STRENGTH = ('hard','material','optional')
UNKNOWN = 'unknown'


def require(ok, msg):
    hc.need(ok, msg)


def text_ok(v):
    return isinstance(v, str) and bool(v.strip())


def fields(obj, names, name):
    require(type(obj) is dict and set(obj) == set(names), 'E_LOCAL_FIELDS: '+name)


def identifier(v):
    return isinstance(v,str) and bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,159}',v))


def read_text(path):
    return Path(path).read_bytes().decode('utf-8')


def save(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def verified_image(path, expected=None):
    p = Path(path)
    require(p.is_file(), 'E_LOCAL_IMAGE_MISSING: '+str(p))
    raw = p.read_bytes()
    digest = hc.sha(raw)
    require(expected is None or expected == digest, 'E_LOCAL_IMAGE_BYTES_CHANGED: '+str(p))
    try:
        from PIL import Image
        with Image.open(p) as im:
            require(getattr(im, 'n_frames', 1)==1, 'E_LOCAL_STILL_REQUIRED')
            im.verify()
        with Image.open(p) as im:
            im.load()
    except (ImportError, OSError, ValueError) as exc:
        raise ValueError('E_LOCAL_IMAGE_UNVERIFIABLE: '+str(exc)) from exc
    return digest


def quarantined(root=ROOT):
    return {hc.sha(p.read_bytes()) for p in (root/'assets/quarantine').glob('*') if p.is_file()}


def validate_design(h):
    hc.validate_handoff(h)
    ext=h.get('extensions',{})
    for name in ('lighting-design.causal-relations','lighting-design.comparison'):
        require(name not in ext or ext[name] is not None, 'E_RESERVED_EXTENSION_NULL: '+name)
    # Namespaces are opaque unless the neutral contract explicitly defines them.
    # Baseline, provenance and observations never become input roles.
    return h


def validate_host(h, host):
    fields(host, ('task_id','operation','medium','original_request','criteria','declared_changes'), 'host intent')
    require(host['task_id']==h['task']['id'] and host['operation']==h['task']['operation'] and host['medium']==h['task']['medium'], 'E_HOST_TASK_MISMATCH')
    require(text_ok(host['original_request']), 'E_HOST_REQUEST_MISSING')
    require(type(host['criteria']) is list and bool(host['criteria']), 'E_HOST_CRITERIA_MISSING')
    for c in host['criteria']:
        fields(c, ('id','requirement','importance','protected'), 'host criterion')
        require(identifier(c['id']), 'E_HOST_CRITERION_ID')
    edit = host['operation']=='edit'
    host_qa(dict(case_id=h['task']['id'],sample_id='validation-only',route=INTERFACE,
                 model=None,model_verified=False,edit=edit,baseline_id=None,
                 criteria=host['criteria'],observations=[]))
    ch=host['declared_changes']
    require(type(ch) is list and all(x in DIMS for x in ch) and len(ch)==len(set(ch)), 'E_HOST_CHANGE_DIMENSIONS')
    require(not set(ch)&{p['target'] for p in h['scope']['protected']}, 'E_HOST_LOCK_CONFLICT')
    if edit:
        require(set(ch)<=set(h['scope']['allowed_changes']), 'E_HOST_EDIT_SCOPE')
    return host


def capability(h, observed):
    """Translate *observed* interface facts, never API documentation by inference."""
    validate_design(h)
    fields(observed, ('interface','interface_evidence','model_id','model_version','model_evidence',
                      'capabilities','capability_evidence','trace','trace_evidence'), 'interface observation')
    require(observed['interface']==INTERFACE and text_ok(observed['interface_evidence']), 'E_NATIVE_INTERFACE_REQUIRED')
    mid=observed['model_id']; ver=observed['model_version']; ev=observed['model_evidence']
    require(mid in (None,MODEL), 'E_WRONG_MODEL: do not substitute')
    require((mid is None and ver is None and ev is None) or
            (mid==MODEL and text_ok(ev) and (ver is None or text_ok(ver))), 'E_MODEL_EVIDENCE')
    caps=observed['capabilities']; evidence=observed['capability_evidence']
    fields(caps, CAPS, 'capabilities')
    require(all(type(v) is bool or v==UNKNOWN for v in caps.values()), 'E_CAPABILITY_TRI_STATE')
    require(type(evidence) is dict and set(evidence)=={k for k,v in caps.items() if type(v) is bool}
            and all(text_ok(v) for v in evidence.values()), 'E_CAPABILITY_EVIDENCE_MISSING')
    trace=observed['trace']
    require(trace in ('unverifiable','partial','full'), 'E_TRACE_LEVEL')
    require((trace=='unverifiable' and observed['trace_evidence'] is None) or
            (trace!='unverifiable' and text_ok(observed['trace_evidence'])), 'E_TRACE_EVIDENCE')
    basis=json.dumps({'interface_evidence':observed['interface_evidence'], 'model_evidence':ev,
                      'capability_evidence':evidence,'trace_evidence':observed['trace_evidence'],
                      'note':'Operator-attested observations only; not provider authentication. Receiver maps ordinary text and explicit local still-image references; native spatial controls are not implemented.'},
                     ensure_ascii=False,sort_keys=True)
    offer=hc.seal({'protocol':hc.RECORD,'kind':'capability','handoff_id':h['handoff_id'],
                   'compiler_id':COMPILER,'interface':INTERFACE,'model':mid or UNKNOWN,'model_version':ver,
                   'capabilities':caps,'trace':trace,'basis':basis},'record_id')
    hc.validate_record(h,offer,'capability')
    return offer


def _omit(oid, reason, support=UNKNOWN):
    return dict(id=oid,support=support,disposition='omitted',method='none',excerpt=None,reference_ids=[],note=reason)


def _text_map(oid, phrase, native=False):
    return dict(id=oid,support='native' if native else 'translated',disposition='mapped',method='text',
                excerpt=phrase,reference_ids=[],note='Prepared visible text only; semantic coverage and actual submission not established.')


def _reference(r, mapped, method='none', support=UNKNOWN, note='Unavailable'):
    return dict(id=r['id'],asset_id=r['asset_id'],role=r['role'],support=support,
                disposition='mapped' if mapped else 'omitted',method=method,note=note)


def asset_plan(h, caps, paths, reauth, root=ROOT):
    refs=hc.keyed(h['references'],'references')
    require(type(paths) is dict and set(paths)<=set(refs) and all(text_ok(p) for p in paths.values()), 'E_ASSET_MAP')
    # Verify every explicitly supplied local path; never read locator/URL fields.
    hc.check_assets(h,paths)
    denied=quarantined(root)
    for rid,p in paths.items():
        dg=verified_image(p,refs[rid]['asset_id'])
        require(dg not in denied and not Path(p).resolve().is_relative_to((root/'assets/quarantine').resolve()), 'E_QUARANTINED_REFERENCE: '+rid)
    cmp=hc.comparison_contract(h)
    fields(reauth, ('handoff_id','reference_approvals'), 'baseline reauthorization')
    require(reauth['handoff_id']==h['handoff_id'], 'E_STALE_BASELINE_AUTH')
    approved=reauth['reference_approvals']
    collisions={r['id'] for r in refs.values() if cmp and cmp['asset_id'] is not None and r['asset_id']==cmp['asset_id']}
    require(type(approved) is dict and set(approved)<=collisions and all(text_ok(x) for x in approved.values()), 'E_BASELINE_REAUTHORIZATION')
    candidates={}; result={}
    for rid,r in refs.items():
        cap='edit_source' if r['role']=='source' else 'image_reference'
        reason=None; support=UNKNOWN
        if rid in collisions and rid not in approved: reason='Comparison-only asset requires explicit reauthorization under this input binding/new handoff.'
        elif 'binding' in r: reason='Native mask/regional mapping is not implemented in this receiver; do not substitute a soft reference.';support='unsupported'
        elif r['requires_native_role'] and not (r['role']=='source' and caps['reference_roles_native'] is True):
            reason='Native role binding unavailable in this adapter; semantic reference roles are not native roles.';support='unsupported'
        elif caps[cap] is not True: reason='Actual interface capability '+cap+' is not established.';support='unsupported' if caps[cap] is False else UNKNOWN
        elif r['asset_id'] is None or rid not in paths: reason='Required/optional asset bytes not explicitly available locally.'
        if reason: result[rid]=_reference(r,False,support=support,note=reason)
        else: candidates[rid]=r
    # A source is attached first, and repeated bytes are attached once with all
    # independently declared roles. Prefer required assets to optional ones.
    if caps['multiple_references'] is not True:
        hard=list(dict.fromkeys(r['asset_id'] for r in candidates.values() if r['required']))
        if len(hard)>1:
            for rid,r in candidates.items(): result[rid]=_reference(r,False,note='Multiple distinct required images, but multiple-input capability not established.')
            candidates={}
        else:
            selected=hard[0] if hard else next((r['asset_id'] for r in candidates.values()),None)
            for rid,r in list(candidates.items()):
                if r['asset_id']!=selected:
                    result[rid]=_reference(r,False,note='Optional distinct image omitted: multiple-input capability not established.'); del candidates[rid]
    order=sorted(candidates, key=lambda rid:refs[rid]['role']!='source')
    attachments=[]; by_hash={}
    for rid in order:
        r=refs[rid]; dg=r['asset_id']; method='edit_source' if r['role']=='source' else 'reference'
        result[rid]=_reference(r,True,method,'native' if method=='edit_source' else 'translated',
                               'Explicit local bytes checked. Planned binding only; actual input not verified.')
        if dg not in by_hash:
            a={'index':len(attachments)+1,'asset_id':dg,'path':paths[rid],'reference_ids':[]}
            by_hash[dg]=a;attachments.append(a)
        by_hash[dg]['reference_ids'].append(rid)
    return [result[x] for x in refs],attachments


LOCK_EN={'identity':'subject identity','anatomy':'anatomical structure','expression':'facial expression',
         'geometry':'shape and spatial structure','framing':'composition and framing','camera':'camera viewpoint and perspective',
         'intrinsic_color':'intrinsic object colors (not necessarily unchanged light-induced appearance)','material':'material identity and surface character',
         'medium':'the selected visual medium','light_field':'existing illumination relationships',
         'shadow_geometry':'existing shadow geometry','value':'existing tonal/value relationships','color':'existing color appearance',
         'output':'the specified output properties'}
LOCK_ZH={'identity':'主体身份','anatomy':'人体及肢体结构','expression':'原有表情','geometry':'形体及空间结构','framing':'构图与取景',
         'camera':'相机视角及透视','intrinsic_color':'物体固有色（不要求光照导致的表观颜色不变）','material':'材质身份与表面特征',
         'medium':'指定媒介','light_field':'原有光照关系','shadow_geometry':'原有阴影几何关系','value':'原有明度层级',
         'color':'原有色彩外观','output':'已指定的输出属性'}


def build(h,host,observed,paths,reauth=None,root=ROOT):
    """Create a sealed, pending draft. No accepted semantic review is synthesized."""
    validate_design(h);validate_host(h,host);offer=capability(h,observed);caps=offer['capabilities']
    if reauth is None: reauth={'handoff_id':h['handoff_id'],'reference_approvals':{}}
    paths={k:str(Path(v).resolve()) for k,v in paths.items()} if type(paths) is dict else paths
    refs,attachments=asset_plan(h,caps,paths,reauth,root)
    zh=bool(re.search(r'[\u3400-\u9fff]',host['original_request']))
    lock_names=LOCK_ZH if zh else LOCK_EN
    context=h['task']['context']; relations=hc.keyed(h['relations'],'relations')
    maps={}
    can_text=caps['text'] is True
    for c in context:
        maps[c['id']]=_text_map(c['id'],c['text']) if can_text else _omit(c['id'],'Text interface not established.')
    for rid,r in relations.items():
        req=set(r['requires'])
        # RC2 requires actual native methods with explicit spatial asset mappings.
        # This native ChatGPT text/reference receiver does NOT infer such controls.
        if 'region_binding' in r or req-{'text'}:
            reason='Native non-text control/structured guarantee not implemented in this receiver. No prose substitution.'
            maps[rid]=_omit(rid,reason,'unsupported')
        elif not can_text: maps[rid]=_omit(rid,'Text interface not established.')
        else: maps[rid]=_text_map(rid,r['fallback_text'],native='text' in req)
    for p in h['scope']['protected']:
        dim=p['target']; oid='lock:'+dim
        phrase=('保持'+lock_names[dim]+'，不得擅自改变。') if zh else ('Preserve '+lock_names[dim]+'.')
        maps[oid]=_text_map(oid,phrase) if can_text else _omit(oid,'Text interface not established.')
    # A dependent cannot be mapped if any prerequisite was omitted.
    edges=hc.causal_edges(h)
    while True:
        changed=False
        for dep,prereqs in edges.items():
            if maps[dep]['disposition']=='mapped' and any(maps[x]['disposition']!='mapped' for x in prereqs):
                maps[dep]=_omit(dep,'Required causal prerequisite not mapped.');changed=True
        if not changed: break
    lines=[]
    if can_text and h['task']['operation']!='analysis':
        if h['task']['operation']=='edit':
            lines.append('以明确绑定的编辑原图为底稿，只修改已授权的内容。' if zh else 'Edit the explicitly bound source image. Make only the authorized changes.')
        lines.append(('指定媒介：' if zh else 'Visual medium: ')+h['task']['medium'])
    # Stable obligations retained even if their identical visible phrases merge.
    for m in maps.values():
        if m['disposition']=='mapped' and m['excerpt'] not in lines: lines.append(m['excerpt'])
    binding_by_id=hc.keyed(h['references'],'references')
    role_zh={'source':'编辑底图','identity':'身份','structure':'结构','lighting':'光照','tone':'色调','material':'材质','style':'画风','guidance':'引导'}
    for a in attachments:
        for rid in a['reference_ids']:
            r=binding_by_id[rid]; role=role_zh[r['role']] if zh else r['role']
            lines.append((f'第{a["index"]}张输入图，指定用途（{role}）：' if zh else f'Input image {a["index"]}, authorized use ({role}): ')+r['use'])
    prompt='\n'.join(lines)
    if h['task']['scene_only']:
        reserved=('light-color-handoff/2.0','light-color-handoff-record/2.0','sunburst-handoff-local/1.0',
                  '"handoff_id":','"record_id":','"compiler_id":','"plan_id":','"gate_id":','"scope_alignment":')
        require(not any(x in prompt for x in reserved),'E_CONTROL_PLANE_LEAK: scene-only instruction')
    changes=set(host['declared_changes'])
    for rid,r in relations.items():
        if maps[rid]['disposition']=='mapped': changes.update(r['dimensions'])
    draft=hc.seal(dict(protocol=hc.RECORD,kind='compile',handoff_id=h['handoff_id'],compiler_id=COMPILER,
        capability_id=offer['record_id'],status='blocked',declared_changes=sorted(changes),mappings=list(maps.values()),
        references=refs,compiled_text_digest=hc.sha(prompt.encode('utf-8')),
        semantic_review={'status':'pending','reviewer':None,'note':'Independent per-obligation and host semantic review required.'},
        note='Prepared draft; no native invocation or capability certification.'),'record_id')
    result=hc.check_compile(h,offer,draft,prompt,paths)
    local=[]
    if not context and h['task']['operation']!='analysis': local.append('Missing host context: re-export authorized primary scene/edit clauses; no optical-only generation.')
    # Require native edit source or all required refs, even for partial plans.
    if not result['blockers'] and not local:
        draft=hc.seal(dict(draft,status='compiled'),'record_id')
        result=hc.check_compile(h,offer,draft,prompt,paths)
    manifest=hc.seal({'version':'sunburst-handoff-local/1.0','handoff_id':h['handoff_id'],
        'host_digest':hc.digest(host),'observation_digest':hc.digest(observed),'capability_id':offer['record_id'],
        'draft_compile_id':draft['record_id'],'text_digest':draft['compiled_text_digest'],
        'assets':paths,'baseline_reauthorization':reauth,'attachments':attachments,
        'local_blockers':local,'protocol_blockers':result['blockers'],'warnings':result['warnings']},'plan_id')
    return offer,draft,prompt,manifest


def bundle_load(directory,root=ROOT):
    d=Path(directory)
    h,host,observed,offer,draft,manifest=(hc.read(d/n) for n in ('handoff.json','host-intent.json','interface-observation.json','capability.json','compile.json','plan.json'))
    prompt=read_text(d/'compiled.txt')
    require(hc.seal(manifest,'plan_id')==manifest,'E_PLAN_TAMPERED')
    rebuilt=build(h,host,observed,manifest['assets'],manifest['baseline_reauthorization'],root)
    require(rebuilt==(offer,draft,prompt,manifest),'E_PLAN_REBUILD_MISMATCH')
    return h,host,observed,offer,draft,prompt,manifest


def _review_rows(rows, ids, label):
    require(type(rows) is list,'E_REVIEW_ROWS: '+label)
    by=hc.keyed(rows,label);require(set(by)==set(ids),'E_REVIEW_COVERAGE: '+label)
    for r in rows:
        fields(r,('id','status','evidence'),label)
        require(r['status'] in ('pass','fail','unknown') and text_ok(r['evidence']) and not r['evidence'].startswith('TEMPLATE ONLY'), 'E_REVIEW_EVIDENCE: '+label)
    return rows


def semantic_review(h,host,offer,draft,prompt,manifest,review):
    fields(review,('plan_id','draft_compile_id','reviewer','obligations','references','host_criteria','note'),'semantic review')
    require(review['plan_id']==manifest['plan_id'] and review['draft_compile_id']==draft['record_id'],'E_STALE_SEMANTIC_REVIEW')
    who=review['reviewer']; require(identifier(who) and who not in (COMPILER,h['scope']['owner'],'lighting-design','lighting-color'),'E_INDEPENDENT_REVIEWER_REQUIRED')
    require(text_ok(review['note']),'E_REVIEW_NOTE')
    rows=_review_rows(review['obligations'],hc.obligations(h),'obligations')+_review_rows(review['references'],[r['id'] for r in h['references']],'reference semantics')+_review_rows(review['host_criteria'],[c['id'] for c in host['criteria']],'host semantics')
    state='rejected' if any(r['status']=='fail' for r in rows) else 'pending' if any(r['status']=='unknown' for r in rows) or draft['status']!='compiled' else 'accepted'
    receipt=hc.seal(dict(draft,status='blocked' if state=='rejected' else draft['status'],
        semantic_review={'status':state,'reviewer':who,'note':review['note']+'; local review digest '+hc.digest(review)}),'record_id')
    hc.check_compile(h,offer,receipt,prompt,manifest['assets'])
    return receipt


def preflight(h,host,offer,comp,prompt,manifest,context):
    """A request gate based on real operator declarations, not submission."""
    fields(context,('plan_id','compile_id','user_authorized','authorization_evidence','native_available',
                   'visible_context','context_id','reference_delivery_supported','allow_unknown_backend','attempts_used','attempt_limit',
                   'previous_fault','previous_context_id','baseline_path'),'preflight context')
    require(context['plan_id']==manifest['plan_id'] and context['compile_id']==comp['record_id'],'E_STALE_AUTHORIZATION')
    for k in ('user_authorized','native_available','reference_delivery_supported','allow_unknown_backend'):
        require(type(context[k]) is bool,'E_CONTEXT_BOOLEAN: '+k)
    require(context['visible_context'] in ('fresh_visible','image_focused','mixed','unknown') and text_ok(context['context_id']),'E_CONTEXT')
    require(context['authorization_evidence'] is None or text_ok(context['authorization_evidence']),'E_AUTHORIZATION_EVIDENCE')
    require(type(context['attempts_used']) is int and type(context['attempt_limit']) is int and 1<=context['attempt_limit']<=2 and 0<=context['attempts_used']<=context['attempt_limit'],'E_ATTEMPT_BUDGET')
    require(context['previous_fault'] in ('none','off_task','visual_defect','tool_failure','unknown'),'E_PREVIOUS_FAULT')
    require(context['previous_context_id'] is None or text_ok(context['previous_context_id']),'E_PREVIOUS_CONTEXT')
    require((context['attempts_used']==0 and context['previous_fault']=='none' and context['previous_context_id'] is None) or
            (context['attempts_used']>0 and context['previous_fault']!='none' and text_ok(context['previous_context_id'])),
            'E_ATTEMPT_HISTORY: preserve the prior attempt/fault and total budget')
    result=hc.check_compile(h,offer,comp,prompt,manifest['assets'])
    blockers=list(manifest['local_blockers'])+list(result['blockers'])
    if comp['status']!='compiled' or comp['semantic_review']['status']!='accepted': blockers.append('Independent semantic acceptance missing.')
    if not context['user_authorized'] or not text_ok(context['authorization_evidence']): blockers.append('Actual user generation/edit authorization missing.')
    if not context['native_available']: blockers.append('Native image interface unavailable.')
    if offer['model']==UNKNOWN and not context['allow_unknown_backend']: blockers.append('Actual backend identity unknown; native exploratory execution not explicitly authorized.')
    if context['visible_context'] not in ('fresh_visible','image_focused'): blockers.append('Mixed/unknown context: use a separate image-only native turn.')
    if manifest['attachments'] and not context['reference_delivery_supported']: blockers.append('Planned image delivery not confirmed by actual interface.')
    if context['attempts_used']>=context['attempt_limit']: blockers.append('Attempt budget exhausted.')
    if context['previous_fault']=='off_task' and (context['visible_context']!='fresh_visible' or not context['previous_context_id'] or context['previous_context_id']==context['context_id']): blockers.append('Off-task fault requires a fresh image-only context, not another call in the same chat.')
    if context['previous_fault'] in ('tool_failure','unknown'): blockers.append('Resolve previous execution fault before submission.')
    if h['task']['operation']=='analysis': blockers.append('Analysis only; no rendering authorization.')
    cmp=hc.comparison_contract(h)
    baseline=context['baseline_path']
    if cmp:
        if cmp['asset_id'] is None or not text_ok(baseline): blockers.append('Sealed comparison baseline unbound or locally unavailable.')
        else: verified_image(baseline,cmp['asset_id'])
    elif baseline is not None:
        require(text_ok(baseline),'E_BASELINE_PATH')
        require(h['task']['operation']=='edit','E_UNSEALED_COMPARISON: designate baseline in new handoff')
        source=next(r for r in h['references'] if r['role']=='source')
        verified_image(baseline,source['asset_id'])
    return hc.seal({'version':'sunburst-handoff-gate/1.0','plan_id':manifest['plan_id'],'compile_id':comp['record_id'],
        'context_digest':hc.digest(context),'state':'blocked' if blockers else 'ready_to_request',
        'blockers':list(dict.fromkeys(blockers)),'warnings':result['warnings'],
        'actual_submission_verified':False,'provider_authenticated':False},'gate_id')


def execution_record(h,offer,comp,prompt,manifest,gate,observed):
    """Record a real observation. For unsubmitted plans, no input assertions."""
    fields(observed,('gate_id','status','request_trace','submitted_text_path','submitted_references',
                   'request_evidence','output_path','scope_alignment','scope_evidence','note',
                   'actual_interface','actual_model_id','actual_model_version','actual_model_evidence'),'execution observation')
    require(observed['gate_id']==gate['gate_id'] and gate['compile_id']==comp['record_id'] and gate['plan_id']==manifest['plan_id'],'E_STALE_EXECUTION_GATE')
    require(hc.seal(gate,'gate_id')==gate,'E_GATE_TAMPERED')
    status=observed['status'];require(status in ('returned','failed','not_submitted'),'E_EXECUTION_STATUS')
    require(text_ok(observed['note']) and text_ok(observed['scope_evidence']),'E_EXECUTION_EVIDENCE')
    require(observed['scope_alignment'] in ('on_task','off_task','unknown','not_applicable'),'E_SCOPE_ALIGNMENT')
    if status!='not_submitted':
        require(gate['state']=='ready_to_request','E_EXECUTION_BLOCKED')
        require(observed['actual_interface']==INTERFACE,'E_ACTUAL_INTERFACE_MISMATCH')
        actual_id=observed['actual_model_id']; actual_version=observed['actual_model_version']
        require((actual_id is None and actual_version is None and observed['actual_model_evidence'] is None) or
                (actual_id==MODEL and text_ok(observed['actual_model_evidence']) and (actual_version is None or text_ok(actual_version))),
                'E_ACTUAL_MODEL_UNKNOWN_OR_DIFFERENT: retain the observation separately; do not invent identity')
        require((actual_id or UNKNOWN)==offer['model'] and actual_version==offer['model_version'],
                'E_ACTUAL_MODEL_CHANGED: retain mismatch separately; never backdate capability offer')
    else:
        require(all(observed[k] is None for k in ('actual_interface','actual_model_id','actual_model_version','actual_model_evidence')),
                'E_NOT_SUBMITTED_ACTUAL_CLAIM')
    if status=='returned':
        require(observed['scope_alignment']!='not_applicable' and text_ok(observed['output_path']),'E_OUTPUT_MISSING')
        out=verified_image(observed['output_path'])
        require(out not in quarantined() or observed['scope_alignment']=='off_task','E_QUARANTINED_OUTPUT')
    else:
        require(observed['output_path'] is None and observed['scope_alignment']=='not_applicable','E_FALSE_OUTPUT')
        out=None
    actual_path=observed['submitted_text_path']
    submitted=hc.sha(Path(actual_path).read_bytes()) if actual_path is not None else None
    ex=hc.seal(dict(protocol=hc.RECORD,kind='execution',handoff_id=h['handoff_id'],compiler_id=COMPILER,
        compile_id=comp['record_id'],status=status,model=offer['model'],interface=offer['interface'],model_version=offer['model_version'],
        request_trace=observed['request_trace'],submitted_text_digest=submitted,submitted_references=observed['submitted_references'],
        output_asset_id=out,request_evidence=observed['request_evidence'],note=observed['note'],
        authorization='not_recorded' if status=='not_submitted' else 'user_authorized'),'record_id')
    result=hc.check_execution(h,offer,comp,ex,prompt,manifest['assets'])
    mapped={r['id']:(r['role'],r['asset_id']) for r in comp['references'] if r['disposition']=='mapped'}
    actual={r['id']:(r['role'],r['asset_id']) for r in ex['submitted_references']}
    inputs_confirmed=(actual==mapped)
    text_mismatch=(submitted is not None and submitted!=comp['compiled_text_digest'])
    audit=hc.seal({'version':'sunburst-handoff-execution/1.0','execution_id':ex['record_id'],'gate_id':gate['gate_id'],
         'observation_digest':hc.digest(observed),'scope_alignment':observed['scope_alignment'],'scope_evidence':observed['scope_evidence'],
         'quarantine_required':observed['scope_alignment']=='off_task','protocol_controlled_candidate':result['controlled_candidate'],
         'mapped_reference_submission_declared_complete':inputs_confirmed,'known_text_mismatch':text_mismatch,
         'model_specific_evidence_eligible':False,'automatic_promotion':False,'provider_receipt_verified':False},'audit_id')
    return ex,audit


def assess_visual(h,host,offer,comp,ex,prompt,manifest,audit,visual,host_review,output,baseline=None):
    """Combine protocol optical receipt and frozen host QA. Never score images."""
    require(hc.seal(audit,'audit_id')==audit and audit['execution_id']==ex['record_id'],'E_STALE_EXECUTION_AUDIT')
    require(audit['scope_alignment']=='on_task' and not audit['quarantine_required'],'E_OUTPUT_SCOPE_UNACCEPTABLE')
    require(not audit['known_text_mismatch'],'E_ACTUAL_TEXT_MISMATCH: keep the unexpected output as observation only')
    require(audit['mapped_reference_submission_declared_complete'],'E_ACTUAL_REFERENCES_UNCONFIRMED: hold protected/reference-dependent output')
    require(visual['reviewer'] not in (COMPILER,h['scope']['owner'],'lighting-design','lighting-color'),'E_VISUAL_REVIEWER_INDEPENDENCE')
    cmp=hc.comparison_contract(h)
    expected=None
    if not cmp and h['task']['operation']!='edit':
        require(visual['baseline'] is None and baseline is None,'E_UNSEALED_COMPARISON: rebuild design before comparison')
    if h['task']['operation']=='edit' and not cmp:
        # Without a designated historical best, actual source is the only
        # permitted preservation baseline. Do not assert historical comparison.
        expected=next(r['asset_id'] for r in h['references'] if r['role']=='source')
    result=hc.check_visual(h,offer,comp,ex,visual,prompt,output,manifest['assets'],expected,baseline)
    fields(host_review,('host_digest','output_asset_id','reviewer','observations','note','user_acceptance_evidence'),'host visual review')
    require(host_review['host_digest']==manifest['host_digest'] and host_review['output_asset_id']==ex['output_asset_id'],'E_STALE_HOST_VISUAL')
    require(identifier(host_review['reviewer']) and text_ok(host_review['note']),'E_HOST_REVIEWER')
    require((visual['user_acceptance']=='not_recorded' and host_review['user_acceptance_evidence'] is None) or
            (visual['user_acceptance'] in ('accepted','rejected') and text_ok(host_review['user_acceptance_evidence'])),
            'E_USER_ACCEPTANCE_EVIDENCE')
    qa=host_qa(dict(case_id=h['task']['id'],sample_id=ex['output_asset_id'],route=INTERFACE,model=offer['model'] if offer['model']!=UNKNOWN else None,
        model_verified=False,edit=h['task']['operation']=='edit',baseline_id=(visual['baseline'] or {}).get('asset_id'),criteria=host['criteria'],
        observations=host_review['observations'],authorized_tradeoffs=[]))
    # For a baseline asserted in a receipt, local bytes must be checked, even if
    # the upstream checker does not mandate bytes for an optional comparison.
    base_ok=(visual['baseline'] is None and not cmp and h['task']['operation']!='edit') or (result['baseline_bytes_verified'] and result['no_regression_declared'] is True)
    ordinary=(result['required_and_protections_declared_pass'] and result['output_bytes_verified'] and base_ok and
              qa['verdict']=='accept' and visual['user_acceptance']=='accepted')
    return {'protocol_result':result,'host_qa':qa,'baseline_gate':bool(base_ok),
            'ordinary_review_candidate':bool(ordinary),'strict_protocol_review_candidate':bool(ordinary and result['eligible_for_coordinator_review']),
            'model_specific_evidence_eligible':False,'automatic_promotion':False,
            'note':'Candidate from independently authored declarations and byte checks only. Actual visual judgment, user approval, provider trace and experimental evidence remain external.'}


def prepare_directory(hpath,hostpath,obspath,assetpath,out,reauthpath=None):
    h=hc.read(hpath);host=hc.read(hostpath);observed=hc.read(obspath);paths=hc.read(assetpath) if assetpath else {}
    # Relative local paths resolve against the supplied asset-map file, not URL locators.
    if assetpath and type(paths) is dict:
        base=Path(assetpath).resolve().parent
        paths={k:str((base/v).resolve()) if text_ok(v) else v for k,v in paths.items()}
    offer,draft,prompt,manifest=build(h,host,observed,paths,hc.read(reauthpath) if reauthpath else None)
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    # Preserve original design and observation bytes, not just their digests.
    for n,source in [('handoff.json',hpath),('host-intent.json',hostpath),('interface-observation.json',obspath)]:
        (out/n).write_bytes(Path(source).read_bytes())
    for n,obj in [('capability.json',offer),('compile.json',draft),('plan.json',manifest)]: save(out/n,obj)
    (out/'compiled.txt').write_bytes(prompt.encode('utf-8'))
    # Deliberately unusable as an accepted review until authored after inspection.
    def pending(ids):
        return [{'id':i,'status':'unknown','evidence':'TEMPLATE ONLY - replace after independent semantic inspection.'} for i in ids]
    save(out/'semantic-review-template.json',{'plan_id':manifest['plan_id'],'draft_compile_id':draft['record_id'],
        'reviewer':None,'obligations':pending(hc.obligations(h)),'references':pending([r['id'] for r in h['references']]),
        'host_criteria':pending([r['id'] for r in host['criteria']]),'note':'Template only; no actual review performed.'})
    return {'status':draft['status'],'semantic_review':'pending','directory':str(out),'plan_id':manifest['plan_id'],
            'blockers':manifest['protocol_blockers']+manifest['local_blockers'],'warnings':manifest['warnings'],'executed':False}


def _new_file(path,obj):
    p=Path(path)
    with p.open('x',encoding='utf-8') as f: f.write(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('prepare');q.add_argument('handoff');q.add_argument('host');q.add_argument('observation');q.add_argument('out');q.add_argument('--assets');q.add_argument('--baseline-reauthorization')
    q=sub.add_parser('review');q.add_argument('bundle');q.add_argument('semantic_review');q.add_argument('out')
    q=sub.add_parser('preflight');q.add_argument('bundle');q.add_argument('semantic_review');q.add_argument('context');q.add_argument('out')
    q=sub.add_parser('execution');q.add_argument('bundle');q.add_argument('semantic_review');q.add_argument('context');q.add_argument('observation');q.add_argument('out')
    q=sub.add_parser('visual');q.add_argument('bundle');q.add_argument('semantic_review');q.add_argument('context');q.add_argument('observation');q.add_argument('visual');q.add_argument('host_review');q.add_argument('output');q.add_argument('--baseline')
    a=p.parse_args()
    try:
        if a.cmd=='prepare': result=prepare_directory(a.handoff,a.host,a.observation,a.assets,a.out,a.baseline_reauthorization)
        else:
            h,host,_,offer,draft,prompt,manifest=bundle_load(a.bundle)
            comp=semantic_review(h,host,offer,draft,prompt,manifest,hc.read(a.semantic_review))
            if a.cmd=='review': _new_file(a.out,comp);result=comp
            else:
                context=hc.read(a.context); gate=preflight(h,host,offer,comp,prompt,manifest,context)
                if a.cmd=='preflight': _new_file(a.out,gate);result=gate
                else:
                    ex,audit=execution_record(h,offer,comp,prompt,manifest,gate,hc.read(a.observation))
                    if a.cmd=='execution':
                        d=Path(a.out);d.mkdir(parents=True,exist_ok=False);save(d/'execution.json',ex);save(d/'execution-audit.json',audit);result={'execution':ex,'audit':audit}
                    else: result=assess_visual(h,host,offer,comp,ex,prompt,manifest,audit,hc.read(a.visual),hc.read(a.host_review),a.output,a.baseline)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 1 if (result.get('status')=='blocked' or result.get('state')=='blocked' or
                     (a.cmd=='review' and result['semantic_review']['status']!='accepted') or
                     (a.cmd=='visual' and not result['ordinary_review_candidate'])) else 0
    except (ValueError,TypeError,KeyError,AttributeError,OSError) as exc:
        print(json.dumps({'status':'blocked','error':str(exc),'executed':False},ensure_ascii=False),file=sys.stderr);return 2


if __name__=='__main__': sys.exit(main())
