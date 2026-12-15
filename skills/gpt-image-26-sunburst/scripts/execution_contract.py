#!/usr/bin/env python3
"""Freeze declared image intent, compile prompt variants, and gate native attempts.
No provider calls. Hashes protect consistency, not authenticity or visual truth.
"""
import argparse, json, sys
from pathlib import Path
from check_lab import ROOT, canonical_hash, file_hash, inside, require, unique_by
from check_record import check

KINDS=('scene','entity','relation','view','text','change','keep','exclude')
ARCHS=tuple('ABCDEF')
TASKS={'create','reference_create','edit','repair'}
ROLES={'base','identity','clothing','pose','composition','style','material','lighting','scene','reference'}
LABELS={'scene':'场景','entity':'主体','relation':'关系','view':'视角与构图','text':'画面文字','change':'修改','keep':'保留','exclude':'排除'}

def nonempty(x): return isinstance(x,str) and bool(x.strip())
def exact_keys(obj,keys,where):
    require(isinstance(obj,dict) and set(obj)==set(keys),where+': unexpected or missing fields')
def read_json(p): return json.loads(Path(p).read_text(encoding='utf-8'))

def validate_intent(intent,root=ROOT):
    exact_keys(intent,('id','task','purpose','original_request','criteria','clauses','sources','context_requirement','max_attempts','authorized','route'),'intent')
    for k in ('id','original_request'): require(nonempty(intent[k]),k+' required')
    require(intent['task'] in TASKS,'unsupported image task')
    require(intent['purpose'] in ('ordinary','exploratory','research'),'purpose invalid')
    require(intent['context_requirement'] in ('any','fresh_visible','verified_isolation'),'context requirement invalid')
    require(intent['route']=='native-chatgpt','third-party route prohibited')
    require(type(intent['authorized']) is bool,'authorization must be explicit boolean')
    require(type(intent['max_attempts']) is int and 1<=intent['max_attempts']<=2,'per-task attempt cap 1..2')
    edit=intent['task'] in ('edit','repair')
    probe={'case_id':intent['id'],'sample_id':'contract-probe','route':'native-chatgpt','model':None,'model_verified':False,'edit':edit,'baseline_id':None,'criteria':intent['criteria'],'observations':[]}
    check(probe)
    criteria={c['id']:c for c in intent['criteria']}
    clauses=unique_by(intent['clauses'],'id','clause'); require(bool(clauses),'empty clauses')
    covered=set()
    for c in clauses.values():
        exact_keys(c,('id','kind','entity','text','criteria_ids','observable'),'clause')
        require(c['kind'] in KINDS and nonempty(c['text']),'invalid clause')
        require(c['entity'] is None or nonempty(c['entity']),'entity label invalid')
        require(c['observable'] is None or nonempty(c['observable']),'observable must be text or null')
        require(isinstance(c['criteria_ids'],list) and all(nonempty(x) for x in c['criteria_ids']) and len(set(c['criteria_ids']))==len(c['criteria_ids']) and set(c['criteria_ids'])<=set(criteria),'clause criteria link invalid')
        covered.update(c['criteria_ids'])
    require({k for k,v in criteria.items() if v['importance']!='optional'}<=covered,'required criteria not mapped to prompt clauses')
    require(any(c['kind']=='scene' for c in clauses.values()),'scene clause required')
    if edit:
        require(any(c['kind']=='change' for c in clauses.values()) and any(c['kind']=='keep' for c in clauses.values()),'edit requires change and keep clauses')
        protected={k for k,v in criteria.items() if v['protected']}
        require(protected<=set(k for c in clauses.values() if c['kind']=='keep' for k in c['criteria_ids']),'protected criteria require keep clause')
    sources=unique_by(intent['sources'],'id','source'); paths=set(); hashes=set()
    for s in sources.values():
        exact_keys(s,('id','path','sha256','role'),'source')
        require(s['role'] in ROLES,'unknown source role')
        require(s['path'] not in paths and s['sha256'] not in hashes,'duplicate reference bytes or path; use one binding with explicit role description in clauses')
        source_path=inside(root,s['path'])
        require(not source_path.is_relative_to((root/'assets/quarantine').resolve()),'quarantined output cannot be a source')
        require(file_hash(source_path)==s['sha256'],'source file changed or hash mismatch')
        paths.add(s['path']); hashes.add(s['sha256'])
    nbase=sum(s['role']=='base' for s in sources.values())
    require((edit and nbase==1) or (not edit and nbase==0),'base required exactly once for edit only')
    if intent['task']=='create': require(not sources,'create cannot implicitly inherit references')
    if intent['task']=='reference_create': require(bool(sources),'reference_create requires explicit source')
    return canonical_hash(intent)

