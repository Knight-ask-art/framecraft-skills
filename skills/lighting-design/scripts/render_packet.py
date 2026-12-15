#!/usr/bin/env python3
"""Export one reviewed scene request separately from its provenance. Never dispatch or attest a render."""
import argparse
import json
import re
import sys
from pathlib import Path
from light_color import read_json
from visual_engine import compile_graph, graph_hash, text_hash
from collaborate import compose
from reference_transfer import source_content_hits

VERSION='0.8.7'


def require(ok,message):
    if not ok: raise ValueError(message)


def canonical_plan(graph, session=None, base=Path('.')):
    if session is None:
        p=compile_graph(graph,base)
        require(p.get('prompt') is not None,'grade is not an image request')
        return p['prompt'],p['input_references'],p['capability_check']
    require(session.get('deliverable') in ('image','prompt'),'analysis/handoff/grade cannot be exported as an image request')
    p=compose(graph,session,base)
    h=p['optical_handoff']
    return p['prompt'],h['reference_bindings'],h['capability_check']


def source_lines(graph,session=None,base=Path('.')):
    text,_,_=canonical_plan(graph,session,base)
    return _source_lines(graph,session,text)


def _source_lines(graph,session,text):
    require(isinstance(text,str) and text.strip(),'empty compiled request')
    # Keep exact line order and numbering. Blank lines have no visual obligation.
    rows=[{'id':i+1,'text':line} for i,line in enumerate(text.splitlines()) if line.strip()]
    return {'graph_sha256':graph_hash(graph),'session_sha256':graph_hash(session) if session is not None else None,
            'source_sha256':text_hash(text),'lines':rows,'status':'review_only_not_tool_input'}


# A narrow diagnostic for accidental release/report payloads. Do not ban words such
# as poster, diagram, text or version by themselves: they may be intentional art.
_REPORT_PATTERNS=(
    r'(?im)^\s*(?:#{1,6}\s*)?(?:lighting\s*&\s*color\s*design\s+v\d|v\d+(?:\.\d+)+\s+(?:release notes|changelog|test results|安装包|研发报告|更新日志))',
    r'(?i)\b\d+\s*/\s*\d+\s+(?:regression|unit|program|logic)\s+tests?\b',
    r'(?m)^\s*(?:#{1,6}\s*)?(?:程序回归测试|安装包完整性|验收状态|研发进度|版本发布说明)\s*[:：]?',
    r'(?i)\b(?:proposal_sha256|catalog_sha256|approved_ids|graph_sha256|visual_validation|delivery_sha256)\b',
)


