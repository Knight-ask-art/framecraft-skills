#!/usr/bin/env python3
"""Deterministic metadata retrieval and input planning. No model/network calls, no promotion."""
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import argparse, hashlib, json, struct
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SCENES = {'natural','architecture','interior','industrial'}
TAG_ALIASES = {'峡谷':'sandstone','砂岩':'sandstone','岩层':'strata','裂隙':'fracture','岩石':'rock','悬挑':'overhang','干河道':'dry-channel','海岸':'coast','岸线':'shoreline','楼梯':'stairs','扶手':'railing','栏杆':'railing','窗户':'window','梁架':'beam','机械':'machine','砖石':'masonry','拱门':'arch','透视':'perspective','遮挡':'occlusion','排线':'hatching','光影':'neutrality','线重':'line-weight','几何':'geometry','细节':'detail','植被':'vegetation','接触':'contact','节点':'joint'}
# Exact tags, not substring matching: 玻璃色 (a color) is not a glass pane.
TAG_ALIASES.update({
    '玻璃': 'glass', '地板': 'floor', '天花板': 'ceiling', '门洞': 'door',
    '台阶': 'stairs', '窗框': 'window', '屋顶': 'roof', '钢梁': 'beam',
    '管道': 'pipe', '钢材': 'steel', '街道': 'street', '海岸线': 'shoreline',
    '断面': 'plane-break', '接缝': 'joint', '线条粗细': 'line-weight',
    '原图绑定': 'binding', '错景': 'wrong-scene',
})
ROLES = {'source':{'benchmark_target','structure','pair_before'},'drawing':{'finish','pair_after'},'crop':{'stroke'},'failure':{'diagnosis'},'incumbent':{'same_case_comparison'}}

def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def image_identity(p):
    with Image.open(p) as img:
        im=img.convert('RGB'); size=list(im.size)
        return size, hashlib.sha256(struct.pack('>II',*size)+im.tobytes()).hexdigest()

def resolve(root,path):
    r=Path(root).resolve(); p=(r/path).resolve()
    if not p.is_relative_to(r) or not p.is_file(): raise ValueError('missing/unsafe asset: '+str(path))
    return p

def validate_full(root,cat):
    if cat.get('schema')!=1: raise ValueError('unsupported schema')
    a={}; deny=set(cat['denied_sha256']); deny_pix=set(cat['denied_pixel_sha256']); seen={}
    for rec in cat['assets']:
        rid=rec['id']
        if rid in a: raise ValueError('duplicate ID: '+rid)
        if rec['scene'] not in SCENES or not set(rec['roles']) or not set(rec['roles'])<=ROLES[rec['kind']]: raise ValueError('invalid role: '+rid)
        p=resolve(root,rec['path']); dims,pixel=image_identity(p)
        if sha(p)!=rec['sha256'] or dims!=rec['size'] or pixel!=rec['pixel_sha256']: raise ValueError('asset identity changed: '+rid)
        if not rec.get('provenance') or not rec.get('rights') or not rec.get('note'): raise ValueError('missing provenance/rights/review: '+rid)
        if rec['kind']=='failure' and (rec['sha256'] not in deny or pixel not in deny_pix): raise ValueError('failure missing from deny list: '+rid)
        if rec['kind']!='failure' and (rec['sha256'] in deny or pixel in deny_pix): raise ValueError('rejected alias: '+rid)
        if pixel in seen and rec['kind']!='failure' and seen[pixel]!='failure': raise ValueError('duplicate positive pixel identity: '+rid)
        seen[pixel]=rec['kind']; a[rid]=rec
    for rec in a.values():
        if rec['kind']=='crop':
            parent=a[rec['parent']]
            if parent['family']!=rec['family'] or parent['kind']!='drawing' or 'finish' not in parent['roles']: raise ValueError('invalid crop parent')
            x0,y0,x1,y1=rec['crop']; w,h=parent['size']
            if not (0<=x0<x1<=w and 0<=y0<y1<=h): raise ValueError('crop bounds')
            with Image.open(resolve(root,parent['path'])) as source, Image.open(resolve(root,rec['path'])) as crop:
                q=source.convert('RGB').crop(rec['crop']); c=crop.convert('RGB')
                if q.size!=c.size or q.tobytes()!=c.tobytes(): raise ValueError('crop is not exact native parent pixels')
    pairs=set()
    for pair in cat['pairs']:
        if pair['id'] in pairs: raise ValueError('duplicate pair')
        pairs.add(pair['id']); before,after=a[pair['before']],a[pair['after']]
        if 'pair_before' not in before['roles'] or 'pair_after' not in after['roles'] or before['family']!=after['family'] or before['family']!=pair['family'] or before['scene']!=after['scene'] or before['scene']!=pair['scene'] or before['size']!=after['size']: raise ValueError('invalid pair roles or alignment')
        if pair['quality']!='research-preview' or pair['alignment']!='provisional': raise ValueError('new verified pairs require audited intake schema revision; cannot promote by flag')
        if pair.get('detail') and a[pair['detail']].get('parent')!=after['id']: raise ValueError('detail not from pair after')
    return a

