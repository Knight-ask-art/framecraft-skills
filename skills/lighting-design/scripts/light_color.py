#!/usr/bin/env python3
"""Light-color state planner. Standard library only. Never renders or scores images."""
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / 'assets' / 'state.schema.json'
EVIDENCE = {'observed', 'inferred', 'designed', 'unknown'}
STATUSES = {'pass', 'fail', 'unknown', 'not_applicable'}


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def schema_errors(value, schema, at='$'):
    """Validate the deliberately small, documented subset used in the bundled schema."""
    errors = []
    kind = schema.get('type')
    types = {'object': dict, 'array': list, 'string': str, 'boolean': bool}
    if kind in types and not isinstance(value, types[kind]):
        return [f'{at}: expected {kind}']
    if 'enum' in schema and value not in schema['enum']:
        errors.append(f'{at}: invalid choice {value!r}')
    if kind == 'string':
        if 'minLength' in schema and len(value.strip()) < schema['minLength']:
            errors.append(f'{at}: blank or too short')
        if 'pattern' in schema and not re.fullmatch(schema['pattern'], value):
            errors.append(f'{at}: invalid identifier')
    if kind == 'array':
        if len(value) < schema.get('minItems', 0):
            errors.append(f'{at}: too few items')
        if schema.get('uniqueItems') and len({json.dumps(v, sort_keys=True) for v in value}) != len(value):
            errors.append(f'{at}: duplicate items')
        for i, item in enumerate(value):
            errors.extend(schema_errors(item, schema.get('items', {}), f'{at}[{i}]'))
    if kind == 'object':
        props = schema.get('properties', {})
        for k in schema.get('required', []):
            if k not in value:
                errors.append(f'{at}.{k}: required')
        if schema.get('additionalProperties') is False:
            errors.extend(f'{at}.{k}: unknown field' for k in value if k not in props)
        for k, v in value.items():
            if k in props:
                errors.extend(schema_errors(v, props[k], f'{at}.{k}'))
    return errors


def is_unknown(value):
    return value.strip().casefold() in {'unknown', '未知'}


def validate(state):
    errors = schema_errors(state, read_json(SCHEMA))
    if errors:
        return errors
    locks, changes = set(state['protected']), set(state['changes'])
    if locks & changes:
        errors.append('protected/changes conflict: ' + ', '.join(sorted(locks & changes)))
    refs, lights, regions = (state[k] for k in ('references', 'lights', 'regions'))
    for key, rows in [('reference', refs), ('light', lights), ('region', regions)]:
        if len({r['id'] for r in rows}) != len(rows):
            errors.append(f'duplicate {key} IDs')
    sources = [r for r in refs if r['role'] == 'source']
    path = state['path']
    if path == 'generate' and sources:
        errors.append('generate must not have an edit source')
    if path in ('edit', 'grade') and len(sources) != 1:
        errors.append(f'{path} requires exactly one source')
    if path == 'transfer':
        if len(sources) > 1:
            errors.append('transfer permits at most one source')
        if not any(r['role'] in ('lighting', 'tone', 'style') for r in refs):
            errors.append('transfer requires lighting, tone or style reference')
    if path in ('edit', 'grade') or (path == 'transfer' and sources):
        if not changes:
            errors.append('editing requires explicit allowed changes')
    if path == 'grade':
        needed = {'light_field', 'shadow_geometry', 'geometry'}
        if not needed <= locks:
            errors.append('grade must protect geometry, light_field and shadow_geometry')
        if changes - {'value', 'color', 'output'}:
            errors.append('grade can change only value, color and output')
    by_id = {r['id']: r for r in lights}
    for light in lights:
        parent = light.get('parent')
        if light['kind'] == 'indirect' and (not parent or parent not in by_id):
            errors.append(f"light {light['id']}: indirect light needs known parent")
        if light['kind'] == 'direct' and parent:
            errors.append(f"light {light['id']}: direct light cannot have parent")
        seen, cursor = set(), light['id']
        while cursor in by_id:
            if cursor in seen:
                errors.append(f"light {light['id']}: parent cycle")
                break
            seen.add(cursor)
            cursor = by_id[cursor].get('parent')
    for region in regions:
        missing = set(region['sources']) - set(by_id)
        if missing:
            errors.append(f"region {region['id']}: unknown light(s) {sorted(missing)}")
        if region['sources'] and 'lighting' not in region['origin']:
            errors.append(f"region {region['id']}: sources require lighting origin")
        if 'lighting' in region['origin'] and not region['sources'] and region['evidence'] != 'unknown':
            errors.append(f"region {region['id']}: lighting origin requires a source or unknown evidence")
    if state['medium'] == 'video' and 'temporal' not in state:
        errors.append('video requires temporal state')
    out = state['output']
    if out['transform'] == 'managed' and any(is_unknown(out[k]) for k in ('input_space','work_space','target')):
        errors.append('managed transform needs known input, working and target spaces')
    return errors