def prepare(graph, session=None, compact=None, base=Path('.'), scene_only=False):
    full,refs,caps=canonical_plan(graph,session,base)
    source=_source_lines(graph,session,full)
    ids={x['id'] for x in source['lines']}
    if compact is None:
        prompt=full
        mapping=[{'source_ids':[x['id']],'text':x['text']} for x in source['lines']]
        kind='exact_compiler_output'
    else:
        require(isinstance(compact,dict) and set(compact)=={'source_sha256','graph_sha256','session_sha256','review','clauses'},'compact spec: wrong fields')
        require(all(compact[k]==source[k] for k in ('source_sha256','graph_sha256','session_sha256')),'stale compact review: rebuild against current task')
        require(compact['review']=='all_source_clauses_checked_against_current_user_and_host','explicit semantic review required')
        mapping=compact['clauses']; require(isinstance(mapping,list) and mapping,'empty compact clauses')
        seen=[]
        for c in mapping:
            require(isinstance(c,dict) and set(c)=={'source_ids','text'},'compact clause: wrong fields')
            require(isinstance(c['source_ids'],list) and c['source_ids'] and all(type(x) is int and x in ids for x in c['source_ids']),'unknown source clause')
            require(isinstance(c['text'],str) and c['text'].strip() and '\n' not in c['text'] and '\r' not in c['text'],'one nonblank natural-language clause required')
            seen.extend(c['source_ids'])
        require(len(seen)==len(set(seen)) and set(seen)==ids,'lost or duplicated source clauses')
        prompt='\n'.join(c['text'].strip() for c in mapping)
        require(len(prompt)<=len(full),'compact request grew; use full compiler output or review again')
        kind='reviewed_compaction'
    if graph.get('transfer'):
        s=graph['transfer']['signature']; c=graph['transfer']['contract']
        hits=source_content_hits(prompt,set(s['excluded_content'])-set(c['allowed_source_content']))
        require(not hits,'compaction reintroduced excluded source content: '+', '.join(sorted(hits)))
    if scene_only:
        require(not any(re.search(p,prompt) for p in _REPORT_PATTERNS),'scene-only request contains possible development/report payload; inspect current target')
    audit={'version':VERSION,'task_id':graph['state']['task_id'],'graph_sha256':source['graph_sha256'],'session_sha256':source['session_sha256'],
           'source_sha256':source['source_sha256'],'prompt_sha256':text_hash(prompt),'kind':kind,'scene_only':scene_only,
           'source_characters':len(full),'prompt_characters':len(prompt),'source_lines':source['lines'],'mapping':mapping,
           'reference_bindings':refs,'capability_check':caps,'status':'prepared_not_submitted','visual_validation':'not_performed',
           'note':'Coverage is structural, not proof of semantic equivalence or backend input. Only prompt.txt is tool text. Bind actual reference files separately; never attach this audit as an image reference.'}
    return prompt,audit


def export_packet(graph,out,session=None,compact=None,base=Path('.'),scene_only=False):
    text,audit=prepare(graph,session,compact,base,scene_only)
    out=Path(out)
    # No overwrite: a previously reviewed delivery remains immutable.
    out.mkdir(parents=True,exist_ok=False)
    (out/'prompt.txt').write_bytes(text.encode('utf-8'))
    (out/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return {'status':'prepared_not_submitted','prompt_file':str(out/'prompt.txt'),'audit_file':str(out/'audit.json'),'prompt_sha256':audit['prompt_sha256']}


def check_packet(graph,packet,session=None,compact=None,base=Path('.'),scene_only=False,actual=None):
    text,audit=prepare(graph,session,compact,base,scene_only)
    packet=Path(packet)
    require((packet/'prompt.txt').read_bytes()==text.encode('utf-8'),'prepared prompt changed')
    require(read_json(packet/'audit.json')==audit,'audit or current task changed')
    status='prepared_not_submitted'
    if actual is not None:
        status='supplied_text_matches' if Path(actual).read_bytes()==text.encode('utf-8') else 'supplied_text_mismatch'
    return {'status':status,'prompt_sha256':audit['prompt_sha256'],'visual_validation':'not_performed',
            'provider_input_verified':False,'note':'Even a matching text file is not an actual provider receipt.'}


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    for k in ('inspect','export','check'):
        a=sub.add_parser(k);a.add_argument('graph',type=Path);a.add_argument('--session',type=Path)
        if k!='inspect':
            a.add_argument('directory',type=Path);a.add_argument('--compact',type=Path);a.add_argument('--scene-only',action='store_true')
        if k=='check':a.add_argument('--actual',type=Path)
    try:
        a=p.parse_args();g=read_json(a.graph);s=read_json(a.session) if a.session else None
        if a.cmd=='inspect':o=source_lines(g,s,a.graph.parent)
        else:
            c=read_json(a.compact) if a.compact else None
            if a.cmd=='export':o=export_packet(g,a.directory,s,c,a.graph.parent,a.scene_only)
            else:o=check_packet(g,a.directory,s,c,a.graph.parent,a.scene_only,a.actual)
        print(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False));return int(o['status']=='supplied_text_mismatch')
    except (ValueError,TypeError,KeyError,OSError) as e:
        print('Blocked: '+str(e),file=sys.stderr);return 2


if __name__=='__main__':raise SystemExit(main())
