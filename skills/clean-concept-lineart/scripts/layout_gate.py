#!/usr/bin/env python3
"""Review-evidence gate for character and scene layout. No automated visual scoring.
Environment cases continue using local_gate.py. Workspace history is independent.
"""
import argparse, json, re, sys
from pathlib import Path
from regression_guard import lock_case, write_state, save_image, digest, now
from visual_kb import image_identity
from layout_kb import load_catalog, ROOT

BASE=('deliverable','camera','pose_accuracy','anatomy','balance','placement','occlusion','realism','line_utility','neutrality','detail_discipline')
SCENE=('environment_geometry','human_environment_scale','composition','interaction')
ACTOR=('pose','anatomy','support','placement','facing','occlusion')
PHYSICAL=('camera','pose_accuracy','anatomy','balance','placement','occlusion','realism')
IDENT=re.compile(r'[a-z0-9][a-z0-9-]{0,79}\Z')

def need(x,msg):
    if not x:raise ValueError(msg)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def txt(x):return isinstance(x,str) and bool(x.strip())
def ident(x):return isinstance(x,str) and bool(IDENT.fullmatch(x))
def dims(mode):return BASE+(SCENE if mode=='scene' else ())
def physical(mode):return PHYSICAL+(SCENE if mode=='scene' else ())
def identity(p):
    size,pixel=image_identity(p);return {'sha256':digest(p),'pixel_sha256':pixel,'size':size}
def eq(a,b):return a['sha256']==b['sha256'] or a['pixel_sha256']==b['pixel_sha256']

def contract(q):
    need(q.get('schema')==1 and ident(q.get('case')) and q.get('mode') in ('character','scene'),'invalid layout contract identity/mode')
    need(q.get('operation') in ('create','convert'),'use create/convert for locked case; revision is a separate review operation')
    need(txt(q.get('camera')) and txt(q.get('environment')) and txt(q.get('framing')),'camera, environment and framing are required')
    a=q.get('aspect');need(isinstance(a,list) and len(a)==2 and all(type(x) is int and x>0 for x in a),'positive integer aspect pair required')
    actors=q.get('actors');need(isinstance(actors,list) and bool(actors),'explicit cast required')
    ids=set()
    for x in actors:
        need(ident(x.get('id')) and x['id'] not in ids,'unique actor IDs required');ids.add(x['id'])
        for k in ('action','placement','depth','facing','support','silhouette'):need(txt(x.get(k)),'actor '+x['id']+' missing '+k)
    rs=q.get('relationships');need(isinstance(rs,list),'explicit relationships array required');rids=set()
    for r in rs:
        need(ident(r.get('id')) and r['id'] not in rids,'unique relationship IDs required');rids.add(r['id'])
        need(isinstance(r.get('actors'),list) and bool(r['actors']) and len(set(r['actors']))==len(r['actors']) and set(r['actors'])<=ids,'relationship must name existing actor(s)')
        need(txt(r.get('constraint')),'missing relationship constraint')
    for k in ('preserve','exclude'):need(isinstance(q.get(k),list) and all(txt(x) for x in q[k]),k+' must be text list')
    if q['operation']=='convert':need(isinstance(q.get('source_sha256'),str) and re.fullmatch('[a-f0-9]{64}',q['source_sha256']),'conversion requires exact source hash')
    else:need(q.get('source_sha256') is None,'creation has no immutable source')
    return q

def review_set(rows,keys,allowed,label):
    need(isinstance(rows,dict) and set(rows)==set(keys),label+' must cover exact required keys')
    for k,v in rows.items():need(isinstance(v,dict) and v.get('verdict') in allowed and txt(v.get('evidence')),label+': invalid '+k)
    return [label+'-'+k+'-'+v['verdict'] for k,v in rows.items() if v['verdict'] in ('fail','worse','uncertain')]

