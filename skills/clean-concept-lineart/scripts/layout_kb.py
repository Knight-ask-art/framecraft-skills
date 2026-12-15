#!/usr/bin/env python3
"""V2.5 mode-separated knowledge retrieval. No generation, embeddings or quality claims."""
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import argparse, json
from pathlib import Path
import visual_kb as legacy
ROOT=Path(__file__).resolve().parents[1]
MODES={'environment','character','scene'}
SETTINGS=legacy.SCENES|{'fantasy','none'}
ALIASES={
    '\u52a8\u4f5c':'action','\u59ff\u6001':'pose','\u91cd\u5fc3':'balance','\u7ad9\u4f4d':'placement',
    '\u4eba\u7269':'pose','\u5173\u8282':'joints','\u4eba\u4f53':'anatomy','\u6bd4\u4f8b':'scale',
    '\u4e92\u52a8':'interaction','\u6784\u56fe':'composition','\u955c\u5934':'camera','\u884c\u8d70':'walk',
    '\u8dd1\u6b65':'run','\u8df3\u8dc3':'jump','\u5750\u59ff':'sit','\u8dea\u59ff':'kneel',
    '\u6293\u63e1':'grasp','\u89c6\u7ebf':'gaze','\u526a\u5f71':'silhouette','\u5730\u9762':'ground',
    '\u5e7b\u60f3':'fantasy','\u5c42\u6b21':'hierarchy','\u7a7a\u95f4':'depth','\u753b\u5e45':'framing'}
ALIASES.update({
    '坐下': 'sit', '起跳': 'jump', '手势': 'gesture', '道具': 'prop',
    '走位': 'blocking', '前后遮挡': 'overlap', '支撑': 'support',
    '前景': 'foreground', '中景': 'midground', '背景': 'background',
    '跪姿': 'kneel', '转体': 'twist', '视线方向': 'gaze',
})
CORE={'environment':('E25-01','E25-02','E25-05'),'character':('C25-01','C25-02','C25-04','C25-12','C25-14'),'scene':('S25-01','S25-02','S25-03','S25-07','S25-12')}

def load_catalog(root=ROOT):
    root=Path(root);cat=legacy.load(root/'references/v24/catalog.json')
    extra=legacy.load(root/'references/v25/extra-failures.json')
    if extra.get('schema')!=1:raise ValueError('unsupported added failures')
    for a in extra['assets']:
        if a['kind']!='failure' or a['roles']!=['diagnosis']:raise ValueError('only failure additions allowed')
        cat['assets'].append(a);cat['denied_sha256'].append(a['sha256']);cat['denied_pixel_sha256'].append(a['pixel_sha256'])
    legacy.validate(root,cat)
    return cat

def norm(tags):return legacy.tags_for([ALIASES.get(t.strip(),t) for t in tags])

def select(cards,mode,tags,limit=8):
    pool=[c for c in cards if c['mode']==mode]; byid={c['id']:c for c in pool}
    result=[byid[i] for i in CORE[mode]]
    remaining=sorted([c for c in pool if c not in result and tags.intersection(c['tags'])],key=lambda c:(-len(tags.intersection(c['tags'])),c['id']))
    return (result+remaining)[:limit]

def route(mode,setting,analog=None):
    if mode not in MODES or setting not in SETTINGS:raise ValueError('unknown mode or setting')
    if mode=='character':
        if setting!='none' or analog:raise ValueError('character mode uses neutral ground; use scene for meaningful environment')
        return None
    if setting=='fantasy':
        if analog not in legacy.SCENES:raise ValueError('fantasy needs a physical analogue, not a new fake catalog category')
        return analog
    if setting not in legacy.SCENES or analog:raise ValueError('environment/scene requires a setting; analogue only for fantasy')
    return setting

def retrieve(mode,setting,tags,case,family,*,analog=None,root=ROOT,target=None,research=False):
    root=Path(root);scene=route(mode,setting,analog);ts=norm(tags);cat=load_catalog(root)
    if target:
        import compact_store as store
        store.check_image(target,root)
        _,pix=legacy.image_identity(target)
        if legacy.sha(target) in cat['denied_sha256'] or pix in cat['denied_pixel_sha256']:raise ValueError('rejected image cannot be source/base/reference')
    data=legacy.load(root/'references/v25/layout-cards.json'); cards=data['cards']
    groups=[mode] if mode!='scene' else ['scene','character','environment']
    # Both catalogs must use the resolved physical setting. Generic staging tags
    # alone do not imply machinery, architecture or terrain. Keep explicit props
    # (e.g. a machine inside a courtyard) and leave the user's reported tags intact.
    env_tags=(ts-{'composition','layout','scale','fantasy'})|{scene} if scene else set()
    rules={m:select(cards,m,env_tags if m=='environment' else ts,8 if m==mode else 6) for m in groups}
    env=None
    if scene:
        env=legacy.retrieve(root,cat,legacy.load(root/'references/v24/structure-cards.json'),scene,ts,case,family,target,research if mode=='environment' else False)
        if mode=='scene':
            # Environment rules are useful; unrelated pictures cannot establish actor layout.
            env={k:env[k] for k in ('rules','excluded_families','diagnosis_review_only')}
    return {'schema':1,'mode':mode,'setting':setting,'analogue':scene,'case':case,'family':family,'tags':sorted(ts),'rules_by_mode':rules,'environment_knowledge':env,'character_or_scene_visual_pairs':[],'visual_pair_status':'no approved character or scene visual pairs; rules-only retrieval','generation_inputs':[],'visual_acceptance':False,'reference_binding_verified':False,'method':'explicit mode + semantic tags; no embeddings; no automatic image attachment'}

def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='cmd',required=True);s.add_parser('validate');q=s.add_parser('retrieve');q.add_argument('--mode',choices=sorted(MODES),required=True);q.add_argument('--setting',choices=sorted(SETTINGS),required=True);q.add_argument('--analog',choices=sorted(legacy.SCENES));q.add_argument('--tags',nargs='*',default=[]);q.add_argument('--case',required=True);q.add_argument('--family',required=True);q.add_argument('--target',type=Path);q.add_argument('--research',action='store_true');a=p.parse_args()
    try:
        if a.cmd=='validate':
            cat=load_catalog();cards=legacy.load(ROOT/'references/v25/layout-cards.json')['cards'];result={'status':'pass','catalog_assets':len(cat['assets']),'new_cards':len(cards),'validation_scope':'compact metadata and present files' if (ROOT/'references/v26/store.json').is_file() else 'full original files','positive_production_gold':0,'visual_acceptance':False}
        else:result=retrieve(a.mode,a.setting,a.tags,a.case,a.family,analog=a.analog,target=a.target,research=a.research)
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    except (ValueError,KeyError,OSError,TypeError) as e:print(json.dumps({'status':'blocked','reason':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
