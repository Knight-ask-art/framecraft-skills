#!/usr/bin/env python3
"""Export the native neutral Handoff 2.0 contract; no model compilation."""
import argparse
import json
from pathlib import Path
from light_color import read_json, LOCK_LABELS
from visual_engine import graph_hash
from collaborate import compose
from render_packet import prepare
from handoff_contract import PROTOCOL, need, sha, digest, seal, validate_handoff, read

AXIS={'light':'illumination','surface':'surface','value':'value','color':'color','medium':'medium','attention':'attention','texture':'texture'}


def relation(rid,text,kind='legacy_clause',strength='required',intent='design',targets=(),sources=(),dimensions=(),review='Review the actual visible relationship in the current target.',origin=None):
    return {'id':rid,'kind':kind,'strength':strength,'intent':intent,'origin':origin or {'kind':'unknown','note':'Unstructured legacy clause; preserve its meaning, do not infer physical facts.'},'targets':list(targets),'sources':list(sources),'dimensions':list(dimensions),'fallback_text':text,'review':review,'requires':[]}


def legacy_id(text):return 'legacy:'+sha(text.encode('utf-8')).split(':')[1]


def reference_rows(packet,asset_paths):
    known={r['id'] for r in packet['references']}
    need(set(asset_paths)<=known,'E_UNKNOWN_ASSET: explicit local asset map must reference authorized IDs')
    rows=[]
    for r in packet['references']:
        need(r['role']!='baseline','E_BASELINE_INPUT')
        # Never guess a remote asset digest or read an arbitrary locator automatically.
        asset=sha(Path(asset_paths[r['id']]).read_bytes()) if r['id'] in asset_paths else None
        rows.append({'id':r['id'],'role':r['role'],'locator':r['locator'],'use':r['use'],'asset_id':asset,'required':True,'requires_native_role':False})
    return rows


def scope_rows(p):return {'owner':'lighting-design','protected':[{'target':x,'strength':'required'} for x in p['protected']],'allowed_changes':list(p['allowed_changes'])}


def envelope(p,rels,context,refs,primary=None,analysis=False,revision=None,scene_only=False):
    return seal({'protocol':PROTOCOL,'task':{'id':p['task_id'],'operation':'analysis' if analysis else p['operation'],'logical_path':p['logical_path'],'mode':p['mode'],'medium':p['medium'],'design_revision':revision,'context':context,'primary':primary,'guide_status':p['guide_status'],'scene_only':scene_only},'scope':scope_rows(p),'relations':rels,'references':refs,'appearance_context':{'color':{'encoding':'unknown','space':'unknown','precision':'descriptive'}},'extensions':{}},'handoff_id')