def inspect(q,r,cand,ch,source,initial,best):
    need(r.get('schema')==1 and r.get('case')==q['case'] and r.get('mode')==q['mode'],'review case/mode mismatch')
    for k,v in [('contract_sha256',ch),('candidate_sha256',cand['sha256']),('source_sha256',source['sha256'] if source else None),('best_sha256',best['sha256'] if best else None),('original_sha256',(source or initial)['sha256'] if source or initial else None)]:need(r.get(k)==v,'stale or mismatched '+k)
    need(r.get('inspection_complete') is True,'reviewer must inspect whole frame, thumbnail and native regions')
    gen=r.get('generation',{});need(gen.get('kind')=='generative-image-model' and txt(gen.get('tool')) and txt(gen.get('output_id')) and txt(gen.get('evidence')),'actual generation receipt required; code-generated art ineligible')
    op=r.get('operation');need(op in ('independent','full-frame-repair'),'strict masked local edits are not implemented in this gate')
    need(op!='full-frame-repair' or best is not None,'repair requires approved same-case best')
    expected=best if op=='full-frame-repair' else source
    need(r.get('attached_base_sha256')==(expected['sha256'] if expected else None),'wrong actual base/source')
    need(r.get('reference_status') in ('verified','unverified','not-applicable') and txt(r.get('reference_evidence')),'reference status and evidence required')
    reasons=[]
    if r['reference_status']!=('verified' if expected else 'not-applicable'):reasons.append('reference-binding-not-verified')
    w,h=cand['size'];aw,ah=q['aspect']
    if abs((w/h)/(aw/ah)-1)>.005:reasons.append('aspect-mismatch')
    if source and eq(cand,source):reasons.append('identical-to-source')
    reasons+=review_set(r.get('dimensions'),dims(q['mode']),('pass','fail','uncertain'),'absolute')
    ids=[a['id'] for a in q['actors']];rs=[x['id'] for x in q['relationships']]
    ar=r.get('actor_reviews');need(isinstance(ar,dict) and set(ar)==set(ids),'every actor must be reviewed separately')
    for aid in ids:reasons+=review_set(ar[aid],ACTOR,('pass','fail','uncertain'),'actor-'+aid)
    reasons+=review_set(r.get('relationship_reviews'),rs,('pass','fail','uncertain'),'relationship')
    regions=r.get('regions');need(isinstance(regions,list) and len(regions)>=3,'inspect at least three native regions')
    required={'actor:'+i for i in ids}|{'relation:'+i for i in rs}|({'environment'} if q['mode']=='scene' else set())|{'composition'}
    covered=set();boxes=set()
    for region in regions:
        b=region.get('box');need(isinstance(b,list) and len(b)==4 and all(type(i) is int for i in b) and 0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h,'invalid native crop')
        need(tuple(b) not in boxes,'duplicate native region');boxes.add(tuple(b))
        ts=region.get('targets');need(isinstance(ts,list) and bool(ts) and set(ts)<=required,'unknown or empty crop targets');covered.update(ts)
        need(region.get('verdict') in ('pass','fail','uncertain') and txt(region.get('evidence')),'invalid region evidence')
        if region['verdict']!='pass':reasons.append('region-'+region['verdict'])
    need(required<=covered,'missing native crop coverage of actor, contact, composition or environment')
    original=source or initial
    if original:
        reasons+=review_set(r.get('original_comparison'),physical(q['mode']),('same','better','worse','uncertain'),'original')
        ac=r.get('actor_original_comparisons');need(isinstance(ac,dict) and set(ac)==set(ids),'missing per-actor original comparison')
        for aid in ids:reasons+=review_set(ac[aid],ACTOR,('same','better','worse','uncertain'),'original-actor-'+aid)
        reasons+=review_set(r.get('relationship_original_comparisons'),rs,('same','better','worse','uncertain'),'original-relationship')
    else:
        for k in ('original_comparison','actor_original_comparisons','relationship_original_comparisons'):need(r.get(k) is None,'first creation has no '+k)
    if best:
        bc=r.get('best_comparison');reasons+=review_set(bc,dims(q['mode']),('same','better','worse','uncertain'),'best')
        if not any(v['verdict']=='better' for v in bc.values()):reasons.append('no-observable-improvement')
        abr=r.get('actor_best_comparisons');need(isinstance(abr,dict) and set(abr)==set(ids),'missing per-actor comparison to best')
        for aid in ids:reasons+=review_set(abr[aid],ACTOR,('same','better','worse','uncertain'),'best-actor-'+aid)
        reasons+=review_set(r.get('relationship_best_comparisons'),rs,('same','better','worse','uncertain'),'best-relationship')
    else:
        for k in ('best_comparison','actor_best_comparisons','relationship_best_comparisons'):need(r.get(k) is None,'no incumbent for '+k)
    return reasons