def validate(root,cat):
    import compact_store as store
    if store.has_store(root) and not store.all_restored(root):
        return store.validate_index(root,cat)
    return validate_full(root,cat)

def tags_for(raw):
    out=set()
    for t in raw:
        t=t.strip().lower()
        if t: out.add(TAG_ALIASES.get(t,t.replace(' ','-')))
    return out

def rank(rec,tags):
    return len(tags & set(rec['tags']))

def retrieve(root,cat,cards,scene,tags,case,family,target=None,research=False):
    assets=validate(root,cat); ts=tags_for(tags); excluded=set(cat['holdout_families'])|{family}; target_hash=target_pixel=None
    if target:
        import compact_store as store
        store.check_image(target,root)
        target_hash=sha(target); _,target_pixel=image_identity(target)
        # Catch a held-out or same-family target passed under another name.
        excluded|={a['family'] for a in assets.values() if a['sha256']==target_hash or a['pixel_sha256']==target_pixel}
    eligible=lambda a: a['scene']==scene and a['family'] not in excluded and a['sha256']!=target_hash and a['pixel_sha256']!=target_pixel and a['rights'] in {'project-internal-research-only','public-domain','explicitly-licensed-reference'}
    def refs(role):
        return sorted([a for a in assets.values() if eligible(a) and role in a['roles'] and rank(a,ts)>0 and (a['quality']!='research-preview' or research)],key=lambda a:(-rank(a,ts),a['id']))
    rules=sorted([c for c in cards['cards'] if c['scene'] in {scene,'all'} and rank(c,ts)>0],key=lambda c:(-rank(c,ts),c['scene']=='all',c['id']))
    if len(rules) > 6:
        # Reserve room for explicitly requested source checks before truncation.
        # Perspective/occlusion alone need not imply conversion or image binding.
        preserve = {'G03': 'geometry' in ts, 'G05': bool(ts & {'binding', 'wrong-scene'})}
        rules.sort(key=lambda card: not preserve.get(card['id'], False))
        rules = rules[:6]
    if not rules: rules=[c for c in cards['cards'] if c['scene']=='all'][:3]
    finish=refs('finish'); structure=refs('structure'); pairlist=[]
    if research:
        for p in cat['pairs']:
            a,b=assets[p['before']],assets[p['after']]
            if eligible(a) and eligible(b) and rank(b,ts)>0: pairlist.append(p)
        pairlist.sort(key=lambda p:(-rank(assets[p['after']],ts),p['id']))
    failures=sorted([a for a in assets.values() if 'diagnosis' in a['roles'] and a['scene']==scene and rank(a,ts)>0],key=lambda a:(-rank(a,ts),a['id']))[:3]
    best=[a for a in assets.values() if a['kind']=='incumbent' and a.get('case')==case
          and a['scene']==scene and a['family']==family]
    return {'status':'retrieval-only','method':'scene + explicit normalized semantic tags; not embedding or image similarity','scene':scene,'case':case,'family':family,'tags':sorted(ts),'excluded_families':sorted(excluded),'rules':rules,'structure_review_only':structure[:2],'finish_research_only':finish[:1],'pair_research_only':pairlist[:1],'diagnosis_review_only':[{'id':a['id'],'note':a['note']} for a in failures],'same_case_comparison':best,'production_gold_count':0,'reference_binding_verified':False,'visual_quality_validated':False}

