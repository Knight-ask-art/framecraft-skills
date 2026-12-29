"""Validate declared cross-skill contributions; never infer image or tool success."""
import sys
import json
import unittest

OWNERS = {
    'identity_anchor': {'human', 'character'},
    'identity_locks': {'human', 'character'},
    'anatomy': {'human', 'character'},
    'skin_intrinsic': {'human'},
    'surface_state': {'human'},
    'expression_pose': {'human', 'character'},
    'environment': {'environment', 'photography'},
    'light_ledger': {'lighting', 'environment', 'photography'},
    'capture_profile': {'photography'},
    'style_intent': {'style'},
    'edit_scope': {'human', 'photography'},
    'edit_source': {'human', 'photography'},
    'reference_source': {'human', 'character', 'environment', 'lighting', 'photography', 'style'},
}
ORDER = list(OWNERS)
REFERENCE_ROLES = {'subject', 'composition', 'lighting', 'material', 'style', 'environment', 'extraction_only'}

def present(v):
    return v is not None and v != '' and v != [] and v != {}

def valid_field(value):
    return bool(value.strip()) if isinstance(value, str) else present(value)


def same_value(left, right):
    """JSON booleans are not numbers, even inside a list of light sources."""
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(same_value(left[k], right[k]) for k in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(same_value(a, b) for a, b in zip(left, right))
    return left == right


def reference_plan(refs, merged, owners, ex, errors):
    """Keep analysis separate from source bindings. Never dispatch or infer host support."""
    excluded = {k for k, v in refs.items() if v['role'] == 'extraction_only'
                or v.get('extraction_only') is True}
    local = excluded | {k for k, v in refs.items() if v['role'] == 'composition'}
    isolation = ex.get('test_isolation')
    submitted = isolation.get('submitted_source_ids') if isinstance(isolation, dict) else None
    if (not local and len(refs) < 2 and 'reference_bindings' not in ex and 'multiple_references' not in ex
            and not (isinstance(submitted, list) and len(submitted) > 1)):
        return None  # Historical single-source receipt.
    if ex['track'] in ('prompt_only', 'text_generate'):
        # A fallback plan has no binding list to catch a review copy relabelled as identity.
        if ex['track'] == 'prompt_only' and excluded and 'identity_anchor' in merged:
            anchor = merged['identity_anchor']
            key = anchor.get('id') if isinstance(anchor, dict) else None
            if not isinstance(key, str) or not key.strip() or key != key.strip():
                errors.append('invalid identity anchor')
            elif key in excluded:
                errors.append('identity_anchor: extraction-only reference cannot supply identity')
        if (any(present(ex.get(k)) for k in ('reference_bindings', 'source_id', 'binding_evidence'))
                or present(submitted)):
            errors.append('planning or text only: unexpected source binding')
        return None

    slots = []
    if ex['track'] == 'strict_edit':
        slots.append((merged.get('edit_source'), 'edit_source'))
    if 'identity_anchor' in merged:
        slots.append((merged['identity_anchor'], 'identity'))
    slots.extend((v, v['role']) for k, v in refs.items() if k not in local)
    inputs = []
    seen = set()
    for source, role in slots:
        key = source.get('id') if isinstance(source, dict) else None
        if not isinstance(key, str) or not key.strip() or key != key.strip() or key in seen:
            errors.append('reference_bindings: missing or ambiguous input id')
            continue
        seen.add(key)
        # Borrowing a pose does not cancel a separately approved edit of that very frame.
        if key in local and not (role == 'edit_source' and 'user' in owners['edit_source']
                                 and refs[key]['role'] == 'composition' and not refs[key].get('extraction_only')):
            errors.append('extraction-only reference cannot be bound')
        inputs.append({'id': key, 'role': role})
    if isinstance(ex.get('source_id'), str) and ex['source_id'] in local - seen:
        errors.append('extraction-only reference cannot be bound')
    if len(inputs) > 1 and ex.get('multiple_references') is not True:
        errors.append('multiple input capability unconfirmed')
    if len(inputs) > 1 or 'reference_bindings' in ex:
        if not same_value(ex.get('reference_bindings'), inputs):
            errors.append('reference_bindings: missing or changed inputs')
    if isinstance(isolation, dict) and 'submitted_source_ids' in isolation:
        if submitted != [item['id'] for item in inputs]:
            errors.append('submitted inputs differ from reference bindings')
    return inputs


def compose(record):
    errors, merged, owners = [], {}, {}
    refs, bindings = {}, None
    def result():
        receipt = {
            'status': 'blocked' if errors else 'ready_for_prompt',
            'errors': errors, 'fields': {k: merged[k] for k in ORDER if k in merged},
            'field_sources': owners, 'visual_pass': False,
            'note': 'Declared contract only; tool evidence and visual output require separate verification.',
        }
        if bindings and not errors:
            receipt['reference_bindings'] = bindings
        return receipt
    if not isinstance(record, dict):
        errors.append('record must be an object')
        return result()
    claims=record.get('claims'); locks=record.get('locked_fields',{})
    if not isinstance(claims,list) or not isinstance(locks,dict):
        errors.append('claims must be a list and locked_fields an object');return result()
    for i,c in enumerate(claims):
        if not isinstance(c,dict): errors.append(f'claim {i}: invalid');continue
        k,role,v=c.get('field'),c.get('role'),c.get('value')
        if not isinstance(k,str) or k not in OWNERS or not isinstance(role,str) or (role not in OWNERS[k] and role!='user') or not valid_field(v):
            errors.append(f'claim {i}: unauthorized or empty field');continue
        if k == 'reference_source':
            if (not isinstance(v, dict) or not isinstance(v.get('id'), str) or not v['id'].strip()
                    or v['id'] != v['id'].strip() or not isinstance(v.get('role'), str)
                    or v['role'] not in REFERENCE_ROLES or type(v.get('extraction_only', False)) is not bool):
                errors.append('reference_source requires a nonempty id and a supported role')
                continue
            if v['id'] in refs and not same_value(refs[v['id']], v):
                errors.append('reference_source: incompatible claims; reconcile explicitly')
                continue
            refs[v['id']] = v
            if role not in owners.setdefault(k, []):
                owners[k].append(role)
            continue
        if k in merged and not same_value(merged[k], v):
            errors.append(f'{k}: incompatible claims; reconcile explicitly');continue
        if k not in merged: merged[k]=v;owners[k]=[]
        if role not in owners[k]:owners[k].append(role)
    if refs:
        merged['reference_source'] = next(iter(refs.values())) if len(refs) == 1 else list(refs.values())
    for k,v in locks.items():
        if k not in OWNERS or not valid_field(v): errors.append(f'{k}: invalid lock');continue
        if k not in merged or not same_value(merged[k], v):errors.append(f'{k}: missing or changed locked field')
    required=record.get('required_fields',[])
    if not isinstance(required,list):errors.append('required_fields must be a list');required=[]
    for k in required:
        if not isinstance(k,str) or k not in merged:errors.append(f'{k}: missing required field')
    style=merged.get('style_intent'); capture=merged.get('capture_profile'); lights=merged.get('light_ledger')
    if not isinstance(style,dict) or style.get('medium') not in ('photo','illustration','lineart','3d','other'):
        errors.append('style_intent.medium must explicitly select medium')
    elif capture is not None:
        if not isinstance(capture,dict) or capture.get('mode') not in ('physical_photo','virtual'):
            errors.append('capture_profile.mode missing or invalid')
        elif style['medium']!='photo' and capture['mode']=='physical_photo': errors.append('non-photo medium conflicts with photographic capture')
    if lights is not None:
        if not isinstance(lights,list) or not all(isinstance(v,dict) and isinstance(v.get('id'),str) and v['id'].strip() for v in lights):errors.append('light_ledger requires named sources')
        elif len({v['id'].strip() for v in lights})!=len(lights):errors.append('duplicate light source IDs')
    ex=record.get('execution',{})
    if not isinstance(ex,dict): errors.append('execution must be an object');return result()
    track=ex.get('track'); cap=ex.get('capability')
    if track not in ('text_generate','reference_generate','strict_edit','prompt_only') or cap not in ('A','B','C','D'):
        errors.append('execution track or capability invalid');return result()
    if track=='text_generate' and cap=='D': errors.append('no generation capability')
    if track=='text_generate' and (present(ex.get('source_id')) or present(ex.get('binding_evidence'))): errors.append('text generation cannot declare a bound source')
    bindings = reference_plan(refs, merged, owners, ex, errors)
    if track in ('reference_generate','strict_edit'):
        anchor=merged.get('identity_anchor')
        if cap not in ('A','B') or (track=='strict_edit' and cap!='A'): errors.append('declared tool capability insufficient')
        target=merged.get('edit_source',anchor) if track=='strict_edit' else merged.get('reference_source',anchor)
        if track == 'reference_generate' and bindings is not None:
            target = bindings[0] if bindings else None
        if 'identity_anchor' in merged and (not isinstance(anchor,dict) or not isinstance(anchor.get('id'),str) or not anchor['id'].strip()): errors.append('invalid identity anchor')
        if not isinstance(target,dict) or not isinstance(target.get('id'),str) or not target['id'].strip() or ex.get('source_id')!=target['id'] or not isinstance(ex.get('binding_evidence'),str) or not ex['binding_evidence'].strip():errors.append('no consistent source binding record')
        if track=='strict_edit' and 'edit_source' in merged and isinstance(anchor,dict) and isinstance(target,dict) and target.get('identity_anchor_id')!=anchor.get('id'): errors.append('edit source not linked to declared identity')
    transition=record.get('scene_transition')
    if transition is not None:
        if not isinstance(transition,dict): errors.append('scene_transition must be an object')
        else:
            old,new=transition.get('from_scene_id'),transition.get('to_scene_id')
            if not all(isinstance(v,str) and v.strip() for v in (old,new)) or old==new: errors.append('scene transition requires distinct source and target scene IDs')
            scope=transition.get('reference_scope')
            reference_scope='reference_source' if 'reference_source' in merged else 'identity_only'
            if bindings and all(v['role'] == 'identity' for v in bindings):
                reference_scope = 'identity_only'
            scopes={'text_generate':{'none'},'reference_generate':{reference_scope},'strict_edit':{'edit_source'},'prompt_only':{'none','identity_only','edit_source','reference_source'}}
            if not isinstance(scope,str) or scope not in scopes[track]: errors.append('scene transition reference scope conflicts with execution track')
            if scope == 'reference_source' and 'reference_source' not in merged:
                errors.append('reference_source: missing scene transition reference')
            origins=transition.get('field_origins')
            if not isinstance(origins,dict): errors.append('scene transition requires field_origins'); origins={}
            refresh={'environment','light_ledger'}
            if any(k in merged for k in ('identity_anchor','skin_intrinsic','surface_state')): refresh.add('surface_state')
            for k in sorted(refresh):
                if k not in merged or origins.get(k)!='target': errors.append(f'{k}: rebuild from target scene')
            for k in ('capture_profile','style_intent'):
                if k in merged and origins.get(k)!='target' and not (origins.get(k)=='explicit_carry' and k in locks): errors.append(f'{k}: require target value or explicit locked carry')
            if any(k not in {'environment','light_ledger','surface_state','capture_profile','style_intent'} for k in origins): errors.append('unknown scene transition origin field')
    # Applies to every execution, including a completely unrelated new subject.
    if 'context_mode' in ex and ex['context_mode'] not in ('explicit','isolated','context_only','unknown'):
        errors.append('invalid context_mode')
    if 'known_context_mismatch' in ex and type(ex['known_context_mismatch']) is not bool:
        errors.append('invalid known_context_mismatch')
    if track!='prompt_only' and ex.get('known_context_mismatch') is True:
        if ex.get('context_mode') not in ('explicit','isolated'):
            errors.append('known scene mismatch: change input path before retesting')
        elif not isinstance(ex.get('context_evidence'),str) or not ex['context_evidence'].strip():
            errors.append('known scene mismatch: document the actual changed input path')
    # Autonomous media tests must not use implicit chat images or undisclosed paid calls.
    # These are declarations and must be checked against the actual tool contract before submission.
    if record.get('autonomous_test') is True and track!='prompt_only':
        safety=ex.get('test_isolation')
        if not isinstance(safety,dict): errors.append('missing autonomous media isolation evidence')
        else:
            if safety.get('explicit_inputs_only') is not True or safety.get('private_review') is not True or safety.get('zero_extra_cost_verified') is not True: errors.append('unverified input isolation, private review or zero cost')
            if not isinstance(safety.get('evidence'),str) or not safety['evidence'].strip(): errors.append('missing tool capability evidence')
            allowed=safety.get('allowed_source_ids'); actual=safety.get('submitted_source_ids')
            if not isinstance(allowed,list) or not isinstance(actual,list) or not all(isinstance(i,str) and i.strip() for i in allowed+actual): errors.append('invalid source allowlist')
            elif any(i not in allowed for i in actual) or len(set(actual))!=len(actual): errors.append('unexpected or duplicate source input')
            elif track=='text_generate' and actual: errors.append('independent generation received image inputs')
            elif track in ('strict_edit','reference_generate') and ex.get('source_id') not in actual: errors.append('declared bound source not in submitted inputs')
    return result()

class Tests(unittest.TestCase):
    def base(self):
        return {'claims':[{'field':'identity_anchor','role':'human','value':{'id':'fictional-fixture'}},{'field':'skin_intrinsic','role':'human','value':'fixed regional pigmentation'},{'field':'environment','role':'environment','value':'window'},{'field':'light_ledger','role':'lighting','value':[{'id':'window','direction':'left'}]},{'field':'capture_profile','role':'photography','value':{'mode':'physical_photo','framing':'head and shoulders'}},{'field':'style_intent','role':'user','value':{'medium':'photo'}},{'field':'surface_state','role':'human','value':'dry'}], 'locked_fields':{'skin_intrinsic':'fixed regional pigmentation'},'required_fields':['identity_anchor','environment','light_ledger','skin_intrinsic'],'execution':{'track':'text_generate','capability':'C'}}
    def check(self,r,ok=True):
        x=compose(r);self.assertEqual(x['status'],'ready_for_prompt' if ok else 'blocked');self.assertFalse(x['visual_pass']);return x
    def test_window(self): self.check(self.base())
    def test_rain(self):
        r=self.base();r['claims'][2]['value']='rainy night store';r['claims'][3]['value']=[{'id':'store','direction':'left front'},{'id':'street','direction':'right rear'}];r['claims'][6]['value']='damp';self.check(r)
    def test_warm(self):
        r=self.base();r['claims'][3]['value']=[{'id':'warm lamp','color':'warm'}];self.check(r)
    def test_unauthorized_skin(self):
        r=self.base();r['claims'].append({'field':'skin_intrinsic','role':'photography','value':'orange'});self.check(r,False)
    def test_changed_lock(self):
        r=self.base();r['claims'][1]['value']='orange';self.check(r,False)
    def test_conflicting_lights(self):
        r=self.base();r['claims'].append({'field':'light_ledger','role':'photography','value':[{'id':'flash'}]});self.check(r,False)
    def test_duplicate_lights(self):
        r=self.base();r['claims'][3]['value']=[{'id':'window'},{'id':'window'}];self.check(r,False)
    def test_exact_dedup(self):
        r=self.base();r['claims'].append({'field':'light_ledger','role':'photography','value':r['claims'][3]['value']});x=self.check(r);self.assertEqual(len(x['fields']['light_ledger']),1)
    def test_nonphoto_conflict(self):
        r=self.base();r['claims'][5]['value']={'medium':'lineart'};self.check(r,False)
    def test_lineart_virtual(self):
        r=self.base();r['claims'][5]['value']={'medium':'lineart'};r['claims'][4]['value']={'mode':'virtual'};self.check(r)
    def test_reference(self):
        r=self.base();r['execution']={'track':'reference_generate','capability':'B','source_id':'fictional-fixture','binding_evidence':'test fixture only'};self.check(r)
    def test_wrong_anchor(self):
        r=self.base();r['execution']={'track':'reference_generate','capability':'B','source_id':'another','binding_evidence':'test fixture only'};self.check(r,False)
    def test_strict_edit_no_capability(self):
        r=self.base();r['execution']={'track':'strict_edit','capability':'B','source_id':'fictional-fixture','binding_evidence':'test fixture only'};self.check(r,False)
    def test_prompt_only(self):
        r=self.base();r['execution']={'track':'prompt_only','capability':'D'};self.check(r)
    def test_text_only_no_tool(self):
        r=self.base();r['execution']['capability']='D';self.check(r,False)
    def test_missing_required(self):
        r=self.base();r['required_fields'].append('anatomy');self.check(r,False)
    def test_malformed_claim(self):
        r=self.base();r['claims'].append({'field':[],'role':'human','value':'invalid'});self.check(r,False)

    def test_separate_edit_source(self):
        r=self.base();r['claims'].append({'field':'edit_source','role':'human','value':{'id':'frame-2','identity_anchor_id':'fictional-fixture'}})
        r['execution']={'track':'strict_edit','capability':'A','source_id':'frame-2','binding_evidence':'fixture only'};self.check(r)
    def test_separate_edit_source_wrong_identity(self):
        r=self.base();r['claims'].append({'field':'edit_source','role':'human','value':{'id':'frame-2','identity_anchor_id':'other'}})
        r['execution']={'track':'strict_edit','capability':'A','source_id':'frame-2','binding_evidence':'fixture only'};self.check(r,False)
    def test_reference_cannot_substitute_edit_source(self):
        r=self.base();r['claims'].append({'field':'edit_source','role':'human','value':{'id':'frame-2','identity_anchor_id':'fictional-fixture'}})
        r['execution']={'track':'reference_generate','capability':'B','source_id':'frame-2','binding_evidence':'fixture only'};self.check(r,False)
    def nonhuman(self,track):
        r=self.base()
        r['claims']=[c for c in r['claims'] if c['field'] not in ('identity_anchor','skin_intrinsic','surface_state')]
        r['locked_fields']={};r['required_fields']=['environment','light_ledger','capture_profile','style_intent']
        if track=='strict_edit':
            source={'field':'edit_source','role':'photography','value':{'id':'product-fixture'}}
        else:
            source={'field':'reference_source','role':'style','value':{'id':'style-fixture','role':'style'}}
        r['claims'].append(source)
        r['execution']={'track':track,'capability':'A' if track=='strict_edit' else 'B','source_id':source['value']['id'],'binding_evidence':'fixture only'}
        r['scene_transition']={'from_scene_id':'studio','to_scene_id':'window','reference_scope':source['field'],'field_origins':{k:'target' for k in ('environment','light_ledger','capture_profile','style_intent')}}
        return r
    def test_nonhuman_product_edit(self):
        r=self.nonhuman('strict_edit');x=self.check(r)
        self.assertEqual(x['fields']['edit_source']['id'],'product-fixture')
        self.assertNotIn('identity_anchor',x['fields']);self.assertNotIn('surface_state',x['fields'])
    def test_nonhuman_style_reference(self):
        r=self.nonhuman('reference_generate');x=self.check(r)
        self.assertEqual(x['fields']['reference_source'],{'id':'style-fixture','role':'style'})
        self.assertNotIn('identity_anchor',x['fields']);self.assertNotIn('surface_state',x['fields'])
    def test_nonhuman_wrong_source_binding(self):
        for track in ('strict_edit','reference_generate'):
            with self.subTest(track=track):
                r=self.nonhuman(track);r['execution']['source_id']='unrelated-fixture'
                self.assertIn('no consistent source binding record',self.check(r,False)['errors'])
    def test_nonhuman_missing_source(self):
        for track in ('strict_edit','reference_generate'):
            with self.subTest(track=track):
                r=self.nonhuman(track);r['claims']=r['claims'][:-1]
                self.assertIn('no consistent source binding record',self.check(r,False)['errors'])
    def test_generic_reference_invalid_role(self):
        for role in ('identity','unknown',['style']):
            with self.subTest(role=role):
                r=self.nonhuman('reference_generate');r['claims'][-1]['value']['role']=role
                self.assertIn('reference_source requires a nonempty id and a supported role',self.check(r,False)['errors'])
    def test_generic_reference_cannot_bypass_edit_identity_link(self):
        r=self.base();r['claims'].extend([
            {'field':'edit_source','role':'photography','value':{'id':'frame-2','identity_anchor_id':'another-person'}},
            {'field':'reference_source','role':'style','value':{'id':'frame-2','role':'style'}}])
        r['execution']={'track':'strict_edit','capability':'A','source_id':'frame-2','binding_evidence':'fixture only'}
        self.assertIn('edit source not linked to declared identity',self.check(r,False)['errors'])
    def test_autonomous_unverified(self):
        r=self.base();r['autonomous_test']=True;self.check(r,False)
    def safe(self,r):
        r['autonomous_test']=True;r['execution']['test_isolation']={'explicit_inputs_only':True,'private_review':True,'zero_extra_cost_verified':True,'evidence':'fixture only','allowed_source_ids':[],'submitted_source_ids':[]};return r
    def test_autonomous_text(self): self.check(self.safe(self.base()))
    def test_autonomous_implicit_input(self):
        r=self.safe(self.base());r['execution']['test_isolation']['submitted_source_ids']=['unapproved'];self.check(r,False)
    def test_autonomous_cost_unknown(self):
        r=self.safe(self.base());r['execution']['test_isolation']['zero_extra_cost_verified']=False;self.check(r,False)
    def test_autonomous_no_private_review(self):
        r=self.safe(self.base());r['execution']['test_isolation']['private_review']=False;self.check(r,False)
    def test_text_with_reference(self):
        r=self.safe(self.base());r['execution']['test_isolation'].update(allowed_source_ids=['fictional-fixture'],submitted_source_ids=['fictional-fixture']);self.check(r,False)
    def test_autonomous_reference_bound(self):
        r=self.base();r['execution']={'track':'reference_generate','capability':'B','source_id':'fictional-fixture','binding_evidence':'fixture only'};self.safe(r);r['execution']['test_isolation'].update(allowed_source_ids=['fictional-fixture'],submitted_source_ids=['fictional-fixture']);self.check(r)
    def test_autonomous_reference_not_submitted(self):
        r=self.base();r['execution']={'track':'reference_generate','capability':'B','source_id':'fictional-fixture','binding_evidence':'fixture only'};self.safe(r);self.check(r,False)

    def transition(self):
        r=self.base();r['claims'][2]['value']='midday sidewalk';r['claims'][3]['value']=[{'id':'sun','direction':'upper left'}];r['scene_transition']={'from_scene_id':'rain','to_scene_id':'daylight','reference_scope':'none','field_origins':{k:'target' for k in ('environment','light_ledger','surface_state','capture_profile','style_intent')}};return r
    def test_scene_transition(self): self.check(self.transition())
    def test_stale_surface_state(self):
        r=self.transition();r['scene_transition']['field_origins']['surface_state']='source';self.check(r,False)
    def test_stale_light(self):
        r=self.transition();r['scene_transition']['field_origins']['light_ledger']='explicit_carry';self.check(r,False)
    def test_missing_target_environment(self):
        r=self.transition();r['claims']=[c for c in r['claims'] if c['field']!='environment'];self.check(r,False)
    def test_scene_transition_locked_style(self):
        r=self.transition();r['scene_transition']['field_origins']['style_intent']='explicit_carry';r['locked_fields']['style_intent']={'medium':'photo'};self.check(r)
    def test_scene_transition_unlocked_style(self):
        r=self.transition();r['scene_transition']['field_origins']['style_intent']='explicit_carry';self.check(r,False)
    def test_scene_transition_reference_scope(self):
        r=self.transition();r['execution']={'track':'reference_generate','capability':'B','source_id':'fictional-fixture','binding_evidence':'fixture only'};self.check(r,False);r['scene_transition']['reference_scope']='identity_only';self.check(r)
    def test_known_context_mismatch(self):
        r=self.transition();r['execution'].update(context_mode='context_only',known_context_mismatch=True);self.check(r,False);r['execution']['context_mode']='isolated';self.check(r,False);r['execution']['context_evidence']='fixture: distinct task context';self.check(r)
    def test_new_subject_known_context_mismatch(self):
        r=self.base();r['execution'].update(context_mode='context_only',known_context_mismatch=True);self.check(r,False)
    def test_new_subject_unknown_context_mismatch(self):
        r=self.base();r['execution']['known_context_mismatch']=True;self.check(r,False)
    def test_new_subject_explicit_path_requires_evidence(self):
        r=self.base();r['execution'].update(context_mode='explicit',known_context_mismatch=True);self.check(r,False);r['execution']['context_evidence']='fixture: explicit prompt and approved inputs';self.check(r)
    def test_new_subject_bad_context_flag(self):
        r=self.base();r['execution']['known_context_mismatch']='true';self.check(r,False)
    def test_new_subject_bad_context_mode(self):
        r=self.base();r['execution']['context_mode']='unverified magic';self.check(r,False)
    def test_prompt_only_fallback_after_mismatch(self):
        r=self.base();r['execution'].update(track='prompt_only',capability='D',context_mode='context_only',known_context_mismatch=True);self.check(r)
    def test_same_scene_not_transition(self):
        r=self.transition();r['scene_transition']['to_scene_id']='rain';self.check(r,False)
    def test_scene_transition_bad_flag(self):
        r=self.transition();r['execution']['known_context_mismatch']='yes';self.check(r,False)

if __name__=='__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')
    import argparse
    if sys.argv[1:] != ['--self-test']:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument('record')
        args=parser.parse_args()

    if sys.argv[1:]==['--self-test']:unittest.main(argv=[sys.argv[0]])
    else:
        with open(args.record,encoding='utf-8') as f:print(json.dumps(compose(json.load(f)),ensure_ascii=False,indent=2))
