#!/usr/bin/env python3
"""V0.2.2: prepare/audit visible-interface screening; never generate images or infer visual scores."""
import argparse
import hashlib
import json
import random
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from check_lab import ROOT, canonical_hash, file_hash, inside, png_size, read, require, unique_by
from check_record import check
from check_v021 import check_release

SEED = 20261214  # schedule randomization only, not a model seed
CASES = ('T04', 'T05', 'T02')
SMOKES = ('SMK-01', 'SMK-02', 'SMK-03')
TARGETS = {'T04': ['camera'], 'T05': ['contact', 'anatomy', 'right_hand', 'both_hands'],
           'T02': ['line1', 'line2', 'line3', 'line4']}


def build_plan(root=ROOT):
    fixtures = unique_by(read(root,'references/v021-intent-fixtures.json')['intents'],'id','intent')
    old = read(root,'references/v021-prompt-variants.json')['packets']
    definitions = {}
    for cid in (*SMOKES, *CASES):
        intent = fixtures[cid]
        criteria = [dict(c) for c in intent['criteria']]
        if cid == 'T05':
            criteria += [dict(id=k,requirement=v,importance='hard',protected=False) for k,v in [
                ('right_hand','Viewer-left blue-clad adult holds the cup with their own anatomical right hand.'),
                ('both_hands','Viewer-right yellow-clad adult supports the book with both of their own hands.'),
                ('waist_frame','Both adults visible from waist up, including heads and relevant hands.')]]
        prompts = {a:p['prompt'] for a,p in old[cid].items()}
        excluded = {}
        if cid in CASES:
            # L is a multiline baseline; D minus observable clauses, with no other change.
            lines = prompts['D'].split('\n')
            for clause in intent['clauses']:
                if clause.get('observable'):
                    require(lines.count(clause['observable'])==1, cid+': observable must occupy exactly one line')
                    lines.remove(clause['observable'])
            prompts['L'] = '\n'.join(lines)
            if cid == 'T02':
                require(prompts['F']==prompts['B'] and prompts['D']==prompts['L'],'text alias drift')
                excluded = {'F':'exact alias of B','D':'no observable addition; relabeled L','C':'no entity groups; global-only heading, not entity-binding evidence'}
                for a in excluded: del prompts[a]
            else:
                # Also verify C and F differ only by observable lines.
                f_lines = prompts['F'].split('\n')
                for clause in intent['clauses']:
                    if clause.get('observable'):
                        require(f_lines.count(clause['observable'])==1,cid+': F observable mismatch')
                        f_lines.remove(clause['observable'])
                require('\n'.join(f_lines)==prompts['C'],cid+': F/C not matched')
        require(len(set(prompts.values()))==len(prompts),cid+': active exact duplicate')
        for a,prompt in prompts.items():
            require(all(c['text'] in prompt for c in intent['clauses']),cid+'/'+a+': atomic clause lost')
        definitions[cid] = {'original_request':intent['original_request'], 'criteria':criteria,
                            'criteria_sha256':canonical_hash(criteria), 'targets':TARGETS.get(cid,[]),
                            'prompts':{a:{'text':p,'sha256':canonical_hash(p),'characters':len(p)} for a,p in prompts.items()},
                            'excluded_arms':excluded}
    rng = random.Random(SEED)
    slots = []
    def add_phase(phase, cids, visible_context):
        for rep in (1,2):
            block=[(c,a) for c in cids for a in definitions[c]['prompts']]
            rng.shuffle(block)
            for c,a in block:
                # Blind labels assigned before any output. They do not encode case or arm.
                tag=hashlib.sha256(f'v022:{SEED}:{phase}:{rep}:{c}:{a}'.encode()).hexdigest()[:14]
                slots.append({'slot_id':f'S{len(slots)+1:03d}','blind_id':'B-'+tag,'phase':phase,
                              'replicate':rep,'case':c,'arm':a,'context':visible_context,
                              'prompt_sha256':definitions[c]['prompts'][a]['sha256']})
    add_phase('fresh_smoke',SMOKES,'fresh_visible')
    add_phase('optional_mixed_diagnostic',SMOKES,'mixed')
    add_phase('screen',CASES,'fresh_visible')
    return {'version':'0.2.2','state':'draft_not_authorized_or_executed','route':'native-chatgpt',
            'schedule_seed':SEED,'seed_scope':'local schedule only; no model seed',
            'cases':definitions,'slots':slots,'phase_caps':{'fresh_smoke':6,'optional_mixed_diagnostic':6,'screen':36,'later_replication':48,'later_holdout':24},
            'max_total':120,'actual_completed_at_freeze':0,'actual_controlled_at_freeze':0,
            'matched_contrasts':{'T04':[['L','D'],['C','F'],['A','L']], 'T05':[['L','D'],['C','F'],['A','L']], 'T02':[['A','L'],['A','B'],['A','E']]},
            'limitations':'A-F screen is exploratory; L/D and C/F isolate added observable wording, not internal provider prompt or word count. All visible-route comparisons remain workflow-level; no model-specific evidence promotion.'}


