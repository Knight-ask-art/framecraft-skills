#!/usr/bin/env python3
"""Check archived evidence integrity, not whether pixels or source claims are true."""
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path
from check_record import check

ROOT=Path(__file__).resolve().parent.parent
class LabError(ValueError): pass

def require(ok,msg):
    if not ok: raise LabError(msg)

def read(root,path): return json.loads((root/path).read_text(encoding='utf-8'))
def canonical_hash(o): return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def file_hash(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''): h.update(chunk)
    return h.hexdigest()

def inside(root,path):
    require(isinstance(path,str) and bool(path),'invalid relative path')
    p=Path(path); require(not p.is_absolute() and '..' not in p.parts,'unsafe relative path: '+path)
    p=(root/p).resolve(); require(p.is_relative_to(root.resolve()),'path escapes skill: '+path)
    require(p.is_file(),'missing file: '+path); return p

def png_size(p):
    with p.open('rb') as f: head=f.read(24)
    require(len(head)==24 and head[:8]==b'\x89PNG\r\n\x1a\n' and head[12:16]==b'IHDR','not an archived PNG: '+p.name)
    w,h=struct.unpack('>II',head[16:24]); require(w>0 and h>0,'invalid PNG size'); return w,h

def unique_by(items,key,label):
    require(isinstance(items,list),label+' must be a list')
    d={}
    for x in items:
        require(isinstance(x,dict) and isinstance(x.get(key),str) and x[key].strip(),label+' missing '+key)
        require(x[key] not in d,'duplicate '+label+': '+x[key]); d[x[key]]=x
    return d

def validate_sample(root,s,cases,*,legacy=False):
    rec=s['record']; cid=rec['case_id']; sid=rec['sample_id']
    require(cid in cases,sid+': unknown case')
    case=cases[cid]
    require(rec['criteria']==case['criteria'],sid+': frozen criteria changed')
    require(rec.get('authorized_tradeoffs',[])==[],sid+': benchmark may not waive criteria')
    ids={c['id'] for c in case['criteria']}; require({o['id'] for o in rec['observations']}==ids,sid+': missing frozen observations')
    result=check(rec); require(result['verdict']==s['expected_verdict'],sid+': verdict mismatch')
    path=inside(root,s['path']); require(file_hash(path)==s['sha256'],sid+': fixture hash mismatch')
    require(png_size(path)==(s['width'],s['height']),sid+': dimension mismatch')
    require(rec['route']=='native-chatgpt' and rec['model'] is None and rec['model_verified'] is False,sid+': archive identity must stay unverified')
    require(s.get('final_model_prompt') is None,sid+': historical prompt was not exposed')
    scope='on_task' if legacy else s.get('output_scope')
    require(scope in {'on_task','route_mismatch'},sid+': invalid scope')
    if not legacy:
        require(s.get('comparison_eligible') is False and s.get('context_isolated') is False,sid+': historical pilot not controlled')
        require(s.get('criteria_sha256')==case['criteria_sha256'],sid+': criteria digest mismatch')
        require(isinstance(s.get('intended_prompt'),str) and s['intended_prompt'].strip(),sid+': missing intended prompt')
        if scope=='route_mismatch':
            require(s.get('route_issue')=='X01' and s['expected_verdict']=='reject' and s['path'].startswith('assets/quarantine/'),sid+': off-task output must be rejected and quarantined')
        else: require(s.get('route_issue') is None and s['path'].startswith('assets/fixtures/'),sid+': unexpected scope/location')
    return scope,result['verdict']

