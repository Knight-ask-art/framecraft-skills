#!/usr/bin/env python3
"""V2.1 gate: combine whole-shot, regional, original and historical-best reviews.
No automated artistic assessment; human/vision reviewer supplies all eight comparisons.
Schema-3 cases remain readable. Archived RC calls require explicit legacy=True;
the CLI has no legacy promotion path. Never migrate or overwrite history silently.
"""
import argparse
import hashlib
import struct
import numpy as np
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from regression_guard import digest,lock_case,write_state,save_image,now
from local_repair import audit,rgb
from shot_contract import compile_contract, verify
from registered_patch import binary

DIMS=('scene_fidelity','camera_fidelity','geometry','occlusion','realism','line_utility','neutrality','detail_discipline')
ORIGINAL_DIMS=('scene_fidelity','camera_fidelity','geometry','occlusion','realism')
SHOT_FIELDS=('case','scene','camera','aspect','landmarks','geometry','preserve','exclude','profile')


def require(ok,message):
    if not ok: raise ValueError(message)


def read_json(p):return json.loads(Path(p).read_text(encoding='utf-8'))


def pixel_digest(p):
    # Dimensions + decoded opaque RGB pixels; independent of PNG metadata/compression.
    a=rgb(p); h,w=a.shape[:2]
    return hashlib.sha256(b'RGB8\0'+struct.pack('>II',w,h)+a.tobytes()).hexdigest()



def case_folder(workspace,case):
    require(isinstance(case,str) and re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}',case),'Invalid case ID')
    return Path(workspace).resolve()/case


def immutable(folder,record):
    p=(folder/record['path']).resolve()
    require(p.parent==(folder/'approved').resolve() and p.is_file() and digest(p)==record['sha256'],'Missing/changed immutable snapshot')
    return p


def load(folder,case):
    s=read_json(folder/'state.json')
    require(s.get('schema')==3 and s.get('case')==case,'Not a matching V2 case; use a new case, do not overwrite legacy states')
    immutable(folder,s['best']); immutable(folder,s['initial'])
    if s['source'] is not None:immutable(folder,s['source'])
    require(digest(folder/'shot-contract.json')==s['contract_sha256'],'Locked shot contract changed')
    for event in s.get('history',[]):
        if event.get('mask_snapshot'):immutable(folder,event['mask_snapshot'])
        if event.get('protect_snapshot'):immutable(folder,event['protect_snapshot'])
    return s


def snapshot(folder,p,status=None,expected_sha=None):
    h=digest(p)
    require(expected_sha is None or h==expected_sha,'Image changed after its review or audit')
    result={'sha256':h,'path':save_image(folder,Path(p),h)}
    if status:result['status']=status
    return result


def scene_fields(contract):
    defaults={'preserve':[],'exclude':[],'profile':'structural'}
    return {key:contract.get(key,defaults.get(key)) for key in SHOT_FIELDS}


def complete_evidence(evidence,contract,candidate,mode,original,best,claimed_status):
    """Recompute receipts from exact inputs. Reviewer attestations stay explicit.

    Original comparison deliberately covers physical preservation, not line
    finish: a photograph and a neutral drawing cannot share a finish score.
    """
    result={'policy_version':'2.1'}; reasons=[]
    try:
        manifest_path=Path(evidence).resolve(); manifest=read_json(manifest_path)
        required={'schema','operation_contract','shot_review','surface_review'}
        allowed=required|{'original_review','anchor_spec'}
        require(isinstance(manifest,dict) and manifest.get('schema')==1 and required<=manifest.keys() and not manifest.keys()-allowed,'Incomplete or unknown evidence manifest fields')
        result['manifest_sha256']=digest(manifest_path)
        def item(key,required=True):
            value=manifest.get(key)
            if value is None and not required:return None
            require(isinstance(value,str) and value.strip(),'Missing evidence file: '+key)
            path=(manifest_path.parent/value).resolve()
            require(path.is_file(),'Missing evidence file: '+key)
            return path
        operation_path=item('operation_contract'); operation=compile_contract(operation_path)
        locked=read_json(contract); operation_fields=read_json(operation_path)
        require(scene_fields(locked)==scene_fields(operation_fields),'Operation contract changes the locked scene, camera or geometry')
        if mode=='initialize':
            require(digest(operation_path)==digest(contract),'Initialization must use the original case contract')
        elif mode=='repair':
            require(operation['mode']=='repair' and operation['source']['sha256']==best['sha256'],'Repair operation must reference the actual historical best')
        else:
            require(operation['mode']==locked['mode'],'Independent operation changes the case mode')
            expected=original['sha256'] if locked['mode']=='convert' else None
            require((operation['source']['sha256'] if operation['source'] else None)==expected,'Independent operation must use the immutable original')
        receipt=verify(operation_path,candidate,item('shot_review'),item('anchor_spec',False),item('surface_review'))
        result['shot_receipt']=receipt
        if receipt['status'] not in ('pass','provisional'):reasons.append('shot-review-'+receipt['status'])
        if claimed_status=='pass' and receipt['status']!='pass':reasons.append('claimed-status-exceeds-shot-review')
        if original is not None:
            original_review=read_json(item('original_review'))
            result['original_review']=original_review
            require(isinstance(original_review,dict) and original_review.get('schema')==1 and original_review.get('case')==locked['case'] and original_review.get('original_sha256')==original['sha256'] and original_review.get('candidate_sha256')==digest(candidate),'Original comparison is not bound to this case, original and candidate')
            require(original_review.get('inspection_complete') is True,'Original comparison inspection is incomplete')
            comparisons=original_review.get('comparisons')
            require(isinstance(comparisons,dict) and set(comparisons)==set(ORIGINAL_DIMS),'Original comparison must cover all five preservation dimensions')
            for key,value in comparisons.items():
                require(isinstance(value,dict) and value.get('verdict') in ('same','better','worse','uncertain') and isinstance(value.get('evidence'),str) and value['evidence'].strip(),'Invalid original comparison: '+key)
                if value['verdict'] in ('worse','uncertain'):reasons.append('original-'+key+'-'+value['verdict'])
        else:
            require(manifest.get('original_review') is None,'First creation has no pre-existing original to compare')
            result['original_review']=None
    except (OSError,ValueError,KeyError,TypeError,ImportError) as exc:
        reasons.append('complete-evidence-invalid: '+str(exc))
    return result,reasons