def require_valid(state):
    errors = validate(state)
    if errors:
        raise ValueError('\n'.join(errors))


def affected(state, light_id):
    require_valid(state)
    if light_id not in {x['id'] for x in state['lights']}:
        raise ValueError('unknown light ID: ' + light_id)
    light_ids = {light_id}
    while True:
        downstream = {x['id'] for x in state['lights'] if x.get('parent') in light_ids}
        if downstream <= light_ids:
            break
        light_ids |= downstream
    regions = [r['id'] for r in state['regions'] if light_ids.intersection(r['sources'])]
    return {'changed_light': light_id, 'lights': [x['id'] for x in state['lights'] if x['id'] in light_ids],
            'regions': regions, 'recheck': ['coverage', 'occlusion', 'shadow_geometry', 'reflection', 'value', 'color', 'appearance', 'output'],
            'note': 'Semantic dependency only; actual affected pixels and additional interreflection require visual inspection.'}


def readiness(state):
    c, path = state['capabilities'], state['path']
    active = [r for r in state['references'] if r['role'] != 'baseline']
    has_source = any(r['role'] == 'source' for r in active)
    needs_ref = any(r['role'] != 'source' for r in active)
    needs = []
    if path == 'grade':
        needs.append('grade')
    else:
        needs.append('text')
        if has_source:
            needs.append('edit')
    if needs_ref:
        needs.append('reference')
    if state['medium'] == 'video':
        needs.append('video')
    if state['output']['transform'] == 'managed':
        needs.append('color_management')
    missing = [k for k in dict.fromkeys(needs) if not c[k]]
    notes = []
    if any(r['role'] == 'structure' for r in active) and not c['structure']:
        notes.append('Structure reference is guidance only, not verified structural conditioning.')
    out = state['output']
    if path == 'grade' and is_unknown(out['input_space']):
        notes.append('Identify or explicitly agree on input encoding before applying a grade.')
        missing.append('known_input_encoding')
    if path == 'grade' and 'output' in state['changes']:
        # A different label may just be an alias. Confirm, never infer a conversion
        # from the target name, display intent or the presence of a capable tool.
        spaces = [out[k] for k in ('input_space', 'work_space', 'target')]
        labels = {' '.join(s.casefold().split()) for s in spaces if not is_unknown(s)}
        if out['transform'] == 'unknown' or any(is_unknown(s) for s in spaces[1:]):
            notes.append('Confirm the working space, delivery target and output transform before export.')
            missing.append('confirmed_output_path')
        elif len(labels) > 1 and out['transform'] != 'managed':
            notes.append('Check differing space labels. Confirm equivalent names or a managed path; do not just retag.')
            missing.append('confirmed_output_path')
    return {'required': list(dict.fromkeys(needs)), 'missing': missing, 'notes': notes,
            'declared_ready': not missing, 'status': 'plan_only'}


LOCK_LABELS = {
    'identity':'identity/subject design', 'anatomy':'body and facial structure', 'expression':'expression and pose',
    'geometry':'scene geometry and objects', 'framing':'framing and composition', 'camera':'camera and capture settings',
    'intrinsic_color':'intrinsic material colors and pigmentation', 'material':'material and surface state',
    'medium':'medium and drawing style', 'light_field':'actual light field', 'shadow_geometry':'shadow and reflection geometry',
    'value':'value relationships', 'color':'color relationships', 'output':'output format and rendering intent'}


