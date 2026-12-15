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