def build(g,session=None,base=Path('.'),scene_only=False,asset_paths=None,analysis_only=False,baseline_path=None):
    st=g['state'];analysis=analysis_only or (session is not None and session['deliverable'] in ('analysis','handoff'))
    need(st['path']!='grade','E_GRADE_NOT_GENERATION: use existing grade actions')
    if analysis and session is not None:compose(g,session,base)
    _,a=prepare(g,None if analysis else session,base=base,scene_only=scene_only)
    refs=a['reference_bindings'];need(all(r['role']!='baseline' for r in refs),'E_BASELINE_INPUT')
    need(len({r['id'] for r in refs})==len(refs),'E_REFERENCE_DUPLICATE')
    p={'task_id':st['task_id'],'operation':'edit' if any(r['role']=='source' for r in refs) else 'generate','logical_path':st['path'],'mode':st['mode'],'medium':st['medium'],'protected':st['protected'],'allowed_changes':st['changes'],'references':refs,'guide_status':'authored_spec_only_not_bound' if g.get('guide') else 'not_requested'}
    if analysis:
        # Analysis-only packet must not carry executable references or a generation route.
        p=dict(p,references=[])
    primary=session['primary'] if session else None;owner=primary or 'user'
    source=[x['text'] for x in a['source_lines']]
    table={};context={};assigned=set();matched={}
    def parts(text):return [x for x in text.splitlines() if x.strip()]
    def mark(text,rid):
        for line in parts(text):
            assigned.add(line);matched.setdefault(line,[]).append(rid)
    def add(text,row):
        if parts(text) and all(x in source for x in parts(text)):
            rid=row['id'];need(rid not in table or table[rid]==row,'E_DUPLICATE_ID: '+rid);table[rid]=row;mark(text,rid)
    def ctx(text,rid,owner):
        if parts(text) and all(x in source for x in parts(text)):
            context[rid]={'id':rid,'owner':owner,'text':text};mark(text,rid)
    design={'kind':'design','note':'Current authorized target, not a measured physical light field.'}
    ctx(st['scene'],'ctx:scene',owner)
    ctx(f"{st['medium']}; {st['style']}. Focus: {st['focus']}",'ctx:medium_focus',owner)
    add(st['intent'],relation('lc:appearance:intent',st['intent'],'appearance',origin=design))
    if session and not analysis:
        for c in session['claims']:
            if c.get('clause') and session['field_owners'][c['field']]['channel']=='prompt':ctx(c['clause'].strip(),'ctx:field:'+c['field'],c['contributor'])
    kb={};
    if 'knowledge_refs' in g:
        from knowledge_base import metadata
        kb={x['relation']:x for x in metadata(g)['bindings']}
    for r in g['relations']:
        text=('Preserve existing relationship (not a new edit): ' if r['intent']=='preserve' else '')+r['instruction'].strip()
        origin={'kind':'design','note':'Current graph relation; reference mappings and approved catalog provenance stay in the local audit.'}
        if r['reference_relations']:origin['source_ids']=list(r['reference_relations'])
        if r['id'] in kb:
            origin['source_ids']=list(dict.fromkeys(origin.get('source_ids',[])+kb[r['id']]['entries']+kb[r['id']]['source_ids']))
            origin['note']='Reviewed region-bound knowledge design; citations are provenance, not measured or executable assets.'
        add(text,relation('lc:relation:'+r['id'],text,AXIS[r['axis']], 'required' if r['critical'] else 'preferred',r['intent'],r['regions'],r['sources'],r['dimensions'],r['review'],origin))
        need('lc:relation:'+r['id'] in table,'E_GRAPH_RELATION_NOT_EXPORTED: '+r['id'])
    for anchor in g['anchors']:
        text=anchor['instruction'].strip()
        add(text,relation('lc:anchor:'+anchor['id'],text,'attention',targets=[anchor['region']],sources=[anchor['light']] if anchor.get('light') else [],review=anchor['review'],origin=design))
    for line in source:
        for l in st['lights']:
            if line.startswith('Light '+l['id']+': '):
                add(line,relation('lc:light:'+l['id'],line,'illumination',targets=[r['id'] for r in st['regions'] if l['id'] in r['sources']],sources=[l['id']],origin=design))
        for r in st['regions']:
            prefix=f"{r['semantic']} ({r['spatial']}"
            if line.startswith(prefix+'):' ) or line.startswith(prefix+'; receiving '):
                add(line,relation('lc:region:'+r['id'],line,'surface',targets=[r['id']],sources=r['sources'] if '; receiving ' in line else [],origin=design))
        app=st['appearance']
        for key,txt in [('adaptation','Color appearance context: '+app['adaptation']),('surround','Viewing surround: '+app['surround']),('density',app['density']),('look',app['look'])]:
            if line==txt:add(line,relation('lc:appearance:'+key,line,'appearance',origin=design))
    # Drop only the compiler's exact, structured metadata lines, not any arbitrary prefix.
    meta=set()
    if st['changes']:meta.add('Allowed changes: '+', '.join(LOCK_LABELS[k] for k in st['changes']))
    if st['protected']:meta.add('Preserve: '+', '.join(LOCK_LABELS[k] for k in st['protected']))
    if a['reference_bindings']:
        meta.add('Reference roles (bind actual files separately): '+'; '.join(r['role']+' '+r['id']+': '+r['use'] for r in a['reference_bindings']))
    for line in source:
        if line in assigned or line in meta:continue
        add(line,relation(legacy_id(line),line))
    need(set(source)==assigned|meta.intersection(source),'E_UNMAPPED_SOURCE')
    h=envelope(p,list(table.values()),list(context.values()),reference_rows(p,asset_paths or {}),primary,analysis,digest({'graph':a['graph_sha256'],'session':graph_hash(session) if session is not None else None,'source':a['source_sha256']}),scene_only)
    # Neutral semantic dependency edges are a namespaced extension, not native model capability requirements.
    deps=[{'dependent':'lc:relation:'+rid,'prerequisites':['lc:relation:'+x for x in row['requires']]} for rid,row in sorted(kb.items()) if row['requires']]
    if deps:
        h['extensions']['lighting-design.causal-relations']={'version':'1.0','edges':deps}
        h=seal(h,'handoff_id')
    comparisons=[r for r in st['references'] if r['role']=='baseline']
    need(len(comparisons)<=1,'E_MULTIPLE_BASELINES: select one approved same-case best')
    need(baseline_path is None or comparisons,'E_UNAUTHORIZED_BASELINE')
    if comparisons:
        # The digest is control-plane only. Never send a baseline locator or asset to model input.
        h['extensions']['lighting-design.comparison']={'version':'1.0','required':True,'asset_id':sha(Path(baseline_path).read_bytes()) if baseline_path is not None else None}
        h=seal(h,'handoff_id')
    validate_handoff(h)
    audit={'render_audit':a,'handoff_id':h['handoff_id'],'source_mapping':matched,'structured_metadata':sorted(meta.intersection(source)),'analysis_only':analysis,'comparison_only':[r for r in st['references'] if r['role']=='baseline'],'note':'Local audit only. Never pass audit, source mapping, baseline or report into model prompt. Source coverage is structural.'}
    return h,audit


def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    q=s.add_parser('export');q.add_argument('input',type=Path);q.add_argument('directory',type=Path);q.add_argument('--assets',type=Path,help='JSON mapping reference ID to explicit local asset file');q.add_argument('--session',type=Path);q.add_argument('--scene-only',action='store_true');q.add_argument('--analysis',action='store_true');q.add_argument('--baseline',type=Path,help='Explicit approved comparison image; never a generation asset')
    try:
        a=p.parse_args();paths=read(a.assets) if a.assets else {}
        h,audit=build(read_json(a.input),read_json(a.session) if a.session else None,a.input.parent,a.scene_only,paths,a.analysis,a.baseline)
        a.directory.mkdir(parents=True,exist_ok=False)
        for n,v in [('handoff.json',h),('audit.json',audit)]: (a.directory/n).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        print(json.dumps({'status':'design_only','handoff_id':h['handoff_id'],'directory':str(a.directory)},ensure_ascii=False));return 0
    except (ValueError,TypeError,KeyError,OSError) as e:p.exit(2,'Blocked: '+str(e)+'\n')

if __name__=='__main__':raise SystemExit(main())