def initial_rejections(folder):
    path=folder/'initial-rejections.json'
    records=read_json(path) if path.exists() else []
    require(isinstance(records,list),'Invalid initial rejection history')
    return records


def remember_initial_rejection(folder,event):
    records=initial_rejections(folder); records.append(event)
    fd,name=tempfile.mkstemp(dir=folder,prefix='.rejections-',suffix='.json')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as stream:
            json.dump(records,stream,ensure_ascii=False,indent=2);stream.flush();os.fsync(stream.fileno())
        os.replace(name,folder/'initial-rejections.json')
    finally:Path(name).unlink(missing_ok=True)


def finish_attempt(folder,state,case,candidate,candidate_sha,pixels,review,reasons,metrics=None,mask_record=None,protect_record=None,proof=None,decision=None):
    decision=decision or ('rejected' if reasons else 'promoted')
    require(digest(candidate)==candidate_sha and pixel_digest(candidate)==pixels,'Candidate changed during consideration')
    event={'at':now(),'decision':decision,'candidate_sha256':candidate_sha,'candidate_pixel_sha256':pixels,'reasons':reasons,'mask_audit':metrics,'mask_snapshot':mask_record,'protect_snapshot':protect_record,'review':review}
    if proof is not None:event['evidence']=proof
    if decision=='promoted':state['best']=snapshot(folder,candidate,review['absolute_status'],expected_sha=candidate_sha)
    state['history'].append(event);write_state(folder,state)
    return {'case':case,'decision':decision,'best':state['best'],'reasons':reasons,'mask_audit':metrics}