def choose(intent):
    # Fixed experimental selector, not an empirically established optimization.
    if intent['task'] in ('edit','repair','reference_create'): return 'E'
    if any(c['observable'] for c in intent['clauses']): return 'D'
    if len({c['entity'] for c in intent['clauses'] if c['entity']})>=2: return 'C'
    if any(c['kind']=='text' for c in intent['clauses']): return 'B'
    return 'A'

def compile_packet(intent,arch,root=ROOT):
    digest=validate_intent(intent,root); require(arch in ARCHS,'unknown architecture')
    selected=choose(intent) if arch=='F' else arch
    clauses=intent['clauses']; lines=[]
    # An adaptive arm may combine entity grouping and observable clauses.
    if arch=='F' and selected=='D' and len({c['entity'] for c in clauses if c['entity']})>=2:
        selected='C+D'
    # Keep original atomic clause text verbatim in all six arms. D adds separately
    # declared observable descriptions; reviewers must verify semantic equivalence.
    if selected=='A': lines=[' '.join(c['text'] for c in clauses)]
    elif selected=='B':
        for k in KINDS:
            group=[c['text'] for c in clauses if c['kind']==k]
            if group: lines += [LABELS[k]+'：']+group
    elif selected in ('C','C+D'):
        groups={}
        for c in clauses:
            group=groups.setdefault(c['entity'] or '整体与关系',[])
            group.append(c['text'])
            if selected=='C+D' and c['observable']: group.append(c['observable'])
        for entity,items in groups.items(): lines += [entity+'：']+items
    elif selected=='D':
        for c in clauses:
            lines.append(c['text'])
            if c['observable']: lines.append(c['observable'])
    elif selected=='E':
        priorities={c['id']:c['importance'] for c in intent['criteria']}
        groups={}
        for c in clauses:
            if c['kind']=='keep': title='保留条件'
            elif c['kind']=='exclude': title='排除条件'
            elif any(priorities[x]=='hard' for x in c['criteria_ids']): title='必须实现'
            elif any(priorities[x]=='material' for x in c['criteria_ids']): title='重要偏好'
            else: title='其他任务描述'
            groups.setdefault(title,[]).append(c['text'])
        for title,group in groups.items(): lines += [title+'：']+group
    prompt='\n'.join(lines)
    if any(c['kind']=='text' for c in clauses):
        prompt += '\n仅绘制明确指定的画面文字；说明、分组标题及引号不是额外的画面文字。'
    # Attachment roles are explicit in the intended instructions; paths, hashes,
    # IDs and QA data remain outside the visual prompt.
    if intent['sources']:
        role_names={'base':'编辑底图','identity':'身份','clothing':'服装','pose':'姿势','composition':'构图','style':'画风','material':'材质','lighting':'光色','scene':'场景','reference':'按任务描述使用'}
        prompt += '\n'+'\n'.join(f'第{i+1}张输入图：{role_names[s["role"]]}。' for i,s in enumerate(intent['sources']))
    packet={'intent_sha256':digest,'architecture':arch,'selected_architecture':selected,'prompt':prompt,'prompt_sha256':canonical_hash(prompt),'clause_ids':[c['id'] for c in clauses],'sources':intent['sources']}
    return packet

