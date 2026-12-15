#!/usr/bin/env python3
"""Local RC2 session journal. No generation, provider authentication or visual scoring."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import uuid

import handoff_contract as hc
import sunburst_handoff as s

VERSION = 'sunburst-session/1.0'
BUNDLE_FILES = ('handoff.json','host-intent.json','interface-observation.json',
                'capability.json','compile.json','plan.json','compiled.txt')


def require(ok, message):
    hc.need(ok, message)


def put(directory, name, value):
    s.save(directory/name, value)


def sha_file(path):
    return hc.sha(path.read_bytes())


def files_at(directory):
    files = {}
    for p in sorted(directory.rglob('*')):
        require(not p.is_symlink(), 'E_SESSION_SYMLINK')
        if p.is_file() and p != directory/'event.json':
            files[p.relative_to(directory).as_posix()] = sha_file(p)
    return files


def capture_image(source, target, expected=None):
    digest = s.verified_image(source, expected)
    shutil.copyfile(source, target)
    require(s.verified_image(target, digest) == digest, 'E_CAPTURE_CHANGED')
    return digest


def _read_session(path):
    p=Path(path)
    require(p.is_dir() and not p.is_symlink(), 'E_SESSION_PATH')
    h=hc.read(p/'session.json')
    s.fields(h, ('version','handoff_id','host_digest','task_id','attempt_limit','nonce','session_id'), 'session header')
    require(h['version']==VERSION and isinstance(h['nonce'],str) and len(h['nonce'])==32 and hc.seal(h,'session_id')==h, 'E_SESSION_HEADER')
    require(type(h['attempt_limit']) is int and 1<=h['attempt_limit']<=2,'E_SESSION_BUDGET')
    events=[]; prev=h['session_id']; state='new'; used=0; attempt=None; fault='none'; last_context=None
    seen=set(); rejected=set(); accepted=None
    for i,d in enumerate(sorted((p/'events').iterdir()),1):
        require(d.is_dir() and not d.is_symlink() and d.name==f'{i:04d}', 'E_SESSION_EVENT_SEQUENCE')
        e=hc.read(d/'event.json')
        s.fields(e, ('version','session_id','index','previous','kind','attempt','data','files','event_id'), 'session event')
        require(e['version']==VERSION and e['session_id']==h['session_id'] and e['index']==i and e['previous']==prev and hc.seal(e,'event_id')==e,'E_SESSION_CHAIN')
        require(e['files']==files_at(d),'E_SESSION_ARTIFACT_CHANGED')
        k=e['kind']; data=e['data']
        if k=='reserve':
            require(state in ('new','retryable') and used<h['attempt_limit'] and e['attempt']==used+1,'E_SESSION_TRANSITION_RESERVE')
            used+=1; attempt=e['attempt']; state='reserved'; last_context=data['context_id']
        elif k=='record':
            require(state=='reserved' and e['attempt']==attempt,'E_SESSION_TRANSITION_RECORD')
            digest=data['output_asset_id']
            if digest is not None:
                require(digest not in seen,'E_SESSION_DUPLICATE_OUTPUT');seen.add(digest)
            state=data['next_state']; fault=data['fault']
            require(state in ('awaiting_visual','retryable','stopped'),'E_SESSION_RECORD_STATE')
            if digest and state!='awaiting_visual': rejected.add(digest)
        elif k=='incident':
            require(state=='reserved' and e['attempt']==attempt,'E_SESSION_TRANSITION_INCIDENT')
            if data['output_asset_id'] is not None: rejected.add(data['output_asset_id']);seen.add(data['output_asset_id'])
            state='stopped';fault='unknown'
        elif k=='visual':
            require(state in ('awaiting_visual','held') and e['attempt']==attempt,'E_SESSION_TRANSITION_VISUAL')
            require(data['output_asset_id'] in seen,'E_SESSION_VISUAL_ASSET')
            state=data['next_state'];fault=data['fault']
            require(state in ('candidate','held','retryable','stopped'),'E_SESSION_VISUAL_STATE')
            if state in ('retryable','stopped'): rejected.add(data['output_asset_id'])
            if state=='candidate': accepted=data['output_asset_id']
        else: raise ValueError('E_SESSION_EVENT_KIND')
        prev=e['event_id'];events.append((d,e))
    return h,events,dict(state=state,attempts_used=used,attempt_limit=h['attempt_limit'],
        previous_fault=fault,previous_context_id=last_context,head=prev,
        rejected_assets=sorted(rejected),seen_assets=sorted(seen),review_candidate_asset_id=accepted,
        provider_authenticated=False,model_specific_evidence_eligible=False,automatic_promotion=False)


@contextmanager
def locked(path):
    p=Path(path)
    lock=p/'.writer-lock'
    try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError: raise ValueError('E_SESSION_BUSY_OR_CRASH: inspect prior journal and reconcile before removing stale lock')
    try:
        os.write(fd,str(os.getpid()).encode('ascii'));os.close(fd)
        require(not any(p.glob('.pending-*')), 'E_SESSION_PENDING_CRASH: inspect and reconcile incomplete event before continuing')
        yield
    finally:
        lock.unlink(missing_ok=True)


@contextmanager
def transaction(path, h, events, kind, attempt):
    p=Path(path); index=len(events)+1
    temp=Path(tempfile.mkdtemp(prefix='.pending-',dir=p))
    data={}
    try:
        yield temp,data
        previous=events[-1][1]['event_id'] if events else h['session_id']
        event=hc.seal(dict(version=VERSION,session_id=h['session_id'],index=index,previous=previous,
            kind=kind,attempt=attempt,data=data,files=files_at(temp)),'event_id')
        put(temp,'event.json',event)
        dest=p/'events'/f'{index:04d}'
        require(not dest.exists(),'E_SESSION_EVENT_EXISTS')
        temp.rename(dest)
    finally:
        if temp.exists(): shutil.rmtree(temp)


def init(path,bundle,limit=2):
    require(type(limit) is int and 1<=limit<=2,'E_SESSION_BUDGET')
    h,host,*_=s.bundle_load(bundle)
    p=Path(path);p.mkdir(parents=True,exist_ok=False);(p/'events').mkdir()
    header=hc.seal(dict(version=VERSION,handoff_id=h['handoff_id'],host_digest=hc.digest(host),
        task_id=h['task']['id'],attempt_limit=limit,nonce=uuid.uuid4().hex),'session_id')
    put(p,'session.json',header)
    return dict(session_id=header['session_id'],state='new',attempt_limit=limit,executed=False)


def _check_frozen(header,h,host):
    require(header['handoff_id']==h['handoff_id'] and header['host_digest']==hc.digest(host),'E_SESSION_INTENT_CHANGED: new design requires explicit coordinator review and budget carryover')


def reserve(path,bundle,review,context):
    with locked(path):
        header,events,st=_read_session(path)
        require(st['state'] in ('new','retryable'),'E_SESSION_NOT_READY: '+st['state'])
        h,host,observed,offer,draft,prompt,m=s.bundle_load(bundle)
        _check_frozen(header,h,host)
        comp=s.semantic_review(h,host,offer,draft,prompt,m,review)
        # Check caller's declared history against the journal, never reset it.
        require(context.get('attempts_used')==st['attempts_used'] and context.get('attempt_limit')==st['attempt_limit'] and context.get('previous_fault')==st['previous_fault'] and context.get('previous_context_id')==st['previous_context_id'],'E_SESSION_HISTORY_MISMATCH')
        require(not set(st['rejected_assets'])&{a['asset_id'] for a in m['attachments']},'E_SESSION_REJECTED_INPUT')
        gate=s.preflight(h,host,offer,comp,prompt,m,context)
        if gate['state']!='ready_to_request': return {'state':'blocked','blockers':gate['blockers'],'attempts_used':st['attempts_used'],'executed':False}
        require(not set(st['rejected_assets'])&{s.verified_image(context['baseline_path'])} if context['baseline_path'] else True,'E_SESSION_REJECTED_BASELINE')
        require(not context['baseline_path'] or s.verified_image(context['baseline_path']) not in s.quarantined(),'E_SESSION_QUARANTINED_BASELINE')
        n=st['attempts_used']+1
        with transaction(path,header,events,'reserve',n) as (d,data):
            b=d/'bundle';b.mkdir()
            for name in BUNDLE_FILES: shutil.copyfile(Path(bundle)/name,b/name)
            put(d,'semantic-review.json',review);put(d,'reviewed-compile.json',comp)
            put(d,'context.json',context);put(d,'gate.json',gate)
            # Keep exact local reference bytes, but do not rebind the original wire plan.
            assets=d/'inputs';assets.mkdir()
            for a in m['attachments']:
                capture_image(a['path'],assets/(str(a['index'])+'.image'),a['asset_id'])
            if context['baseline_path'] is not None:
                cmp=hc.comparison_contract(h)
                expected=cmp['asset_id'] if cmp else next(r['asset_id'] for r in h['references'] if r['role']=='source')
                capture_image(context['baseline_path'],d/'baseline.image',expected)
            # Rebuild from archived plan + current source paths before committing.
            require(s.bundle_load(b)==(h,host,observed,offer,draft,prompt,m),'E_SESSION_BUNDLE_CHANGED')
            data.update(context_id=context['context_id'],gate_id=gate['gate_id'],plan_id=m['plan_id'],compile_id=comp['record_id'])
        archive=Path(path)/'events'/f'{len(events)+1:04d}'
        return {'state':'reserved','attempt':n,'gate_id':gate['gate_id'],'attempts_remaining':header['attempt_limit']-n,'executed':False,
            'image_only_text_path':str(archive/'bundle'/'compiled.txt'),
            'planned_inputs':[dict(index=a['index'],asset_id=a['asset_id'],reference_ids=a['reference_ids'],path=str(archive/'inputs'/(str(a['index'])+'.image'))) for a in m['attachments']],
            'note':'One attempt reserved; no call performed. Deliver only image text and planned references. Do not submit again after uncertainty.'}


def _reservation(events):
    return next(d for d,e in reversed(events) if e['kind']=='reserve')


def _stored_plan(res):
    # Read archived data, then use archived input bytes for later receipt checks.
    b=res/'bundle'; h,host,observed,offer,draft,m=(hc.read(b/n) for n in ('handoff.json','host-intent.json','interface-observation.json','capability.json','compile.json','plan.json'))
    prompt=s.read_text(b/'compiled.txt');comp=hc.read(res/'reviewed-compile.json');gate=hc.read(res/'gate.json')
    snapshots={rid:str(res/'inputs'/(str(a['index'])+'.image')) for a in m['attachments'] for rid in a['reference_ids']}
    # Plan identity and all original paths remain sealed; only local validation
    # paths are substituted. Archived input role and content hashes are unchanged.
    checked=dict(m,assets=snapshots)
    return h,host,offer,comp,prompt,checked,gate


def record(path,observation):
    with locked(path):
        header,events,st=_read_session(path)
        require(st['state']=='reserved','E_SESSION_NO_OPEN_RESERVATION')
        res=_reservation(events);h,host,offer,comp,prompt,m,gate=_stored_plan(res)
        ex,audit=s.execution_record(h,offer,comp,prompt,m,gate,observation)
        digest=ex['output_asset_id'];require(digest is None or digest not in st['seen_assets'],'E_SESSION_DUPLICATE_OUTPUT: use incident to record duplicate return')
        if ex['status']!='returned': state='stopped';fault='tool_failure' if ex['status']=='failed' else 'unknown'
        elif audit['scope_alignment']=='off_task': state='retryable';fault='off_task'
        elif audit['scope_alignment']!='on_task' or audit['known_text_mismatch'] or not audit['mapped_reference_submission_declared_complete']: state='stopped';fault='unknown'
        else: state='awaiting_visual';fault='none'
        with transaction(path,header,events,'record',st['attempts_used']) as (d,data):
            put(d,'observation.json',observation);put(d,'execution.json',ex);put(d,'execution-audit.json',audit)
            if digest is not None: capture_image(observation['output_path'],d/'output.image',digest)
            if observation['submitted_text_path'] is not None:
                shutil.copyfile(observation['submitted_text_path'],d/'observed-text.txt')
                require(sha_file(d/'observed-text.txt')==ex['submitted_text_digest'],'E_SESSION_SUBMITTED_TEXT_CHANGED')
            data.update(next_state=state,fault=fault,output_asset_id=digest,execution_id=ex['record_id'])
        return _read_session(path)[2]


def incident(path,description,observation=None,output=None):
    """Preserve malformed/mismatched/uncertain return without inventing receipts."""
    require(s.text_ok(description),'E_SESSION_INCIDENT_REASON')
    with locked(path):
        header,events,st=_read_session(path);require(st['state']=='reserved','E_SESSION_NO_OPEN_RESERVATION')
        with transaction(path,header,events,'incident',st['attempts_used']) as (d,data):
            if observation is not None: put(d,'raw-observation.json',observation)
            digest=capture_image(output,d/'quarantined.image') if output else None
            data.update(description=description,output_asset_id=digest,receipt_validated=False)
        return _read_session(path)[2]


def visual(path,optical,host_review):
    with locked(path):
        header,events,st=_read_session(path);require(st['state'] in ('awaiting_visual','held'),'E_SESSION_VISUAL_NOT_READY')
        res=_reservation(events);h,host,offer,comp,prompt,m,gate=_stored_plan(res)
        d=next(d for d,e in reversed(events) if e['kind']=='record')
        ex=hc.read(d/'execution.json');audit=hc.read(d/'execution-audit.json')
        require(host_review.get('reviewer') not in (s.COMPILER,h['scope']['owner'],'lighting-design','lighting-color'),'E_SESSION_HOST_REVIEWER_INDEPENDENCE')
        base=res/'baseline.image'
        if not base.exists() and h['task']['operation']=='edit' and not hc.comparison_contract(h):
            rid=next(r['id'] for r in h['references'] if r['role']=='source');base=Path(m['assets'][rid])
        result=s.assess_visual(h,host,offer,comp,ex,prompt,m,audit,optical,host_review,d/'output.image',base if base.exists() else None)
        # A declared failure warrants a bounded retry; unknown or merely pending
        # approval does not. Explicit user rejection ends this session.
        required={r['id'] for r in h['relations'] if r['strength']=='required'}
        nonoptional={r['id'] for r in host['criteria'] if r['importance']!='optional'}
        defect=(result['host_qa']['verdict']=='reject' or any(r['status']=='fail' and r['id'] in nonoptional for r in host_review['observations']) or any(r['status']=='fail' and r['id'] in required for r in optical['relations']) or
                any(r['status']=='fail' for r in optical['protections']) or (optical['baseline'] or {}).get('comparison')=='worse')
        if optical['user_acceptance']=='rejected': state='stopped';fault='unknown'
        elif result['ordinary_review_candidate']: state='candidate';fault='none'
        elif defect: state='retryable';fault='visual_defect'
        else: state='held';fault='none'
        with transaction(path,header,events,'visual',st['attempts_used']) as (w,data):
            put(w,'optical-review.json',optical);put(w,'host-review.json',host_review);put(w,'joint-result.json',result)
            data.update(next_state=state,fault=fault,output_asset_id=ex['output_asset_id'],execution_id=ex['record_id'])
        return dict(_read_session(path)[2],joint_result=result)


def audit(path,expected_head=None):
    header,events,st=_read_session(path)
    require(expected_head is None or st['head']==expected_head,'E_SESSION_HEAD_MISMATCH: journal differs from external checkpoint')
    return dict(st,session_id=header['session_id'],events=len(events),
        incomplete_transaction=any(Path(path).glob('.pending-*')),writer_lock_present=(Path(path)/'.writer-lock').exists(),
        note='Local hash-chain and transition check only. Not signatures, provider authentication, actual review proof or protection against complete journal replacement.')


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='cmd',required=True)
    q=sub.add_parser('init');q.add_argument('session');q.add_argument('bundle');q.add_argument('--limit',type=int,default=2)
    q=sub.add_parser('reserve');q.add_argument('session');q.add_argument('bundle');q.add_argument('review');q.add_argument('context')
    q=sub.add_parser('record');q.add_argument('session');q.add_argument('observation')
    q=sub.add_parser('incident');q.add_argument('session');q.add_argument('description');q.add_argument('--observation');q.add_argument('--output')
    q=sub.add_parser('visual');q.add_argument('session');q.add_argument('optical');q.add_argument('host_review')
    q=sub.add_parser('audit');q.add_argument('session');q.add_argument('--expected-head')
    a=p.parse_args()
    try:
        if a.cmd=='init': result=init(a.session,a.bundle,a.limit)
        elif a.cmd=='reserve': result=reserve(a.session,a.bundle,hc.read(a.review),hc.read(a.context))
        elif a.cmd=='record': result=record(a.session,hc.read(a.observation))
        elif a.cmd=='incident': result=incident(a.session,a.description,hc.read(a.observation) if a.observation else None,a.output)
        elif a.cmd=='visual': result=visual(a.session,hc.read(a.optical),hc.read(a.host_review))
        else: result=audit(a.session,a.expected_head)
        print(json.dumps(result,ensure_ascii=False,indent=2));return int(result['state']=='blocked')
    except (ValueError,TypeError,KeyError,AttributeError,OSError) as exc:
        print(json.dumps({'state':'blocked','error':str(exc),'executed':False},ensure_ascii=False),file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