def plan(root,cat,retrieval,mode,target,capacity,explicit_binding,isolated):
    assets=validate(root,cat); out={'requested_arm':mode,'status':'blocked','inputs':[],'execution_claim':False,'reference_binding_verified':False,'visual_acceptance':False,'reason':None}
    if not target or not Path(target).is_file(): out['reason']='actual target bytes required';return out
    size,pixel=image_identity(target); th=sha(target)
    if th in cat['denied_sha256'] or pixel in cat['denied_pixel_sha256']:out['reason']='rejected target/base identity';return out
    import compact_store as store
    try:store.check_image(target,root)
    except ValueError as e:out['reason']=str(e);return out
    known=[a for a in assets.values() if a['sha256']==th or a['pixel_sha256']==pixel]
    if any(a['kind'] in {'drawing','crop','failure','incumbent'} for a in known):out['reason']='known drawing/crop/incumbent cannot be conversion target in this planner; repair uses strict case gate';return out
    if not explicit_binding or not isolated:out['reason']='controlled arms require explicit actual input selection and isolation; text-only analysis is not B/C/D';return out
    need={'A':1,'B':2,'C':3,'D':4}[mode]
    if capacity<need:out['reason']='adapter image capacity insufficient';return out
    rows=[]
    if mode=='B':
        if not retrieval['finish_research_only']:out['reason']='no eligible reviewed finish example';return out
        rows=[(retrieval['finish_research_only'][0],'finish-only')]
    if mode in {'C','D'}:
        if not retrieval['pair_research_only']:out['reason']='no eligible reviewed pair';return out
        pair=retrieval['pair_research_only'][0];rows=[(assets[pair['before']],'example-before'),(assets[pair['after']],'example-after')]
        if mode=='D':
            if not pair.get('detail'):out['reason']='no verified native detail crop';return out
            rows.append((assets[pair['detail']],'example-stroke-only'))
    if any(a['family'] in retrieval['excluded_families'] or a['sha256']==th or a['pixel_sha256']==pixel for a,_ in rows):out['reason']='target leakage';return out
    # A preview or a catalog record is not an actual original input.
    for a,role in rows:
        try:
            p=resolve(root,a['path'])
            if sha(p)!=a['sha256'] or image_identity(p)!=(a['size'],a['pixel_sha256']):raise ValueError('identity mismatch')
        except (OSError,ValueError):
            out['reason']='exact original unavailable; restore archive asset '+a['id'];return out
    out.update(status='ready-for-actual-preflight-not-executed',reason='research only; assert real adapter capability before execution; record actual receipt afterwards',inputs=[{'role':'target-only-geometry','path':str(Path(target).resolve()),'sha256':th,'size':size}]+[{'role':role,'path':str(resolve(root,a['path'])),'sha256':a['sha256'],'id':a['id']} for a,role in rows]);return out

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--root',type=Path,default=ROOT);sp=p.add_subparsers(dest='cmd',required=True);sp.add_parser('validate')
    for cmd in ['retrieve','plan']:
        s=sp.add_parser(cmd, help='A: local target only; B/C/D: matching original files required (not bundled)' if cmd=='plan' else 'look up text rules and metadata only');s.add_argument('--scene',choices=sorted(SCENES),required=True);s.add_argument('--case',required=True);s.add_argument('--family',required=True);s.add_argument('--tags',nargs='*',default=[]);s.add_argument('--target',type=Path);s.add_argument('--research',action='store_true')
        if cmd=='plan':s.add_argument('--arm',choices=list('ABCD'),required=True);s.add_argument('--capacity',type=int,default=0);s.add_argument('--explicit-binding',action='store_true');s.add_argument('--isolated',action='store_true')
    q=p.parse_args(); root=q.root;cat=load(root/'references/v24/catalog.json'); cards=load(root/'references/v24/structure-cards.json')
    try:
        if q.cmd=='validate':out={'status':'valid','assets':len(validate(root,cat)),'original_verification':'compact-metadata-and-present-previews' if (root/'references/v26/store.json').exists() else 'full-originals','pairs':len(cat['pairs']),'cards':len(cards['cards']),'visual_quality_validated':False}
        else:
            # Let plan issue its normal missing-input receipt before retrieval
            # tries to hash a local image that is no longer on disk.
            target = q.target
            if q.cmd == 'plan' and target and not target.is_file():
                target = None
            out=retrieve(root,cat,cards,q.scene,q.tags,q.case,q.family,target,q.research)
            if q.cmd=='plan':out=plan(root,cat,out,q.arm,target,q.capacity,q.explicit_binding,q.isolated)
        print(json.dumps(out,ensure_ascii=False,indent=2));return 2 if out['status']=='blocked' else 0
    except (ValueError,KeyError,OSError) as e:
        print(json.dumps({'status':'invalid','reason':str(e)},ensure_ascii=False));return 2
if __name__=='__main__':sys.exit(main())