def load_plan(root=ROOT):
    plan=read(root,'references/v022-screen-plan.json')
    require(plan==build_plan(root),'frozen screen plan or prompts changed')
    return plan


def audit_release(root=ROOT):
    old=check_release(root)
    frozen=unique_by(read(root,'references/v022-baseline-manifest.json')['protected_files'],'path','protected file')
    require(len(frozen)==51,'baseline file count mismatch')
    for path,item in frozen.items():
        require(file_hash(inside(root,path))==item['sha256'],'baseline changed: '+path)
    plan=load_plan(root)
    require(len(plan['slots'])==48 and sum(plan['phase_caps'].values())==120,'schedule/budget mismatch')
    unique_by(plan['slots'],'slot_id','slot'); unique_by(plan['slots'],'blind_id','blind ID')
    require(Counter(s['phase'] for s in plan['slots'])=={'fresh_smoke':6,'optional_mixed_diagnostic':6,'screen':36},'bad phase counts')
    obs=read(root,'references/v022-observation.json')
    require(obs['controlled_images']==0 and obs['verified_model_rules']==0 and obs['preregistered_images']==0,'unsupported promotion')
    a=obs['attempt']; require(a['fault']=='X01' and a['scope']=='route_mismatch' and a['comparison_eligible'] is False and a['actual_final_prompt'] is None and a['actual_model'] is None and a['visible_context']=='mixed','provenance/scope error')
    p=inside(root,a['path']); require(a['path'].startswith('assets/quarantine/') and file_hash(p)==a['sha256'] and png_size(p)==tuple(a['dimensions']),'quarantine fixture mismatch')
    historic={file_hash(p) for p in (root/'assets').rglob('*.png') if p!=root/a['path']}
    require(a['sha256'] not in historic,'duplicate retrospective image')
    return {'version':'0.2.2','release':'screening protocol preview; execution blocked','frozen_v021_files':len(frozen),
            'screen_prompt_cells':sum(len(plan['cases'][c]['prompts']) for c in CASES),'screen_slots':36,
            'fresh_smoke_slots':6,'optional_mixed_slots':6,'native_outputs_total':old['native_outputs_total']+1,
            'on_task_total':old['on_task_total'],'off_task_total':old['off_task_total']+1,'preregistered_images':0,
            'controlled_images':0,'verified_model_rules':0,'limits':'Audit of stored data only; no visual, model, or causal verification.'}


