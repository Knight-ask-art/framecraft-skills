#!/usr/bin/env python3
"""Gate a proposed controlled comparison; count observed outcomes; never promote a rule."""
import json, math, sys
from collections import Counter
from pathlib import Path
from check_record import check
from check_lab import ROOT, canonical_hash, file_hash, inside, require, unique_by

def wilson(k,n,z=1.95996398454):
    if not n: return None
    p=k/n; denom=1+z*z/n; mid=(p+z*z/(2*n))/denom; rad=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/denom
    return [round(max(0,mid-rad),6),round(min(1,mid+rad),6)]

def analyze(study,root=ROOT):
    """Assess control eligibility based on supplied metadata, never its independent authenticity."""
    require(isinstance(study,dict) and isinstance(study.get('study_id'),str) and study['study_id'].strip(),'study_id required')
    require(isinstance(study.get('rule_id'),str) and study['rule_id'].strip(),'rule_id required')
    require(isinstance(study.get('planned_case'),dict),'frozen planned_case required')
    ca=study['planned_case']; cid=ca['id']; criteria=ca['criteria']; target=study['target_criteria']
    require(ca.get('criteria_sha256')==canonical_hash(criteria),'frozen criteria digest mismatch')
    require(isinstance(target,list) and target and len(set(target))==len(target) and set(target)<={c['id'] for c in criteria},'invalid targeted criteria')
    arms=study.get('arm_prompts'); require(isinstance(arms,dict) and set(arms)=={'A','B'} and all(isinstance(x,str) and x.strip() for x in arms.values()) and arms['A']!=arms['B'],'two distinct frozen arm prompts required')
    require(isinstance(study.get('intervention'),str) and study['intervention'].strip(),'declare intervention before run')
    require(isinstance(study.get('preregistered_at'),str) and study['preregistered_at'].strip(),'declare freeze time before run')
    require(isinstance(study.get('planned_per_arm'),int) and not isinstance(study['planned_per_arm'],bool) and study['planned_per_arm']>=1,'planned sample count required')
    required=study.get('frozen_inputs',[]); require(isinstance(required,list),'frozen_inputs must be list')
    require(not ca.get('required_sources') or bool(required),'required references have not been frozen')
    for source in required:
        require(isinstance(source,dict) and isinstance(source.get('role'),str) and source['role'].strip(),'frozen source role missing')
        require(file_hash(inside(root,source['path']))==source['sha256'],'frozen input hash mismatch')
    require({x for x in ca.get('required_sources',[]) if x.startswith('assets/')} <= {x['path'] for x in required}, 'fixed benchmark source not supplied')
    expected_settings=study.get('frozen_settings'); require(isinstance(expected_settings,dict),'frozen_settings object required (empty if unknown)')
    samples=study.get('samples'); require(isinstance(samples,list),'samples list required')
    reasons=[]; ids=set(); hashes=set(); contexts=set(); arm_total=Counter(); outcomes={'A':Counter(),'B':Counter()}; target_out={'A':Counter(),'B':Counter()}; collateral={'A':Counter(),'B':Counter()}
    if study.get('preregistered') is not True: reasons.append('study freeze not attested')
    if study.get('blind_review') is not True: reasons.append('independent/blinded review not attested')
    if study.get('randomized_order') is not True: reasons.append('randomized order not attested')
    if not expected_settings or study.get('settings_auditable') is not True: reasons.append('settings not auditable')
    models=set(); routes=set(); all_verified=True
    for s in samples:
        arm=s.get('arm'); require(arm in arms,'invalid arm')
        r=s['record']; sid=r['sample_id']; require(sid not in ids,'duplicate sample id'); ids.add(sid)
        require(r['case_id']==cid and r['criteria']==criteria,'case or frozen criteria changed')
        require(r.get('authorized_tradeoffs',[])==[],'no posthoc benchmark waivers')
        require({o['id'] for o in r['observations']}=={c['id'] for c in criteria},'incomplete observations')
        if not r['edit'] and any(c['protected'] for c in criteria) and study.get('requires_edit') is True: reasons.append(sid+': missing edit mode')
        if r['edit']:
            require(bool(required),'edit needs frozen source')
            if r['baseline_id']!=study.get('fixed_baseline_id'): reasons.append(sid+': baseline changed')
        result=check(r)['verdict']; require(s.get('verdict')==result,'verdict mismatch')
        p=inside(root,s['path']); h=file_hash(p); require(h==s['sha256'] and h not in hashes,'fixture hash mismatch or duplicate bytes'); hashes.add(h)
        if s.get('output_scope')!='on_task': reasons.append(sid+': off-task/unknown output; cannot establish prompt efficacy')
        if s.get('actual_prompt')!=arms[arm] or s.get('prompt_auditable') is not True: reasons.append(sid+': final submitted prompt not attested or different')
        if s.get('settings')!=expected_settings: reasons.append(sid+': settings mismatch')
        if s.get('input_sources')!=required: reasons.append(sid+': reference identity or role mismatch')
        context=s.get('context_id');
        if not isinstance(context,str) or not context.strip() or context in contexts or s.get('context_isolated') is not True: reasons.append(sid+': no independent context')
        if isinstance(context,str): contexts.add(context)
        routes.add(r['route']); models.add(r['model']); all_verified &= (r['model_verified'] is True and isinstance(s.get('model_identity_source'),str) and bool(s['model_identity_source'].strip()))
        if s.get('route_verified') is not True: reasons.append(sid+': route unverified')
        arm_total[arm]+=1; outcomes[arm][result]+=1
        obs={o['id']:o['status'] for o in r['observations']}; vals=[obs[k] for k in target]; target_out[arm]['fail' if 'fail' in vals else 'unknown' if 'unknown' in vals else 'pass']+=1
        non_target=[c['id'] for c in criteria if c['id'] not in target and c['importance']!='optional']
        vals=[obs[k] for k in non_target]; collateral[arm]['fail' if 'fail' in vals else 'unknown' if 'unknown' in vals else 'pass']+=1
    if len(routes)!=1 or routes!={'native-chatgpt'}: reasons.append('route not one native ChatGPT route')
    if len(models)!=1: reasons.append('model identifiers not consistent')
    if any(m is not None and m!='gpt-image-2.6-sunburst' for m in models): reasons.append('different named model outside target scope')
    if any(arm_total[a]!=study['planned_per_arm'] for a in arms): reasons.append('planned arm count not fulfilled; retain all attempts')
    if study.get('all_attempts_recorded') is not True: reasons.append('complete attempt log not attested')
    attempts=study.get('attempt_log',[]); require(isinstance(attempts,list),'attempt_log must be a list')
    attempt_ids=set(); returned=set(); missing=Counter(); actual_arms={s['record']['sample_id']:s['arm'] for s in samples}
    for a in attempts:
        require(isinstance(a,dict) and isinstance(a.get('attempt_id'),str) and a['attempt_id'].strip() and a['attempt_id'] not in attempt_ids,'invalid or duplicate attempt ID'); attempt_ids.add(a['attempt_id'])
        require(a.get('arm') in arms,'attempt arm invalid')
        status=a.get('status'); require(status in {'returned','no_output','blocked','error'},'attempt status invalid')
        if status=='returned':
            sid=a.get('sample_id'); require(sid in ids and sid not in returned and actual_arms[sid]==a['arm'],'attempt/sample mapping invalid'); returned.add(sid)
        else:
            require(a.get('sample_id') is None and isinstance(a.get('reason'),str) and a['reason'].strip(),'no-output attempt needs reason, no sample ID'); missing[a['arm']]+=1
    if returned!=ids or not attempts: reasons.append('attempt log does not account for every returned sample')
    if missing: reasons.append('non-output attempts present; report them separately; controlled screen not complete')
    if min(arm_total.values(),default=0)<5 or any(arm_total[a]<5 for a in arms): reasons.append('screening minimum of five per arm not met')
    rates={a:{'n':arm_total[a],'overall':{k:outcomes[a][k] for k in ('accept','hold','reject')},'target':{k:target_out[a][k] for k in ('pass','unknown','fail')},'nontarget':{k:collateral[a][k] for k in ('pass','unknown','fail')},'target_pass_wilson95':wilson(target_out[a]['pass'],arm_total[a])} for a in arms}
    return {'study_id':study['study_id'],'case_id':cid,'controlled_screening_eligible':not reasons,'model_identity_attested':bool(samples) and all_verified and models=={'gpt-image-2.6-sunburst'},'blockers':list(dict.fromkeys(reasons)),'attempts':len(attempts),'no_output_attempts':{a:missing[a] for a in arms},'arms':rates,'promotion_automatic':False,'note':'Eligibility only checks declared metadata, hashes, sample completeness and control gates. Cannot verify source authenticity, actual model internals, image content, causal effect or release readiness. Human/agent review, replication and holdouts remain mandatory.'}

def main():
    if len(sys.argv)!=2: print('Usage: python scripts/check_trial.py study.json',file=sys.stderr); return 2
    try:
        p=Path(sys.argv[1]); print(json.dumps(analyze(json.loads(p.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2)); return 0
    except (OSError,ValueError,TypeError,KeyError,IndexError) as exc:
        print(json.dumps({'error':str(exc)},ensure_ascii=False),file=sys.stderr); return 2
if __name__=='__main__': sys.exit(main())