def initialize(workspace,case,contract,baseline,review,*,evidence=None,legacy=False):
    require(legacy or evidence is not None,'V2.1 initialization requires --evidence; legacy review alone cannot initialize a new approved base')
    if not legacy:
        import compact_store as store
        store.check_case(workspace,case);store.check_image(baseline)
    folder=case_folder(workspace,case)
    with lock_case(folder):
        require(not (folder/'state.json').exists(),'Case already exists')
        q=compile_contract(contract)
        if not legacy and q['source']:
            store.check_image(q['source']['path'])
        require(q['case']==case and q['mode'] in ('create','convert'),'Initialize with a matching create or convert contract')
        baseline_sha=digest(baseline); baseline_pixels=pixel_digest(baseline)
        a=rgb(baseline); expected=q['aspect'][0]/q['aspect'][1]
        require(abs((a.shape[1]/a.shape[0])/expected-1)<=.005,'Baseline ratio mismatch')
        r=read_json(review)
        source_sha=q['source']['sha256'] if q['source'] else None
        require(r.get('baseline_sha256')==baseline_sha and r.get('contract_sha256')==q['contract_sha256'] and r.get('source_sha256')==source_sha,'Baseline review binding mismatch')
        checks=[
            (r.get('scope_status')=='pass' and r.get('inspection_complete') is True and r.get('status') in ('provisional','pass') and isinstance(r.get('evidence'),str) and bool(r['evidence'].strip()),'baseline-visual-inspection-not-passed'),
            (r.get('deliverable_status')=='pass','baseline-not-standalone-scene'),
            (r.get('source_alignment')==('pass' if source_sha else 'not-applicable') and isinstance(r.get('source_evidence'),str) and bool(r['source_evidence'].strip()),'baseline-source-alignment-not-passed'),
            (not source_sha or r.get('conditioning_verified') is True,'baseline-reference-conditioning-unverified')]
        reasons=[reason for ok,reason in checks if not ok]
        if legacy:require(not reasons,'Baseline requires actual visual inspection: '+', '.join(reasons))
        prior=initial_rejections(folder); proof=None
        if not legacy:
            proof,proof_reasons=complete_evidence(evidence,contract,baseline,'initialize',q['source'],None,r.get('status'))
            reasons.extend(proof_reasons)
        if any(event.get('candidate_sha256')==baseline_sha or event.get('candidate_pixel_sha256')==baseline_pixels for event in prior):reasons.append('previously-rejected-initial-candidate')
        if reasons:
            event={'at':now(),'decision':'rejected','candidate_sha256':baseline_sha,'candidate_pixel_sha256':baseline_pixels,'reasons':reasons,'review':r,'evidence':proof}
            remember_initial_rejection(folder,event)
            return {'case':case,'decision':'rejected','best':None,'reasons':reasons}
        source=snapshot(folder,q['source']['path'],expected_sha=source_sha) if q['source'] else None
        best=snapshot(folder,baseline,r['status'],expected_sha=baseline_sha)
        shutil.copyfile(contract,folder/'shot-contract.json')
        require(digest(folder/'shot-contract.json')==q['contract_sha256'],'Contract changed during copy')
        s={'schema':3,'case':case,'contract_sha256':q['contract_sha256'],'source':source,'best':best,'initial':dict(best),'baseline_review':r,'history':prior}
        if not legacy:s.update(policy_version='2.1',baseline_evidence=proof)
        write_state(folder,s)
        return s