def preflight(intent,packet,context,root=ROOT):
    require(isinstance(packet,dict),'packet must be object')
    require(packet==compile_packet(intent,packet.get('architecture'),root),'packet differs from frozen compiler output')
    exact_keys(context,('visible_context','isolation_verified','isolation_evidence','source_delivery_supported','native_available'),'context')
    require(context['visible_context'] in ('fresh_visible','mixed','unknown'),'unknown context declaration')
    for k in ('isolation_verified','source_delivery_supported','native_available'): require(type(context[k]) is bool,k+' must be boolean')
    require(context['isolation_evidence'] is None or nonempty(context['isolation_evidence']),'invalid isolation evidence')
    require(not context['isolation_verified'] or nonempty(context['isolation_evidence']),'verified isolation needs evidence (attestation only)')
    blockers=[]
    if not intent['authorized']: blockers.append('not_authorized')
    if not context['native_available']: blockers.append('native_unavailable')
    if intent['sources'] and not context['source_delivery_supported']: blockers.append('source_delivery_unavailable')
    if intent['context_requirement'] in ('fresh_visible','verified_isolation') and context['visible_context']!='fresh_visible': blockers.append('fresh_turn_required')
    if intent['context_requirement']=='verified_isolation' and not context['isolation_verified']: blockers.append('isolation_not_auditable')
    return {'action':'block' if blockers else 'ready_to_request','blockers':blockers,'comparison_preconditions_only':True,'isolation_verified_attested':context['isolation_verified']}

def review_attempt(intent,packet,attempt,root=ROOT):
    require(isinstance(packet,dict),'packet must be object')
    require(packet==compile_packet(intent,packet.get('architecture'),root),'packet mismatch')
    exact_keys(attempt,('id','intent_sha256','prompt_sha256','status','context','actual_prompt','actual_sources','model_id','model_evidence','scope','output','qa','reason'),'attempt')
    require(nonempty(attempt['id']),'attempt id required')
    require(attempt['intent_sha256']==packet['intent_sha256'] and attempt['prompt_sha256']==packet['prompt_sha256'],'attempt not bound to frozen request')
    pf=preflight(intent,packet,attempt['context'],root)
    require(attempt['status'] in ('returned','error','unavailable','not_sent'),'invalid attempt status')
    if pf['action']=='block': require(attempt['status']=='not_sent','attempt made despite failed preflight')
    for k in ('actual_prompt','model_id','model_evidence','reason'): require(attempt[k] is None or nonempty(attempt[k]),k+' invalid')
    require((attempt['model_id'] is None and attempt['model_evidence'] is None) or (nonempty(attempt['model_id']) and nonempty(attempt['model_evidence'])),'model identity and evidence must be paired')
    actual=attempt['actual_sources']; require(actual is None or isinstance(actual,list),'actual sources invalid')
    if actual is not None:
        for s in actual:
            exact_keys(s,('id','path','sha256','role'),'actual source')
            require(file_hash(inside(root,s['path']))==s['sha256'],'actual source hash mismatch')
    provenance=[]
    if attempt['actual_prompt'] is None: provenance.append('final_prompt_unknown')
    elif attempt['actual_prompt']!=packet['prompt']: provenance.append('final_prompt_mismatch')
    if not attempt['context']['isolation_verified']: provenance.append('isolation_unknown')
    if actual is None: provenance.append('actual_sources_unknown')
    elif actual!=packet['sources']: provenance.append('actual_sources_mismatch')
    if attempt['model_id']!='gpt-image-2.6-sunburst' or not attempt['model_evidence']: provenance.append('target_identity_unverified')
    if attempt['status']!='returned':
        require(attempt['output'] is None and attempt['qa'] is None and attempt['scope']=='unknown' and nonempty(attempt['reason']),'non-return must have reason and no fabricated result')
        return {'fulfillment':'not_completed','action':'stop','fault':'X04','provenance':provenance,'comparison_eligible':False}
    out=attempt['output']; exact_keys(out,('path','sha256'),'output')
    require(file_hash(inside(root,out['path']))==out['sha256'],'returned output hash mismatch')
    require(attempt['scope'] in ('on_task','route_mismatch','unknown'),'invalid output scope')
    if attempt['scope']=='route_mismatch':
        require(out['path'].startswith('assets/quarantine/') and attempt['qa'] is None and nonempty(attempt['reason']),'off-task result must be quarantined, described, not scored as on-task')
        return {'fulfillment':'rejected','action':'handoff_fresh_turn','fault':'X01','provenance':provenance,'comparison_eligible':False}
    require(not out['path'].startswith('assets/quarantine/'),'quarantined output cannot be on-task or unknown')
    if attempt['scope']=='unknown' or attempt['qa'] is None:
        require(attempt['qa'] is None,'cannot score unknown task scope')
        return {'fulfillment':'pending','action':'stop','fault':'X04','provenance':provenance,'comparison_eligible':False}
    qa=attempt['qa']; require(qa['case_id']==intent['id'] and qa['sample_id']==attempt['id'] and qa['criteria']==intent['criteria'],'QA record not bound to intent/attempt')
    require(qa['route']==intent['route'] and qa['edit']==(intent['task'] in ('edit','repair')),'QA route/task mismatch')
    require(not qa['model_verified'] or (qa['model']==attempt['model_id'] and nonempty(attempt['model_evidence'])),'QA model verification unsupported')
    if qa['edit']:
        require(qa['baseline_id']==next(s['id'] for s in intent['sources'] if s['role']=='base'),'QA baseline does not match frozen base')
    if intent['purpose']!='ordinary': require(not qa.get('authorized_tradeoffs',[]),'no benchmark tradeoffs')
    result=check(qa); verdict=result['verdict']
    if attempt['model_id'] is not None and attempt['model_id']!='gpt-image-2.6-sunburst':
        return {'fulfillment':'pending','action':'stop','fault':'X02','provenance':provenance,'comparison_eligible':False}
    if actual is not None and actual!=packet['sources']:
        return {'fulfillment':'pending','action':'stop','fault':'X03','provenance':provenance,'comparison_eligible':False}
    if intent['sources'] and actual is None:
        return {'fulfillment':'pending','action':'stop','fault':'X03','provenance':provenance,'comparison_eligible':False}
    return {'fulfillment':verdict,'action':'deliver' if verdict=='accept' else 'review_or_targeted_repair' if verdict=='reject' else 'stop','fault':None,'provenance':provenance,'comparison_eligible':False,'note':'Record gate only; actual pixels and provenance attestations need independent review. Use check_trial for controlled study.'}