def assess(attempts, reviews, root=ROOT, image_root=None):
    """Audit a future run. Results describe recorded visible-interface outcomes, not model efficacy."""
    plan=load_plan(root); slots=unique_by(plan['slots'],'slot_id','slot'); observed=unique_by(attempts,'slot_id','attempt')
    require(set(observed)<=set(slots),'unplanned slot')
    image_root=Path(image_root or root).resolve()
    ids=set(); hashes={file_hash(p) for p in (root/'assets').rglob('*.png')}; fresh_contexts=set(); blockers=[]; items={}; reviewed={}
    phase_names=('fresh_smoke','optional_mixed_diagnostic','screen')
    status_counts={phase:Counter() for phase in phase_names}
    for sid,a in observed.items():
        s=slots[sid]; c=plan['cases'][s['case']]; phase=s['phase']; st=a.get('status')
        require(st in ('returned','no_output','blocked','error'),'invalid attempt status: '+sid)
        require(isinstance(a.get('attempt_id'),str) and a['attempt_id'].strip() and a['attempt_id'] not in ids,'invalid or duplicate attempt ID'); ids.add(a['attempt_id'])
        require(a.get('authorized') is True,'attempt authorization not attested')
        if st!='returned':
            require(a.get('image') is None and isinstance(a.get('reason'),str) and a['reason'].strip(),'non-return needs reason, no image')
            status_counts[phase][st]+=1; items[sid]={'scope':st,'visible_eligible':False,'image':None}; continue
        scope=a.get('scope'); require(scope in ('on_task','route_mismatch','unknown'),'invalid output scope')
        image=a['image']; p=inside(image_root,image['path']); digest=file_hash(p)
        require(digest==image['sha256'] and digest not in hashes,'invalid or duplicate image'); hashes.add(digest)
        require(png_size(p)==tuple(image['dimensions']),'image dimensions mismatch')
        require(a.get('actual_final_prompt') is None or isinstance(a['actual_final_prompt'],str),'invalid final prompt provenance')
        require(a.get('model_id') is None or isinstance(a['model_id'],str),'invalid model identity')
        context=a.get('context_id'); settings=a.get('visible_settings')
        unique_context=isinstance(context,str) and bool(context.strip()) and context not in fresh_contexts
        if s['context']=='fresh_visible' and isinstance(context,str): fresh_contexts.add(context)
        eligible=(a.get('visible_prompt')==c['prompts'][s['arm']]['text'] and a.get('route')=='native-chatgpt' and
                  a.get('visible_context')==s['context'] and a.get('visible_sources')==[] and isinstance(settings,dict) and
                  a.get('settings_status') in ('recorded','not_exposed') and (a.get('settings_status')!='not_exposed' or settings=={}) and (s['context']!='fresh_visible' or unique_context) and
                  a.get('model_id') in (None,'gpt-image-2.6-sunburst'))
        if not eligible and phase!='optional_mixed_diagnostic': blockers.append(sid+': visible-input/context/route provenance incomplete')
        status_counts[phase][scope]+=1
        items[sid]={'scope':scope,'visible_eligible':eligible,'image':image,'settings':(a.get('settings_status'),settings)}
    by_blind={slots[sid]['blind_id']:sid for sid in items if items[sid]['scope']=='on_task'}
    for r in reviews:
        bid=r.get('blind_id'); reviewer=r.get('reviewer_id'); require(bid in by_blind and isinstance(reviewer,str) and reviewer.strip(),'invalid blind review')
        key=(bid,reviewer); require(key not in reviewed,'duplicate review'); sid=by_blind[bid]; s=slots[sid]
        criteria=plan['cases'][s['case']]['criteria']; obs=r['observations']
        require({o['id'] for o in obs}=={c['id'] for c in criteria},'incomplete blind observations')
        require(all(o.get('evidence')!='REPLACE WITH ACTUAL VISUAL EVIDENCE' for o in obs),'placeholder review evidence')
        record={'case_id':s['case'],'sample_id':bid,'route':'native-chatgpt','model':None,'model_verified':False,
                'edit':False,'baseline_id':None,'criteria':criteria,'observations':obs,'authorized_tradeoffs':[]}
        check(record); reviewed[key]=obs
    smoke=[s for s in plan['slots'] if s['phase']=='fresh_smoke']
    smoke_gate=all(s['slot_id'] in items and items[s['slot_id']]['scope']=='on_task' and items[s['slot_id']]['visible_eligible'] for s in smoke)
    if not smoke_gate: blockers.append('fresh-visible smoke gate incomplete or failed; do not start/expand screening')
    planned_order=[s['slot_id'] for s in plan['slots'] if s['phase']!='optional_mixed_diagnostic' and s['slot_id'] in observed]
    actual_order=[sid for sid in observed if slots[sid]['phase']!='optional_mixed_diagnostic']
    if actual_order!=planned_order: blockers.append('fresh/screen attempt order differs from frozen schedule')
    if sum(s['phase']=='screen' and s['slot_id'] in observed for s in plan['slots'])<36: blockers.append('screening sample allocation incomplete')
    cells=defaultdict(Counter); setting_groups=defaultdict(set); disagreements=0; reviewed_single=0
    for s in plan['slots']:
        if s['phase']!='screen': continue
        sid=s['slot_id']; cell=cells[(s['case'],s['arm'])]; cell['planned']+=1
        if sid not in items: cell['pending']+=1; continue
        item=items[sid]; cell['attempted']+=1; cell[item['scope']]+=1
        if 'settings' in item: setting_groups[s['case']].add(canonical_hash(item['settings']))
        if item['visible_eligible']: cell['visible_provenance']+=1
        if item['scope']!='on_task' or not item['visible_eligible']: continue
        obs=[v for (bid,_),v in reviewed.items() if bid==s['blind_id']]
        if len(obs)<2:
            if len(obs)==1: reviewed_single+=1
            cell['review_pending']+=1; continue
        criteria=plan['cases'][s['case']]['criteria']; consensus=[]
        for c in criteria:
            vals=[next(o for o in review if o['id']==c['id']) for review in obs]
            statuses={v['status'] for v in vals}; status=next(iter(statuses)) if len(statuses)==1 else 'unknown'
            if len(statuses)>1: disagreements+=1
            consensus.append({'id':c['id'],'status':status,'evidence':' | '.join(v['evidence'] for v in vals)})
        verdict=check({'case_id':s['case'],'sample_id':s['blind_id'],'route':'native-chatgpt','model':None,'model_verified':False,
                       'edit':False,'baseline_id':None,'criteria':criteria,'observations':consensus,'authorized_tradeoffs':[]})['verdict']
        cell[verdict]+=1; target=set(plan['cases'][s['case']]['targets'])
        for name,selected in [('target',target),('nontarget',{c['id'] for c in criteria if c['importance']!='optional'}-target)]:
            values={o['status'] for o in consensus if o['id'] in selected}
            cell[name+'_'+('fail' if 'fail' in values else 'unknown' if 'unknown' in values or not values else 'pass')]+=1
    for cid,settings in setting_groups.items():
        if len(settings)>1: blockers.append(cid+': visible settings differ')
    if any(c['pending'] or c['attempted']!=c['visible_provenance'] or c['review_pending'] or c['unknown'] or c['route_mismatch'] or c['no_output'] or c['blocked'] or c['error'] for c in cells.values()):
        blockers.append('screen cells incomplete, uncertain, or operationally failed')
    return {'scope':'visible-interface exploratory screening only','smoke_gate':smoke_gate,'phase_counts':{p:dict(v) for p,v in status_counts.items()},
            'cells':{c+'/'+a:dict(v) for (c,a),v in cells.items()},'single_reviewer_pending':reviewed_single,'criterion_disagreements':disagreements,
            'visible_screen_complete':not blockers,'blockers':list(dict.fromkeys(blockers)),
            'controlled_model_prompt_effect':False,'model_specific_promotion':False,
            'note':'Two reviewer IDs are declared, not proof of independent review. No ranking or statistical claim; compare within-case only after provenance and review checks. No outputs are generated by this script.'}