def audit(root=ROOT):
    root=Path(root).resolve(); bench=read(root,'references/benchmarks.json'); cases=unique_by(bench['cases'],'id','case')
    require(bench['version']=='0.2.0' and len(cases)==40,'v0.2 requires exactly 40 case definitions')
    require(all(f'T{i:02}' in cases for i in range(1,15)),'legacy IDs missing')
    require(all(f'V02-{i:02}' in cases for i in range(1,27)),'new IDs missing')
    for cid,ca in cases.items():
        require(ca['criteria_sha256']==canonical_hash(ca['criteria']),cid+': frozen criteria digest mismatch')
        require(ca['split'] in {'development','holdout'} and ca['difficulty'] in {'easy','medium','hard'},cid+': missing split/tier')
        require(all(isinstance(ca[k],str) and ca[k].strip() for k in ('intended_baseline','intended_candidate')),cid+': missing prompt arm')
        require(ca['intended_baseline']!=ca['intended_candidate'],cid+': identical intended arms')
        unique_by(ca['criteria'],'id',cid+' criterion')
        # Exercise the original QA validator against the frozen definition itself.
        probe={'case_id':cid,'sample_id':'schema-probe','route':'native-chatgpt','model':None,'model_verified':False,'edit':False,'baseline_id':None,'criteria':ca['criteria'],'observations':[],'authorized_tradeoffs':[]}
        check(probe)
        for source in ca['required_sources']:
            if source.startswith('assets/'): inside(root,source)
    taxonomy=read(root,'references/failure-taxonomy.json'); families=unique_by(taxonomy['families'],'id','family'); faults=unique_by(taxonomy['operational_faults'],'id','operational fault')
    require(len(families)==16,'expected 16 visual risk families')
    require('X01' in faults,'missing off-task operational fault')
    for c in cases.values(): require(set(c['risk_families'])<=set(families),c['id']+': unknown family')
    sources=unique_by(read(root,'references/sources.json')['sources'],'id','source')
    seen={}; hashes=set(); totals=Counter(); per_case={}; new_count=0; observed=set()
    for legacy,file in [(True,'references/pilot-records.json'),(False,'references/v02-pilot-records.json')]:
        archive=read(root,file); samples=archive['samples']
        require(archive['unique_sample_count']==len(samples) and archive['comparison_controlled'] is False,'pilot counts/control status invalid')
        for s in samples:
            scope,verdict=validate_sample(root,s,cases,legacy=legacy); sid=s['record']['sample_id']; cid=s['record']['case_id']
            require(sid not in seen and s['sha256'] not in hashes,'duplicate sample ID or image bytes')
            seen[sid]=s; hashes.add(s['sha256']); totals['total']+=1; totals[scope]+=1; totals[verdict]+=1
            if scope=='on_task': totals['on_task_'+verdict]+=1
            if not legacy: new_count+=1
            observed.add(cid); per_case.setdefault(cid,Counter())[scope+'_'+verdict]+=1
    require(totals['total']==8 and new_count==3,'v0.2 pilot inventory differs from recorded release')
    for fam in families.values():
        require(set(fam['cases'])<=set(cases),'unknown case in '+fam['id'])
        require(set(fam['sample_refs'])<=set(seen),'unknown sample in '+fam['id'])
        require(fam['observation_level'] in {'D0','D1','D2'},'invalid defect level')
        require(bool(fam['sample_refs'])==(fam['observation_level']!='D0'),'defect observations missing/misclassified')
        require(fam['model_attribution']=='unverified','no model attribution verified')
        for sid in fam['sample_refs']:
            require(seen[sid]['expected_verdict']=='reject' and not seen[sid]['path'].startswith('assets/quarantine/'),'defect example is not an on-task rejected sample')
    for f in faults.values(): require(set(f.get('samples',[]))<=set(seen),'unknown operational sample')
    require(set(faults['X01']['samples'])=={sid for sid,s in seen.items() if s.get('output_scope')=='route_mismatch'},'quarantine coverage mismatch')
    registry=read(root,'references/evidence-registry.json'); rules=unique_by(registry['rules'],'id','rule')
    require(registry['confirmed_model_specific_rules']==0,'no verified rule in v0.2')
    for r in rules.values():
        require(set(r['cases'])<=set(cases) and set(r['sample_refs'])<=set(seen) and set(r['source_refs'])<=set(sources),r['id']+': invalid evidence link')
        require(r['intervention_level'] in {'E0','E1','E2'} and r['prevention_efficacy_proven'] is False and r['comparative_studies']==[],r['id']+': unsupported promotion')
        if r['intervention_level'] in {'E1','E2'}: require(bool(r['sample_refs']),r['id']+': observation needed')
        require(r['kind'] in {'engineering_guard','candidate_prompt_strategy'},r['id']+': invalid kind')
        expected='workflow_guard' if r['kind']=='engineering_guard' else 'conditional_candidate'
        require(r['activation']==expected,r['id']+': invalid default activation')
    plan=read(root,'references/lab-plan.json'); phases=plan['phase_plan']; holdouts={cid for cid,c in cases.items() if c['split']=='holdout'}
    require(len(holdouts)==6 and set(phases[2]['cases'])==holdouts and not (holdouts&observed),'holdout leakage or mismatch')
    for p in phases:
        expected=(len(p['cases']) if 'cases' in p else p['strategies']*p['cases_per_strategy'])*p['arms']*p['per_arm_per_case']
        require(expected==p['planned_images'],'invalid phase budget')
    require(sum(p['planned_images'] for p in phases)==plan['planned_total']==300 and plan['actual_controlled_images']==0,'invalid total or controlled sample count')
    require((root/'agents/openai.yaml').is_file(),'agent UI metadata missing')
    return {'version':'0.2.0','release_state':'research-preview','case_definitions':len(cases),'prospective_holdouts':len(holdouts),'cases_with_any_output':len(observed),'planned_unrun_cases':len(cases)-len(observed),'visual_risk_families':len(families),'operational_fault_types':len(faults),'rules':len(rules),'rule_levels':dict(Counter(r['intervention_level'] for r in rules.values())),'observed_visual_defect_families':sum(f['observation_level']!='D0' for f in families.values()),'new_samples':new_count,'historical_samples':totals['total']-new_count,'samples':dict(totals),'controlled_samples':0,'verified_model_rules':0,'planned_controlled_sample_budget':plan['planned_total'],'case_observations':{k:dict(v) for k,v in per_case.items()},'limits':'Checks record consistency, hashes and reported verdicts, not image perception, authenticity of upstream metadata or causal efficacy.'}

def main():
    try:
        report=audit(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT)
        print(json.dumps(report,ensure_ascii=False,indent=2)); return 0
    except (OSError,ValueError,TypeError,KeyError,IndexError) as exc:
        print(json.dumps({'status':'invalid','error':str(exc)},ensure_ascii=False),file=sys.stderr); return 1
if __name__=='__main__': sys.exit(main())
