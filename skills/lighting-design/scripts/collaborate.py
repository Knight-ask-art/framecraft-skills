#!/usr/bin/env python3
"""Open coordination layer for one optical graph and arbitrary primary Skills.
Validates declared roles and structured conflicts, not semantic truth or model execution.
No external Skill is imported; the caller reads the actual available Skills and grants fields.
"""
import argparse
import copy
import json
import re
import sys
from pathlib import Path
from visual_engine import compile_graph, graph_hash, text_hash
from reference_transfer import source_content_hits

VERSION = '0.7'
LIGHTING = 'lighting-design'
ID = re.compile(r'^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,95}$')
CANON = {'task_id','scene','intent','focus','medium','style','mode','path','protected','changes','references','output','light_ledger','regions','appearance','lights','capabilities','temporal','knowledge_refs'}
DELIVERABLES = {'handoff','analysis','prompt','image','grade'}


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def keys(value, expected, label):
    require(isinstance(value, dict) and set(value) == set(expected), f'{label}: wrong fields')


def ident(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def present(value):
    return value is not None and value != '' and value != [] and value != {}


def same(a, b):
    return json.dumps(a, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(',', ':')) == json.dumps(b, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(',', ':'))


def ledger(state):
    """Canonical LCS definitions, not additional independent light instructions."""
    return copy.deepcopy(state['lights'])


def legacy_ledger(state):
    """Optional projection to legacy claims that accept a named light list."""
    result=[]
    known={l['id']:l for l in state['lights'] if l['evidence']!='unknown'}
    active={lid for region in state['regions'] if region['evidence']!='unknown' for lid in region['sources'] if lid in known}
    while True:
        expanded=active|({known[l].get('parent') for l in active}&set(known))
        if expanded==active:break
        active=expanded
    for light in state['lights']:
        if light['id'] not in active:
            continue
        entry={k:light[k] for k in ('id','kind','position','quality','color')}
        entry['relative_strength']=light['strength']
        if light.get('parent'):
            entry['origin']=light['parent']
        entry['coverage']=[r['semantic'] for r in state['regions'] if light['id'] in r['sources']]
        result.append(entry)
    return result


def compose(graph, session, base=Path('.')):
    keys(session, ('version','task_id','primary','deliverable','participants','field_owners','claims','assertions','locked_fields','required_fields'), 'session')
    require(session['version']==VERSION, 'session version mismatch')
    require(isinstance(session['deliverable'],str) and session['deliverable'] in DELIVERABLES, 'unknown deliverable')
    # Existing graph validation also verifies edit permissions, source hashes, and receiver links.
    plan=compile_graph(graph, base)
    st=graph['state']
    require(session['task_id']==st['task_id'], 'wrong task: graph and session differ')
    canonical={k:copy.deepcopy(st[k]) for k in CANON-{'light_ledger'} if k in st}
    canonical['light_ledger']=ledger(st)
    if 'knowledge_refs' in graph: canonical['knowledge_refs']=copy.deepcopy(graph['knowledge_refs'])
    ps=session['participants']
    require(isinstance(ps,list) and all(ident(x) for x in ps), 'invalid participant IDs')
    require(len(ps)==len(set(ps)) and LIGHTING in ps, 'duplicate participants or missing lighting contributor')
    primary=session['primary']
    require(primary is None or (ident(primary) and primary in ps and primary not in (LIGHTING,'user')), 'primary must be an actual declared non-lighting coordinator or null')
    owners=session['field_owners']
    require(isinstance(owners,dict), 'field owners must be an object')
    for k,v in owners.items():
        require(ident(k) and k not in CANON, f'{k}: reserved/invalid field; reconcile canonical state instead')
        keys(v, ('owner','channel'), k)
        require(isinstance(v['owner'],str) and v['owner'] in ps and v['owner']!=LIGHTING, f'{k}: auxiliary cannot own host fields')
        require(v['channel'] in ('prompt','metadata'), f'{k}: unknown channel')
    claims=session['claims']; resolved={}
    require(isinstance(claims,list), 'claims must be list')
    for c in claims:
        keys(c, ('field','contributor','value','clause'), 'claim')
        k,owner=c['field'],c['contributor']
        require(ident(k) and k in owners and owner==owners[k]['owner'], f'{k}: unowned or unauthorized field')
        require(present(c['value']), f'{k}: missing claim value')
        if owners[k]['channel']=='prompt':
            require(nonempty(c['clause']), f'{k}: missing agreed delivery clause')
        else:
            require(c['clause'] is None, f'{k}: metadata cannot inject prompt text')
        if k in resolved:
            require(same(c,resolved[k]), f'{k}: conflicting claims; reconcile, do not apply last-writer-wins')
        resolved[k]=copy.deepcopy(c)
    for k in ('assertions','locked_fields'):
        require(isinstance(session[k],dict), f'{k}: expected object')
        for field,expected in session[k].items():
            if field in canonical:
                actual=canonical[field]
            else:
                require(field in resolved, f'{field}: missing {k} field')
                actual=resolved[field]['value']
            require(same(actual,expected), f'{field}: {k} conflict; reconcile with primary/user')
    req=session['required_fields']
    require(isinstance(req,list) and all(ident(k) for k in req) and len(set(req))==len(req), 'required fields must be unique IDs')
    for k in req:
        require(k in canonical or k in resolved, f'{k}: required contribution missing')
    # Optional familiar field checks; other Skills can declare arbitrary fields.
    if 'capture_profile' in resolved:
        capture=resolved['capture_profile']['value']
        if isinstance(capture,dict) and capture.get('mode')=='physical_photo':
            require(st['medium'] in ('photo','video'), 'physical photographic capture conflicts with non-photo medium')
    delivery=session['deliverable']
    require(delivery!='grade' or st['path']=='grade', 'grade requires the grade path')
    require(st['path']!='grade' or delivery in ('grade','analysis','handoff'), 'grade cannot be sent to image generation')
    clauses=list(dict.fromkeys(c['clause'].strip() for k,c in resolved.items() if owners[k]['channel']=='prompt'))
    # Handoff excludes independent optical render prompts. The coordinator gets one canonical packet.
    packet={
        'task_id':st['task_id'],'mode':st['mode'],'medium':st['medium'],'path':st['path'],
        'graph_sha256':graph_hash(graph),'engine_version':plan.get('engine_version'),'scene':st['scene'],'style':st['style'],
        'intent':st['intent'],'focus':st['focus'],'light_ledger':ledger(st),
        'regions':copy.deepcopy(st['regions']),'appearance':copy.deepcopy(st['appearance']),
        'output_intent':copy.deepcopy(st['output']),'relations':copy.deepcopy(graph['relations']),
        'anchors':copy.deepcopy(graph['anchors']),'references':copy.deepcopy(st['references']),
        'permissions':{'protected':st['protected'],'changes':st['changes']},
        'guide_status':plan['guide_status'],'receiver_links':plan['light_receiver_links'],
        'active_light_ids':plan['active_lights'],'withheld_light_ids':plan['withheld_lights'],
        'active_light_ledger':[copy.deepcopy(l) for l in st['lights'] if l['id'] in plan['active_lights']],
        'pending_light_evidence':plan.get('pending_light_evidence',[]),
        'capability_check':plan['capability_check'],
        'analysis_references':plan.get('analysis_references',[]),'comparison_references':plan.get('comparison_references',[]),
        'review_criteria':plan['review_criteria'], 'reference_bindings':plan['input_references'],
        'control_packet':plan['control_packet']
    }
    if 'knowledge' in plan:
        packet['knowledge']=copy.deepcopy(plan['knowledge'])
    if 'temporal' in st:
        packet['temporal']=copy.deepcopy(st['temporal'])
    result={'version':VERSION,'status':'plan_only','deliverable':delivery,'primary':primary,
        'execution_owner':primary if primary else 'conversation_coordinator',
        'optical_handoff':packet,'contributions':resolved,'prompt':None,'grade_actions':None,
        'delivery_sha256':None,'visual_pass':False,'executed':False,
        'semantic_review_required':True,'reference_consumption_verified':False,
        'note':'Declared coordination only. Verify actual Skills, semantic conflicts, provider capabilities and inputs. No automatic dispatch, image generation or visual approval.'}
    if delivery in ('prompt','image'):
        require(nonempty(plan.get('prompt')), 'graph has no executable text plan')
        # One compiled request; never append a second Skill prompt. Only agreed complementary clauses.
        prompt='\n'.join(dict.fromkeys(plan['prompt'].splitlines()+clauses))
        if graph['transfer']:
            s=graph['transfer']['signature']; c=graph['transfer']['contract']
            hits=source_content_hits(prompt,set(s['excluded_content'])-set(c['allowed_source_content']))
            require(not hits,'joint request contains unauthorized source content: '+', '.join(sorted(hits)))
        result['prompt']=prompt
        result['delivery_sha256']=text_hash(prompt)
    elif delivery=='grade':
        require(not clauses, 'grade contributions must be metadata, not image prompt clauses')
        result['grade_actions']=plan['grade_actions']
        result['grade_order']=plan.get('grade_order')
        result['delivery_sha256']=text_hash('\n'.join(result['grade_actions']))
    # If no primary is selected, analysis/handoff remains non-rendering; actual dispatch belongs to conversation coordinator.
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('graph',type=Path); p.add_argument('session',type=Path)
    args=p.parse_args()
    try:
        g=json.loads(args.graph.read_text()); s=json.loads(args.session.read_text())
        print(json.dumps(compose(g,s,args.graph.parent),ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError) as e:
        print(f'Blocked: {e}',file=sys.stderr);return 2
    return 0

if __name__=='__main__':
    sys.exit(main())