def audit_attempts(intent,packet,attempts,root=ROOT):
    require(isinstance(attempts,list) and len(attempts)<=intent['max_attempts'],'attempt budget exceeded')
    ids=set(); hashes=set(); reports=[]
    for a in attempts:
        require(a['id'] not in ids,'duplicate attempt id'); ids.add(a['id'])
        if a['output']:
            require(a['output']['sha256'] not in hashes,'duplicate returned image'); hashes.add(a['output']['sha256'])
        if reports: require(reports[-1]['action']=='review_or_targeted_repair','attempt after terminal action; off-task must move to fresh separate contract')
        reports.append(review_attempt(intent,packet,a,root))
    return {'attempts':reports,'remaining_budget':intent['max_attempts']-len(attempts),'comparison_eligible':False}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('operation',choices=['compile','preflight','audit']); p.add_argument('intent'); p.add_argument('--arch',choices=ARCHS,default='A'); p.add_argument('--context'); p.add_argument('--attempts'); a=p.parse_args()
    try:
        intent=read_json(a.intent); packet=compile_packet(intent,a.arch)
        result=packet if a.operation=='compile' else preflight(intent,packet,read_json(a.context)) if a.operation=='preflight' else audit_attempts(intent,packet,read_json(a.attempts))
        print(json.dumps(result,ensure_ascii=False,indent=2)); return 0
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as e:
        print(json.dumps({'error':str(e)},ensure_ascii=False),file=sys.stderr); return 1
if __name__=='__main__': sys.exit(main())
