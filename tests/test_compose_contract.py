"""Exercise the declared scene plan through the standalone CLI, without media."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'skills/realistic-photography/scripts/compose_contract.py'


def plan():
    return {
        'claims': [
            {'field': 'environment', 'role': 'photography', 'value': '窗边小桌'},
            {'field': 'light_ledger', 'role': 'lighting', 'value': [{'id': 'window'}]},
            {'field': 'style_intent', 'role': 'user', 'value': {'medium': 'photo'}},
        ],
        'scene_transition': {
            'from_scene_id': 'hall', 'to_scene_id': 'window', 'reference_scope': 'none',
            'field_origins': {'environment': 'target', 'light_ledger': 'target', 'style_intent': 'target'},
        },
        'execution': {'track': 'prompt_only', 'capability': 'D'},
    }


class ComposeContract(unittest.TestCase):
    def check(self, record, error=None):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'plan.json'
            path.write_text(json.dumps(record, ensure_ascii=False), encoding='utf-8')
            run = subprocess.run([sys.executable, '-B', str(SCRIPT), str(path)], cwd=temp,
                                 capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        self.assertFalse(result['visual_pass'])
        self.assertEqual(result['status'], 'blocked' if error else 'ready_for_prompt')
        if error:
            self.assertIn(error, result['errors'])
        return result

    def test_empty_claim_array_without_plan(self):
        self.check([], 'record must be an object')

    def test_blank_target_environment(self):
        record = plan()
        self.check(record)
        record['claims'][0]['value'] = ' \t　'
        self.check(record, 'environment: rebuild from target scene')

    def test_boolean_lock_is_not_numeric(self):
        record = plan()
        claim = record['claims'][1]
        claim['value'][0].update(visible=True, power=1.0)
        record['locked_fields'] = {'light_ledger': [{'id': 'window', 'visible': True, 'power': 1}]}
        self.check(record)  # 1.0 and 1 are the same number.
        claim['value'][0]['visible'] = 1
        self.check(record, 'light_ledger: missing or changed locked field')
        record['claims'].append({'field': 'light_ledger', 'role': 'user',
                                 'value': record.pop('locked_fields')['light_ledger']})
        self.check(record, 'light_ledger: incompatible claims; reconcile explicitly')

    def test_prompt_only_explicit_reference_scope(self):
        record = plan()
        record['scene_transition']['reference_scope'] = 'reference_source'
        self.check(record, 'reference_source: missing scene transition reference')
        record['claims'].append({'field': 'reference_source', 'role': 'style',
                                 'value': {'id': 'ref-1', 'role': 'style'}})
        self.check(record)  # Valid planning does not require a tool or submitted assets.

    def test_prompt_only_keeps_review_copy_out_of_identity_slot(self):
        record = plan()
        scene = record['scene_transition']
        scene.update(to_scene_id='02', reference_scope='reference_source')
        scene['field_origins']['surface_state'] = 'target'
        anchor = {'id': 'A', 'label': '白底无字三视图'}
        review = {'id': 'B', 'role': 'extraction_only', 'label': '评审副本：保留色样和批注'}
        cloth = {'id': 'C', 'role': 'material', 'scope': '只借衣料颜色'}
        record['required_fields'] = ['identity_anchor']
        record['locked_fields'] = {'skin_intrinsic': '原肤色'}
        record['claims'].extend([
            {'field': 'identity_anchor', 'role': 'human', 'value': anchor},
            {'field': 'reference_source', 'role': 'user', 'value': review},
            {'field': 'reference_source', 'role': 'style', 'value': cloth},
            {'field': 'skin_intrinsic', 'role': 'human', 'value': '原肤色'},
            {'field': 'surface_state', 'role': 'human', 'value': '干燥'},
        ])
        for order in ([review, cloth], [cloth, review]):
            result = self.check(record)
            self.assertEqual(result['fields']['reference_source'], order)
            self.assertNotIn('reference_bindings', result)
            anchor['id'] = 'B'
            held = self.check(record, 'identity_anchor: extraction-only reference cannot supply identity')
            self.assertIn(review, held['fields']['reference_source'])
            self.assertNotIn('reference_bindings', held)
            anchor['id'] = 'A'
            record['claims'].reverse()
            review.update(role='style', extraction_only=True)
        anchor['id'] = ['B']
        self.check(record, 'invalid identity anchor')

    def multi(self):
        record = plan()
        record.pop('scene_transition')
        record['claims'].extend([
            {'field': 'reference_source', 'role': 'photography', 'value': {'id': 'A', 'role': 'composition'}},
            {'field': 'identity_anchor', 'role': 'human', 'value': {'id': 'B'}},
            {'field': 'reference_source', 'role': 'environment', 'value': {'id': 'C', 'role': 'environment'}},
        ])
        record['execution'] = {
            'track': 'reference_generate', 'capability': 'B', 'source_id': 'B',
            'binding_evidence': 'fixture only', 'multiple_references': True,
            'reference_bindings': [{'id': 'B', 'role': 'identity'}, {'id': 'C', 'role': 'environment'}],
        }
        return record

    def test_layout_stays_local_as_identity_and_scene_are_reindexed(self):
        record = self.multi()
        result = self.check(record)
        self.assertEqual(result['reference_bindings'], record['execution']['reference_bindings'])
        refs = result['fields']['reference_source']
        self.assertEqual([r['id'] for r in refs], ['A', 'C'])
        record['locked_fields'] = {'reference_source': refs}
        record['claims'].append(record['claims'][-1])  # repeated identical contribution
        self.check(record)
        record['claims'][-1]['value']['role'] = 'style'
        self.check(record, 'reference_source: missing or changed locked field')

    def test_composition_never_binds_as_a_generation_source(self):
        record = self.multi()
        record['claims'] = record['claims'][:-2]
        ex = record['execution']
        ex['source_id'] = 'A'
        del ex['reference_bindings']
        self.check(record, 'extraction-only reference cannot be bound')
        ex['reference_bindings'] = [{'id': 'A', 'role': 'identity'}]
        self.check(record, 'extraction-only reference cannot be bound')
        record['execution'] = {'track': 'prompt_only', 'capability': 'D'}
        self.assertEqual(self.check(record)['fields']['reference_source']['id'], 'A')

    def test_secondary_binding_needs_matching_roles_and_slots(self):
        record = self.multi()
        ex = record['execution']
        ex['multiple_references'] = 1
        self.check(record, 'multiple input capability unconfirmed')
        ex['multiple_references'] = True
        for malformed in (None, [None], ex['reference_bindings'][:1],
                          [{'id': 'C', 'role': 'identity'}, {'id': 'B', 'role': 'environment'}]):
            ex['reference_bindings'] = malformed
            self.check(record, 'reference_bindings: missing or changed inputs')

    def test_approved_edit_base_and_prohibited_reference_are_not_interchangeable(self):
        record = self.multi()
        ex = record['execution']
        ex.update(track='strict_edit', capability='A', source_id='A')
        ex['reference_bindings'].insert(0, {'id': 'A', 'role': 'edit_source'})
        base = {'field': 'edit_source', 'role': 'photography', 'value': {'id': 'A', 'identity_anchor_id': 'B'}}
        record['claims'].append(base)
        self.check(record, 'extraction-only reference cannot be bound')
        base['role'] = 'user'
        self.check(record)
        record['claims'][3]['value']['extraction_only'] = True
        self.check(record, 'extraction-only reference cannot be bound')

    def test_isolation_cannot_add_layout_even_when_allowlisted(self):
        record = self.multi()
        record['autonomous_test'] = True
        safety = record['execution']['test_isolation'] = {
            'explicit_inputs_only': True, 'private_review': True, 'zero_extra_cost_verified': True,
            'evidence': 'fixture only', 'allowed_source_ids': ['A', 'B', 'C'], 'submitted_source_ids': ['B', 'C']}
        self.check(record)
        for ids in (['A', 'B', 'C'], ['B'], ['C', 'B']):
            safety['submitted_source_ids'] = ids
            self.check(record, 'submitted inputs differ from reference bindings')

    def test_independent_scene_and_style_do_not_overwrite_each_other(self):
        record = plan()
        record['scene_transition']['reference_scope'] = 'reference_source'
        for name, role in [('C', 'environment'), ('D', 'style')]:
            record['claims'].append({'field': 'reference_source', 'role': role, 'value': {'id': name, 'role': role}})
        self.assertNotIn('reference_bindings', self.check(record))  # only writing a prompt
        record['execution'] = {
            'track': 'reference_generate', 'capability': 'B', 'source_id': 'C',
            'binding_evidence': 'fixture only', 'multiple_references': True,
            'reference_bindings': [{'id': 'C', 'role': 'environment'}, {'id': 'D', 'role': 'style'}]}
        self.check(record)
        record['claims'][-1]['value']['id'] = 'C'
        self.check(record, 'reference_source: incompatible claims; reconcile explicitly')

    def test_old_single_source_cannot_attest_to_multiple_submissions(self):
        record = self.multi()
        del record['claims'][3]  # only identity and scene
        ex = record['execution']
        ex['test_isolation'] = {'submitted_source_ids': ['B', 'C']}
        self.check(record)
        del ex['reference_bindings'], ex['multiple_references']
        ex['source_id'] = 'C'  # legacy primary guide
        self.check(record, 'reference_bindings: missing or changed inputs')

    def test_scene_scope_uses_inputs_not_extracted_layout(self):
        record = self.multi()
        record['claims'].pop()  # only layout and identity
        record['claims'].append({'field': 'surface_state', 'role': 'human', 'value': 'dry'})
        record['execution']['reference_bindings'].pop()
        scene = record['scene_transition'] = plan()['scene_transition']
        scene['field_origins']['surface_state'] = 'target'
        scene['reference_scope'] = 'identity_only'
        self.check(record)
        scene['reference_scope'] = 'reference_source'
        self.check(record, 'scene transition reference scope conflicts with execution track')