def compile_prompt(state):
    require_valid(state)
    if state['path'] == 'grade':
        raise ValueError('grade requires plan, not image generation prompt')
    parts = [state['scene'], state['intent'], f"Medium and style: {state['medium']}; {state['style']}",
             f"Visual focus: {state['focus']}"]
    if state['changes']:
        parts.append('Allowed changes: ' + ', '.join(LOCK_LABELS[k] for k in state['changes']))
    if state['protected']:
        parts.append('Preserve: ' + ', '.join(LOCK_LABELS[k] for k in state['protected']))
    if state['references']:
        refs = [f"{r['role']} {r['id']}: {r['use']}" for r in state['references'] if r['role'] != 'baseline']
        if refs:
            parts.append('Reference roles (attach actual files separately): ' + '; '.join(refs))
    for light in state['lights']:
        if light['evidence'] == 'unknown':
            continue
        parent = f"; reflected from {light['parent']}" if light.get('parent') else ''
        parts.append(f"Light {light['id']}: {light['position']}; {light['quality']}; {light['strength']}; {light['color']}{parent}")
    for region in state['regions']:
        if region['evidence'] == 'unknown':
            continue
        parts.append(f"{region['spatial']} / {region['semantic']} / {region['band']} (sources: {', '.join(region['sources']) or 'none specified'}; color origins: {', '.join(region['origin'])}): {region['response']}; {region['value']}; {region['color']}; transition {region['transition']}; preserve {region['anchor']}")
    a = state['appearance']
    if not is_unknown(a['adaptation']):
        parts.append('Color appearance context: ' + a['adaptation'])
    if not is_unknown(a['surround']):
        parts.append('Viewing surround: ' + a['surround'])
    parts.extend([a['density'], a['look']])
    if state['medium'] == 'video':
        t = state['temporal']
        parts.append('World lighting: ' + t['world'])
        parts.extend(e['time'] + ': ' + e['event'] for e in t['events'])
        parts.append('Continuity: ' + t['continuity'])
    return '\n'.join(parts)


def plan(state):
    require_valid(state)
    check = readiness(state)
    grade_order = None
    if state['path'] == 'grade':
        if 'output' in state['changes']:
            grade_order = ['preserve approved appearance and lighting outside authorized changes',
                           'check input, working and target spaces, baked transforms and tags']
            if not check['declared_ready']:
                grade_order.append('hold delivery until missing requirements are confirmed')
            else:
                creative = [LOCK_LABELS[k] for k in state['changes'] if k in ('color', 'value')]
                if creative:
                    grade_order.append('limit creative adjustments to authorized ' + ' and '.join(creative))
                grade_order.append('re-import a delivery copy and compare under the same view')
        else:
            grade_order = ['identify input and work/output space', 'balance if authorized',
                           'region/luminance color and value control', 'protect local colors and transitions',
                           'authorized look', 'one valid output path', 'compare']
    return {'task_id': state['task_id'], 'mode':state['mode'], 'path':state['path'],
            'status':'plan_only', 'capability_check': check,
            'input_references':[r for r in state['references'] if r['role'] != 'baseline'],
            'comparison_references':[r for r in state['references'] if r['role'] == 'baseline'],
            'protected':state['protected'], 'allowed_changes':state['changes'],
            'lights':state['lights'], 'regions':state['regions'], 'appearance':state['appearance'], 'output':state['output'],
            'dependencies':{l['id']:affected(state,l['id']) for l in state['lights']},
            'temporal':state.get('temporal'), 'prompt':None if state['path']=='grade' else compile_prompt(state),
            'grade_order': grade_order}


def record_path(record, base_dir):
    p = Path(record['path'])
    return p if p.is_absolute() else base_dir / p


def verify_file(record, label, base_dir, errors, required=False):
    if record is None:
        if required:
            errors.append(f'{label}: actual file and SHA256 required')
        return None
    if not isinstance(record,dict) or set(record) != {'path','sha256'}:
        errors.append(f'{label}: expected path and sha256'); return None
    if not isinstance(record['path'],str) or not record['path'].strip() or not isinstance(record['sha256'],str) or not re.fullmatch(r'[a-fA-F0-9]{64}',record['sha256']):
        errors.append(f'{label}: invalid path or sha256'); return None
    p = record_path(record, base_dir)
    if not p.is_file():
        errors.append(f'{label}: file unavailable'); return None
    try:
        with p.open('rb') as f:
            digest = hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()
    except OSError as exc:
        errors.append(f'{label}: {exc}'); return None
    if digest != record['sha256'].lower():
        errors.append(f'{label}: hash mismatch'); return None
    return digest