def snapshot(folder,p,expected):
    need(identity(p)==expected,'image changed after review');out=dict(expected);out['path']=save_image(folder,Path(p),expected['sha256']);return out

def verify_snapshot(folder,x):
    if x is None:return
    p=(folder/x['path']).resolve();need(p.parent==(folder/'approved').resolve() and p.is_file() and identity(p)=={k:x[k] for k in ('sha256','pixel_sha256','size')},'immutable image changed or missing')

def decide(workspace,contract_path,candidate,review_path,source_path=None,*,root=ROOT):
    workspace=Path(workspace).resolve();q=contract(read(contract_path));ch=digest(contract_path);cand=identity(candidate);r=read(review_path);folder=workspace/q['case']
    import compact_store as store
    store.check_case(workspace,q['case'],root)
    store.check_image(candidate,root);store.check_image(source_path,root)
    cat=load_catalog(root);denied_sha=set(cat['denied_sha256']);denied_pix=set(cat['denied_pixel_sha256'])
    with lock_case(workspace):
        # The workspace is dedicated to V2.5 layout cases. Do not mix legacy states.
        for sp in workspace.glob('*/state.json'):
            st=read(sp);need(st.get('schema')=='layout-v25','unexpected case schema; separate legacy workspace')
            for ev in st['history']:
                if ev['decision']=='rejected':denied_sha.add(ev['candidate']['sha256']);denied_pix.add(ev['candidate']['pixel_sha256'])
        if (folder/'state.json').exists():
            state=read(folder/'state.json');need(state['contract_sha256']==ch and digest(folder/'contract.json')==ch,'immutable contract changed')
            for k in ('source','initial','best'):verify_snapshot(folder,state[k])
            need(source_path is None or (state['source'] and identity(source_path)=={k:state['source'][k] for k in ('sha256','pixel_sha256','size')}),'source changed')
        else:
            src=identity(source_path) if source_path else None
            need((src['sha256'] if src else None)==q.get('source_sha256'),'exact conversion source required')
            if src:need(src['sha256'] not in denied_sha and src['pixel_sha256'] not in denied_pix,'rejected image cannot be immutable source')
            state={'schema':'layout-v25','case':q['case'],'mode':q['mode'],'contract_sha256':ch,'source':src,'initial':None,'best':None,'history':[]}
        need(cand['sha256'] not in denied_sha and cand['pixel_sha256'] not in denied_pix,'previously rejected identity; cannot retry under new case')
        # No promotion if candidate is the same pixels as the best.
        if state['best'] and eq(cand,state['best']):return {'decision':'unchanged','best':state['best'],'reasons':['same decoded pixels']}
        reasons=inspect(q,r,cand,ch,state['source'],state['initial'],state['best'])
        need(identity(candidate)==cand and digest(contract_path)==ch,'candidate/contract changed during review')
        new=not (folder/'state.json').exists();folder.mkdir(exist_ok=True)
        if new:
            (folder/'contract.json').write_bytes(Path(contract_path).read_bytes());need(digest(folder/'contract.json')==ch,'contract copy mismatch')
            if state['source']:state['source']=snapshot(folder,source_path,state['source'])
        decision='rejected' if reasons else ('promoted' if state['best'] else 'initialized')
        if not reasons:
            state['best']=snapshot(folder,candidate,cand)
            if state['initial'] is None:state['initial']=state['best'].copy()
        state['history'].append({'at':now(),'decision':decision,'candidate':cand,'reasons':reasons,'review':r,'review_sha256':digest(review_path)})
        write_state(folder,state)
        return {'decision':decision,'case':q['case'],'best':state['best'],'reasons':reasons,'note':'review-attestation checks, not automatic visual quality or model-binding verification'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--contract',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--review',type=Path,required=True);p.add_argument('--source',type=Path);a=p.parse_args()
    try:
        r=decide(a.workspace,a.contract,a.candidate,a.review,a.source);print(json.dumps(r,ensure_ascii=False,indent=2));return 2 if r['decision']=='rejected' else 0
    except (ValueError,OSError,KeyError,TypeError) as e:print(json.dumps({'decision':'blocked','reason':str(e)},ensure_ascii=False));return 2
if __name__=='__main__':sys.exit(main())