def export_blind(attempts, image_root, output_dir, root=ROOT):
    # Validate records and actual bytes before creating an evaluator-only packet.
    assess(attempts, [], root=root, image_root=image_root)
    plan=load_plan(root); slots=unique_by(plan['slots'],'slot_id','slot')
    out=Path(output_dir).resolve(); require(not out.exists(),'blind output directory must be new')
    image_root=Path(image_root).resolve()
    out.mkdir(parents=True)
    rows=[]
    for a in attempts:
        s=slots[a['slot_id']]
        if s['phase']!='screen' or a['status']!='returned' or a['scope']!='on_task': continue
        c=plan['cases'][s['case']]; p=inside(image_root,a['image']['path']); name=s['blind_id']+'.png'
        shutil.copyfile(p,out/name)
        rows.append({'blind_id':s['blind_id'],'image':name,'goal':c['original_request'],'criteria':c['criteria'],
                     'observations':[{'id':x['id'],'status':'unknown','evidence':'REPLACE WITH ACTUAL VISUAL EVIDENCE'} for x in c['criteria']]})
    random.Random(SEED+1).shuffle(rows)
    (out/'review-packet.json').write_text(json.dumps({'instructions':'Review rendered images only, without opening source metadata, prompt cards, operator log or arm key. Replace all placeholder evidence with actual observations. Blind IDs hide arm in filenames, not visual clues; independent reviewers must not see each other scores.','items':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    return {'exported':len(rows),'path':str(out),'note':'Blind packet is a review template, not a completed review.'}


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('audit'); sub.add_parser('plan'); x=sub.add_parser('prompt'); x.add_argument('slot')
    x=sub.add_parser('assess'); x.add_argument('log',type=Path); x.add_argument('--images',type=Path,required=True)
    x=sub.add_parser('blind'); x.add_argument('log',type=Path); x.add_argument('--images',type=Path,required=True); x.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    try:
        if args.cmd=='audit': result=audit_release()
        elif args.cmd=='plan': result=load_plan()
        elif args.cmd=='prompt':
            plan=load_plan(); s=unique_by(plan['slots'],'slot_id','slot')[args.slot]
            print(plan['cases'][s['case']]['prompts'][s['arm']]['text']); return 0
        else:
            log=json.loads(args.log.read_text(encoding='utf-8')); result=export_blind(log['attempts'],args.images,args.out) if args.cmd=='blind' else assess(log['attempts'],log['reviews'],image_root=args.images)
        print(json.dumps(result,ensure_ascii=False,indent=2)); return 0
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError) as exc:
        print(json.dumps({'error':str(exc)},ensure_ascii=False)); return 1
if __name__=='__main__': raise SystemExit(main())