def gate(review, base_dir=Path('.')):
    """Check evidence records, not image content. Never automatically promotes a baseline."""
    errors = []
    if not isinstance(review, dict):
        return {'decision':'not_eligible','issues':['review must be an object'],'visual_validation':'not_performed'}
    for k in ('task_id','mode','path','medium','state','candidate','original','baseline','baseline_approved','comparisons','target','gates','reviewer'):
        if k not in review:
            errors.append('missing field: '+k)
    if errors:
        return {'decision':'not_eligible','issues':errors,'visual_validation':'not_performed'}
    if review['mode'] not in ('environment','human') or review['path'] not in ('generate','edit','transfer','grade') or review['medium'] not in ('photo','illustration','lineart','3d','video','other'):
        errors.append('invalid mode, path or medium')
    for k in ('task_id','reviewer'):
        if not isinstance(review[k],str) or not review[k].strip():
            errors.append(k+': required nonempty text')
    if not isinstance(review['baseline_approved'],bool):
        errors.append('baseline_approved: boolean required')
    if review['baseline'] is not None and review['baseline_approved'] is not True:
        errors.append('baseline not approved; do not treat a diagnostic sample as accepted best')
    if review['baseline'] is None and review['baseline_approved'] is True:
        errors.append('baseline approval without baseline')
    state = None
    if verify_file(review['state'],'state',base_dir,errors,True):
        try:
            state = read_json(record_path(review['state'],base_dir))
            require_valid(state)
            for k in ('task_id','mode','path','medium'):
                if state[k] != review[k]:
                    errors.append('review/state mismatch: '+k)
        except (OSError,ValueError,TypeError,KeyError) as exc:
            errors.append('invalid review state: '+str(exc)); state=None
    has_source = bool(state and any(r['role']=='source' for r in state['references']))
    verify_file(review['candidate'],'candidate',base_dir,errors,True)
    verify_file(review['original'],'original',base_dir,errors,has_source or review['path'] in ('edit','grade'))
    has_baseline = bool(state and any(r['role'] == 'baseline' for r in state['references']))
    verify_file(review['baseline'],'baseline',base_dir,errors,has_baseline)
    expected = {f'L{i}' for i in (0,1,2,3,4,6)} | {f'C{i}' for i in range(1,6)}
    expected |= {f'E{i}' for i in range(1,5)} if review['mode']=='environment' else {f'H{i}' for i in range(1,6)}
    if review['medium']=='video':
        expected.add('L5')
    gates = review['gates']
    if not isinstance(gates,dict):
        errors.append('gates must be object'); gates={}
    for key in sorted(expected-set(gates)):
        errors.append('missing required gate '+key)
    valid_gates = {f'L{i}' for i in range(7)} | {f'C{i}' for i in range(1,6)} | {f'E{i}' for i in range(1,5)} | {f'H{i}' for i in range(1,6)}
    for k,v in gates.items():
        if k not in valid_gates or not isinstance(v,dict) or not isinstance(v.get('status'),str) or v['status'] not in STATUSES or not isinstance(v.get('evidence'),str) or not v['evidence'].strip():
            errors.append('invalid gate record '+k); continue
        if v['status'] in ('fail','unknown') or (k in expected and v['status'] != 'pass'):
            errors.append(f"{k}: {v['status']}")
    target = review['target']
    if not isinstance(target,dict) or target.get('status')!='pass' or not isinstance(target.get('evidence'),str) or not target['evidence'].strip():
        errors.append('target improvement/goal not evidenced as pass')
    comparisons = review['comparisons']
    if not isinstance(comparisons,dict) or set(comparisons) != {'original','baseline'}:
        errors.append('comparisons must separately record original and baseline')
    else:
        for label in ('original','baseline'):
            cmp = comparisons[label]
            if not isinstance(cmp,dict) or cmp.get('status') not in ('improved','equivalent','regressed','unknown','not_applicable') or not isinstance(cmp.get('evidence'),str) or not cmp['evidence'].strip():
                errors.append('invalid comparison evidence: '+label); continue
            allowed = ('improved','equivalent') if review[label] is not None else ('not_applicable',)
            if cmp['status'] not in allowed:
                errors.append(label+': comparison does not establish non-regression')
    return {'decision':'eligible_for_human_approval' if not errors else 'not_eligible',
            'issues':errors,'visual_validation':'not_performed','note':'Human evidence record consistency and file hashes only. No image scoring; never overwrites a baseline.'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('command', choices=['validate','compile','plan','affected','gate'])
    ap.add_argument('file')
    ap.add_argument('light_id', nargs='?')
    args = ap.parse_args()
    try:
        state=read_json(args.file)
        if args.command=='gate':
            result=gate(state,Path(args.file).resolve().parent)
            print(json.dumps(result,ensure_ascii=False,indent=2)); return int(result['decision']=='not_eligible')
        if args.command=='validate':
            errors=validate(state); print(json.dumps({'valid':not errors,'errors':errors},ensure_ascii=False,indent=2)); return int(bool(errors))
        if args.command=='compile':
            print(compile_prompt(state)); return 0
        if args.command=='plan': result=plan(state)
        else:
            if not args.light_id: raise ValueError('affected requires a light ID')
            result=affected(state,args.light_id)
        print(json.dumps(result,ensure_ascii=False,indent=2)); return 0
    except (OSError,ValueError,TypeError,KeyError) as e:
        print(str(e),file=sys.stderr); return 2

if __name__=='__main__':
    sys.exit(main())
