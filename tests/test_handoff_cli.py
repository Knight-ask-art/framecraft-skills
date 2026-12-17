"""Offline checks for the source and both published handoff entry points."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / 'shared'
SCRIPT = 'scripts/handoff_contract.py'
EXAMPLES = 'assets/handoff-v2/examples'
EXECUTION = [
    SCRIPT, 'check-execution',
    *(f'{EXAMPLES}/{name}.json' for name in ('handoff', 'capability', 'compile', 'not-submitted')),
    '--text', f'{EXAMPLES}/compiled.txt',
]


class HandoffCLI(unittest.TestCase):
    def command(self, cwd, *args, code=0):
        run = subprocess.run([sys.executable, '-B', *args], cwd=cwd,
                             capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        return run.stderr if code else json.loads(run.stdout)

    def test_source_schema_location(self):
        actual = self.command(ROOT, 'shared/handoff_contract.py', 'validate',
                              'shared/handoff-v2/examples/handoff.json')
        expected = json.loads((SHARED / 'handoff-v2/examples/checks.json').read_text(encoding='utf-8'))
        self.assertEqual(actual, expected['design'])

    def test_receiver_documented_example(self):
        doc = (SHARED / 'handoff-v2/receiver-examples/README.md').read_text(encoding='utf-8')
        # Assert the fixed command is documented; never execute text from Markdown.
        self.assertIn('python ' + ' '.join(EXECUTION), doc)
        for name in ('lighting-design', 'gpt-image-26-sunburst'):
            with self.subTest(name=name):
                skill = ROOT / 'skills' / name
                expected = json.loads((skill / EXAMPLES / 'checks.json').read_text(encoding='utf-8'))
                self.assertEqual(self.command(skill, *EXECUTION), expected['execution'])

    def test_asset_map_is_not_optional_when_supplied(self):
        skill = ROOT / 'skills' / 'lighting-design'
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'assets.json'
            args = [*EXECUTION, '--assets', str(path)]
            for value in ([], None, ['window']):
                with self.subTest(value=value):
                    path.write_text(json.dumps(value), encoding='utf-8')
                    self.assertIn('E_ASSET_MAP', self.command(skill, *args, code=2))
            path.write_text('{}', encoding='utf-8')
            self.assertFalse(self.command(skill, *args)['controlled_candidate'])
