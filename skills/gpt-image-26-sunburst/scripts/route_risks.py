#!/usr/bin/env python3
"""Deterministic routing from declared task facts; not image or language inference."""
import json
import sys
from pathlib import Path

TASKS={'create','reference_create','edit','repair','prompt_only','evaluate','research'}
FLAGS={'exact_count','attribute_binding','spatial_relations','strict_geometry','physical_contact','optics','human_anatomy','complex_pose','literal_text','dense_text','precise_reference','preserve_style','full_frame','local_edit','iterative','transparent','many_constraints','complex_scene'}
ROUTES={
 'INT':'prompt-compiler.md','BIND':'spatial-and-physical.md','GEO':'spatial-and-physical.md',
 'PHYS':'spatial-and-physical.md','BODY':'anatomy-and-interaction.md','TEXT':'text-fidelity.md',
 'REF':'reference-fidelity.md','EDIT':'editing-and-recovery.md','STYLE':'reference-fidelity.md',
 'FRAME':'spatial-and-physical.md','TECH':'visual-acceptance.md','QA':'visual-acceptance.md',
 'LAB':'benchmark-protocol.md'}

def route(facts):
    if not isinstance(facts,dict) or facts.get('task') not in TASKS:
        raise ValueError('task must be a recognized task')
    unexpected=set(facts)-FLAGS-{'task','entity_count','reference_count'}
    if unexpected: raise ValueError('unknown task facts: '+', '.join(sorted(unexpected)))
    for key in FLAGS:
        if key in facts and type(facts[key]) is not bool: raise ValueError(key+' must be boolean')
    for key in ('entity_count','reference_count'):
        if key in facts and (type(facts[key]) is not int or facts[key]<0): raise ValueError(key+' must be a nonnegative integer')
    task=facts['task']; f=lambda k: facts.get(k,False)
    n=facts.get('entity_count',0); refs=facts.get('reference_count',0)
    risks=set(); level=0
    def enable(key,min_level):
        nonlocal level
        risks.add(key); level=max(level,min_level)
    if task!='prompt_only': enable('QA',0)
    if f('many_constraints'): enable('INT',2)
    if f('exact_count') or f('attribute_binding') or f('spatial_relations') or n>1: enable('BIND',2)
    if f('strict_geometry'): enable('GEO',3)
    if f('physical_contact') or f('optics'): enable('PHYS',3 if f('optics') else 2)
    if f('human_anatomy') or f('complex_pose'): enable('BODY',3 if f('complex_pose') or n>1 else 1)
    if f('literal_text') or f('dense_text'): enable('TEXT',4 if f('dense_text') else 3)
    if task=='reference_create' or refs or f('precise_reference'): enable('REF',4 if refs>1 or f('precise_reference') else 2)
    if task in {'edit','repair'} or f('local_edit') or f('iterative'): enable('EDIT',5 if f('iterative') else 4)
    if f('preserve_style'): enable('STYLE',1)
    if f('full_frame'): enable('FRAME',2)
    if f('transparent'): enable('TECH',3)
    if f('complex_scene') or n>=5: enable('INT',3)
    if task=='research': enable('LAB',0)
    if len(risks-{'QA','LAB'})>=3: enable('INT',3)
    if len(risks-{'QA','LAB'})>=5: level=max(level,4)
    order=list(ROUTES)
    files=list(dict.fromkeys(ROUTES[k] for k in order if k in risks))
    if risks-{'QA','LAB'}: files.append('evidence-registry.json')
    if task=='research': files += ['failure-taxonomy.json','evidence-registry.json','benchmarks.json','lab-plan.json']
    files=list(dict.fromkeys(files))
    return {'level':f'L{level}','risks':[k for k in order if k in risks],
            'reference_files':files,'execution':'prompt_only' if task=='prompt_only' else 'inspect_only' if task=='evaluate' else 'native_if_authorized',
            'max_extra_attempts':0 if task in {'prompt_only','evaluate'} else 1,
            'research_budget':'explicit per-study plan' if task=='research' else 'no benchmark runs',
            'rule_policy':'workflow safeguards plus task-relevant candidate wording; no confirmed Sunburst-specific efficacy in v0.2',
            'notes':'Inputs are declared facts, not detected from image. Unknown is not false evidence; agent resolves material ambiguity.'}

def main():
    if len(sys.argv)!=2:
        print('Usage: python scripts/route_risks.py task-facts.json',file=sys.stderr); return 2
    try: print(json.dumps(route(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))),ensure_ascii=False,indent=2)); return 0
    except (OSError,ValueError,TypeError) as e: print(json.dumps({'error':str(e)})); return 2
if __name__=='__main__': sys.exit(main())
