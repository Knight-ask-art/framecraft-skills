"""Offline public CLI, including the exact generated receipt against the shared gate."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / 'skills' / 'gpt-image-26-sunburst'


def seal(record, key):
    record.pop(key, None)
    # Fixture keys are ASCII, values are integers or literal Unicode.
    raw = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    record[key] = 'sha256:' + hashlib.sha256(raw.encode()).hexdigest()
    return record


class SunburstDraft(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / '单独 安装'
        shutil.copytree(SKILL, self.root)
        example = self.root / 'assets/handoff-v2/examples'
        self.packet = json.loads((example / 'handoff.json').read_text(encoding='utf-8'))
        self.offer = json.loads((example / 'capability.json').read_text(encoding='utf-8'))

    def save(self, filename, data):
        (self.root / filename).write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')

    def run_cli(self, *args, expect=0, script='sunburst_handoff.py'):
        p = subprocess.run([sys.executable, '-B', str(self.root / 'scripts' / script), *args],
                           cwd=self.root, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(p.returncode, expect, p.stderr + p.stdout)
        self.assertNotIn('Traceback', p.stderr)
        data = json.loads(p.stdout)
        if expect:
            self.assertEqual(data['status'], 'blocked')
            self.assertNotIn('text', data)
            self.assertNotIn('receipt', data)
        return data

    def test_explicit_cli_utf8_on_legacy_streams(self):
        literal = '牌上只写「渡口」。'
        self.packet['task']['context'].append({'id': 'ctx:sign', 'owner': 'host', 'text': literal})
        self.save('brief.json', seal(self.packet, 'handoff_id'))
        run = subprocess.run([sys.executable, '-B', str(self.root / 'scripts/sunburst_handoff.py'), 'brief.json'],
                             cwd=self.root, capture_output=True, env=dict(os.environ, PYTHONIOENCODING='cp1252'))
        self.assertEqual(run.returncode, 0, run.stderr.decode('utf-8', errors='replace'))
        result = json.loads(run.stdout.decode('utf-8'))
        self.assertEqual(result['coverage']['ctx:sign'], literal)
        self.assertIn(literal.encode('utf-8'), run.stdout)

    def test_import_preserves_legacy_stream_configuration(self):
        code = (
            'import sys; before = (sys.stdout.encoding, sys.stderr.encoding); '
            'assert before == ("cp1252", "cp1252"), before; '
            'import sunburst_handoff; '
            'assert (sys.stdout.encoding, sys.stderr.encoding) == before'
        )
        run = subprocess.run([sys.executable, '-B', '-c', code], cwd=self.root / 'scripts',
                             capture_output=True, env=dict(os.environ, PYTHONIOENCODING='cp1252'))
        self.assertEqual(run.returncode, 0, run.stderr.decode('utf-8', errors='replace'))
        self.assertEqual(run.stdout, b'')

    def test_exact_lettering_preserved_without_faking_a_receipt(self):
        literal = '牌上只写「渡口  03\nTIDE · 7:05」；不另加店名。'
        self.packet['task']['context'].append({'id': 'ctx:sign', 'owner': 'host', 'text': literal})
        self.packet['relations'][0]['strength'] = 'preferred'
        self.save('交接.json', seal(self.packet, 'handoff_id'))
        result = self.run_cli('交接.json')
        self.assertEqual(result['status'], 'draft_only')
        self.assertEqual(result['coverage']['ctx:sign'], literal)
        self.assertIn(literal, result['text'])
        self.assertIn('Prefer: ' + self.packet['relations'][0]['fallback_text'], result['text'])
        self.assertIn('Preserve intrinsic color.', result['text'])
        self.assertNotIn('sha256:', result['text'])
        self.assertFalse(result['executed'] or result['visual_acceptance'])
        self.assertNotIn('receipt', result)

    def test_real_contract_roundtrip_with_synthetic_declarations_only(self):
        self.packet['relations'][0]['requires'] = ['text']
        self.save('h.json', seal(self.packet, 'handoff_id'))
        self.offer.update(compiler_id='gpt-image-26-sunburst', model='gpt-image-2.6-sunburst',
                          handoff_id=self.packet['handoff_id'])
        self.save('c.json', seal(self.offer, 'record_id'))
        draft = self.run_cli('h.json', '--capability', 'c.json')
        self.save('r.json', draft['receipt'])
        (self.root / 'text.txt').write_bytes(draft['text'].encode())
        checks = self.run_cli('check-compile', 'h.json', 'c.json', 'r.json', '--text', 'text.txt',
                              script='handoff_contract.py')
        self.assertEqual(checks, draft['checks'])
        self.assertTrue(checks['semantic_review_required'])
        self.assertEqual(checks['semantic_review_declared'], 'pending')
        self.assertFalse(checks['actual_input_verified'] or checks['executed'])
        self.assertEqual(len(draft['receipt']['mappings']), 21)
        self.offer['capabilities']['text'] = 'unknown'
        self.save('c.json', seal(self.offer, 'record_id'))
        self.run_cli('h.json', '--capability', 'c.json', expect=2)

    def test_no_silent_conversion_or_missing_visual_binding(self):
        self.packet['task']['operation'] = 'analysis'
        self.save('h.json', seal(self.packet, 'handoff_id'))
        self.assertIn('generation only', self.run_cli('h.json', expect=2)['reason'])
        self.packet['task']['operation'] = 'generate'
        self.packet['references'] = [dict(id='binding', role='style', asset_id=None,
                                          locator='not bound', use='ink only',
                                          required=True, requires_native_role=False)]
        self.save('h.json', seal(self.packet, 'handoff_id'))
        self.assertIn('reference binding', self.run_cli('h.json', expect=2)['reason'])
        self.packet['references'].clear()
        self.packet['relations'][0]['requires'] = ['exact_color_values']
        self.save('h.json', seal(self.packet, 'handoff_id'))
        self.assertIn('non-text', self.run_cli('h.json', expect=2)['reason'])
        self.packet['task']['medium'] = 'ink'
        self.save('h.json', self.packet)
        self.assertIn('E_STALE', self.run_cli('h.json', expect=2)['reason'])