def consider(workspace,case,candidate,review,base=None,mask=None,protect=None,*,evidence=None,legacy=False):
    require(legacy or evidence is not None,'V2.1 consideration requires --evidence; legacy review alone cannot authorize promotion')
    if not legacy:
        import compact_store as store
        store.check_case(workspace,case);store.check_image(candidate);store.check_image(base)
    folder=case_folder(workspace,case)
    with lock_case(folder):
        s=load(folder,case); incumbent=immutable(folder,s['best']);r=read_json(review);ch=digest(candidate); ph=pixel_digest(candidate)
        require(not legacy or s.get('policy_version')!='2.1','A V2.1 case cannot use the legacy promotion path')
        sh=s['source']['sha256'] if s['source'] else None
        require(r.get('case')==case and r.get('baseline_sha256')==s['best']['sha256'] and r.get('candidate_sha256')==ch and r.get('contract_sha256')==s['contract_sha256'] and 'source_sha256' in r and r['source_sha256']==sh,'Stale or mismatched review binding')
        mode=r.get('mode'); require(mode in ('repair','independent'),'Invalid comparison mode')
        require(type(r.get('inspection_complete')) is bool and r.get('scope_status') in ('pass','fail','uncertain') and r.get('absolute_status') in ('pass','provisional','fail','unverified'),'Invalid review status')
        require(isinstance(r.get('summary'),str) and r['summary'].strip(),'Missing concrete review summary')
        comparisons=r.get('comparisons'); require(isinstance(comparisons,dict) and set(comparisons)==set(DIMS),'Review must cover exactly eight dimensions')
        for k,v in comparisons.items():
            require(isinstance(v,dict) and v.get('verdict') in ('same','better','worse','uncertain') and isinstance(v.get('evidence'),str) and v['evidence'].strip(),'Invalid review evidence: '+k)
        reasons=[]; metrics=None; mask_record=None; protect_record=None; proof=None
        incumbent_pixels=pixel_digest(incumbent)
        if not legacy and ph==incumbent_pixels:
            # No new image exists. Do not blacklist the retained best merely
            # because an editor returned it unchanged or re-encoded its PNG.
            return finish_attempt(folder,s,case,candidate,ch,ph,r,['unchanged-output-retained-incumbent'],decision='unchanged')
        if not legacy:
            proof,reasons=complete_evidence(evidence,folder/'shot-contract.json',candidate,mode,s['source'] or s['initial'],s['best'],r['absolute_status'])
        if r.get('source_alignment')!=('pass' if sh else 'not-applicable'):reasons.append('source-alignment-not-passed')
        if sh and mode=='independent' and r.get('conditioning_verified') is not True:reasons.append('original-source-conditioning-unverified')
        if not isinstance(r.get('source_evidence'),str) or not r['source_evidence'].strip():reasons.append('source-evidence-missing')
        if r.get('deliverable_status')!='pass':reasons.append('deliverable-not-standalone-scene')
        if r['scope_status']!='pass' or not r['inspection_complete']:reasons.append('scope-or-inspection-failed')
        if r['absolute_status'] not in ('pass','provisional') or (s['best']['status']=='pass' and r['absolute_status']!='pass'):reasons.append('absolute-gate-failed-or-demoted')
        if r.get('matched_run') is not True:reasons.append('invalid-run')
        if ch==s['best']['sha256'] or any(x['candidate_sha256']==ch and x['decision']=='rejected' for x in s['history']):reasons.append('identical-or-previously-rejected')
        if ph==incumbent_pixels or any(x.get('candidate_pixel_sha256')==ph and x['decision']=='rejected' for x in s['history']):reasons.append('identical-or-previously-rejected-pixels')
        verdicts={k:v['verdict'] for k,v in comparisons.items()}
        reasons.extend(k+'-'+v for k,v in verdicts.items() if v in ('worse','uncertain'))
        if 'better' not in verdicts.values():reasons.append('no-proven-improvement')
        if not legacy and reasons:
            # Persist an explicit visual veto even if later mask inputs are
            # absent or malformed. Fixing those inputs cannot erase the veto.
            return finish_attempt(folder,s,case,candidate,ch,ph,r,reasons,proof=proof)
        if mode=='repair':
            require(base is not None and mask is not None,'Repair requires actual base and explicit mask')
            require(r.get('mask_sha256')==digest(mask) and r.get('actual_base_sha256')==digest(base),'Mask/base evidence mismatch')
            if digest(base)!=s['best']['sha256']:reasons.append('base-not-historical-best')
            if r.get('conditioning_verified') is not True:reasons.append('conditioning-unverified')
            metrics=audit(incumbent,candidate,mask)
            require(metrics['mask_sha256']==r['mask_sha256'] and metrics['base_sha256']==s['best']['sha256'] and metrics['candidate_sha256']==ch,'Inputs changed during audit')
            mask_record=snapshot(folder,mask,expected_sha=r['mask_sha256'])
            if not metrics['pass']:reasons.append(metrics['reason'])
            if r.get('repair_route')=='registered-patch' or r.get('protect_sha256') is not None or protect is not None:
                require(protect is not None and r.get('protect_sha256')==digest(protect),'Missing or mismatched protected-anchor mask')
                b=rgb(incumbent); c=rgb(candidate); pinned=binary(protect,b.shape[:2]); permitted=binary(mask,b.shape[:2])
                require(np.any(pinned&permitted),'Protected anchors must intersect the repair permission mask')
                protect_record=snapshot(folder,protect,expected_sha=r['protect_sha256'])
                if b.shape==c.shape:
                    metrics['protected_anchor_changed_pixels']=int((np.any(b!=c,axis=2)&pinned).sum())
                    if metrics['protected_anchor_changed_pixels']:reasons.append('protected-structural-anchor-changed')

        else:
            require(base is None and mask is None and protect is None and r.get('protect_sha256') is None and r.get('mask_sha256') is None and r.get('actual_base_sha256') is None,'Independent run cannot reuse a repair base/mask')
            if rgb(incumbent).shape!=rgb(candidate).shape:reasons.append('dimensions-changed')
        return finish_attempt(folder,s,case,candidate,ch,ph,r,reasons,metrics,mask_record,protect_record,proof)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--workspace',required=True);sub=p.add_subparsers(dest='cmd',required=True)
    for cmd in ('init','consider','status'):
        t=sub.add_parser(cmd);t.add_argument('--case',required=True)
        if cmd=='init':
            for x in ('contract','baseline','review'):t.add_argument('--'+x,required=True)
            t.add_argument('--evidence',required=True)
        elif cmd=='consider':
            t.add_argument('--candidate',required=True);t.add_argument('--review',required=True);t.add_argument('--base');t.add_argument('--mask');t.add_argument('--protect')
            t.add_argument('--evidence',required=True)
    a=p.parse_args()
    if a.cmd=='init':r=initialize(a.workspace,a.case,a.contract,a.baseline,a.review,evidence=a.evidence)
    elif a.cmd=='consider':r=consider(a.workspace,a.case,a.candidate,a.review,a.base,a.mask,a.protect,evidence=a.evidence)
    else:
        folder=case_folder(a.workspace,a.case)
        with lock_case(folder):r=load(folder,a.case)
    print(json.dumps(r,indent=2,ensure_ascii=False));return 2 if r.get('decision')=='rejected' else 0

if __name__=='__main__':raise SystemExit(main())
