#!/usr/bin/env python3
"""Audit v0.2.1 delta and preserved v0.2 evidence; not a visual or provider audit."""
import json, sys
from pathlib import Path
from check_lab import ROOT, audit, read, inside, file_hash, canonical_hash, png_size, require, unique_by
from execution_contract import compile_packet, ARCHS

def check_release(root=ROOT):
    root=Path(root).resolve()
    old=audit(root)
    manifest=read(root,'references/v021-baseline-manifest.json')
    frozen=unique_by(manifest['protected_files'],'path','protected file')
    require(len(frozen)==32,'legacy frozen file count changed')
    for path,item in frozen.items(): require(file_hash(inside(root,path))==item['sha256'],'legacy file changed: '+path)
    # Manifest is an internal consistency checksum, not cryptographic proof of origin.
    base=unique_by(read(root,'references/benchmarks.json')['cases'],'id','benchmark')
    fixtures=read(root,'references/v021-intent-fixtures.json'); intents=unique_by(fixtures['intents'],'id','intent')
    require(set(intents)=={'SMK-01','SMK-02','SMK-03','T04','T05','T02'},'draft fixture IDs changed')
    cards=read(root,'references/v021-prompt-variants.json')['packets']; require(set(cards)==set(intents),'draft card coverage mismatch')
    distinct=0; aliases=0; total=0
    for cid,intent in intents.items():
        require(intent['purpose']=='research' and intent['authorized'] is False and intent['max_attempts']==1,'draft must not be automatically authorized')
        if cid in base:
            require(intent['criteria']==base[cid]['criteria'] and intent['original_request']==base[cid]['intended_baseline'] and base[cid]['split']=='development','legacy criterion drift or holdout leak')
        expected=ARCHS if cid in base else ('A',)
        require(set(cards[cid])==set(expected),'architecture coverage mismatch')
        seen=set()
        for a in expected:
            packet=compile_packet(intent,a,root); require(packet==cards[cid][a],'packet regeneration mismatch: '+cid+'/'+a)
            for clause in intent['clauses']: require(clause['text'] in packet['prompt'],'verbatim clause lost')
            require(len(set(packet['clause_ids']))==len(intent['clauses']),'clause ID coverage mismatch')
            if packet['prompt_sha256'] in seen: aliases+=1
            else: distinct+=1; seen.add(packet['prompt_sha256'])
            total+=1
    obs=read(root,'references/v021-observation.json')
    require(obs['record_type']=='retrospective_native_observation' and obs['controlled_images']==0 and obs['verified_model_rules']==0,'unsupported evidence promotion')
    observations=unique_by(obs['attempts'],'id','observation'); require(len(observations)==1,'unexpected v0.2.1 observation count')
    historical_hashes={x['sha256'] for f in ('pilot-records.json','v02-pilot-records.json') for x in read(root,'references/'+f)['samples']}
    for r in observations.values():
        require(r['case']=='SMK-01' and r['intended_task']==intents['SMK-01']['original_request'] and r['intended_task_sha256']==canonical_hash(r['intended_task']),'smoke intended task mismatch')
        require(r['preregistered'] is False and r['comparison_eligible'] is False and r['context_isolation_verified'] is False and r['actual_final_prompt'] is None and r['actual_model'] is None and r['actual_sources'] is None,'historical provenance overstated')
        require(r['visible_context']=='mixed' and r['native_route']=='native-chatgpt' and r['fault']=='X01' and r['output_scope']=='route_mismatch' and r['fulfillment']=='reject' and r['path'].startswith('assets/quarantine/'),'mismatched output not quarantined')
        p=inside(root,r['path']); require(file_hash(p)==r['sha256'] and r['sha256'] not in historical_hashes,'invalid or duplicate new image'); require(png_size(p)==(r['width'],r['height']),'new image dimensions mismatch')
    plan=read(root,'references/v021-lab-plan.json'); phases=plan['phases']; require(plan['actual_preregistered_images']==plan['actual_controlled_images']==0,'planned work counted as real')
    expected=[len(phases[0]['cases'])*len(phases[0]['arms'])*phases[0]['replicates'],len(phases[1]['cases'])*len(phases[1]['arms'])*phases[1]['replicates'],phases[2]['strategies']*phases[2]['cases_per_strategy']*phases[2]['arms']*phases[2]['replicates'],phases[3]['cases']*phases[3]['arms']*phases[3]['replicates']]
    require(expected==[p['max_images'] for p in phases]==[12,36,48,24] and sum(expected)==plan['max_total']==120,'budget mismatch')
    return {'version':'0.2.1','release':'engineering research preview','v02_frozen_files':len(frozen),'legacy_case_definitions':old['case_definitions'],'prospective_holdouts':old['prospective_holdouts'],'new_draft_smoke_cases':3,'draft_architecture_cases':3,'draft_architecture_cards':18,'all_draft_cards':total,'distinct_within_case_prompt_cards':distinct,'duplicate_cards':aliases,'native_outputs_total':old['samples']['total']+1,'on_task_total':old['samples']['on_task'],'off_task_total':old['samples']['route_mismatch']+1,'new_preregistered_images':0,'new_controlled_images':0,'verified_model_rules':0,'active_budget_cap':120,'limits':'Checks frozen data, declared metadata and deterministic compilation; no image generation, visual inspection, semantic equivalence certification or provider authentication.'}

def main():
    try: print(json.dumps(check_release(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT),ensure_ascii=False,indent=2)); return 0
    except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError) as e: print(json.dumps({'error':str(e)},ensure_ascii=False),file=sys.stderr); return 1
if __name__=='__main__': sys.exit(main())
