"""Exercise the shared entry points and two separately copied skill directories."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PHOTO = ROOT / 'skills' / 'realistic-photography'
HUMAN = ROOT / 'skills' / 'realistic-human-skin'
SHARED = ROOT / 'shared'


class PackageCLI(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cwd = Path(directory.name)

    def cli(self, script, *args, code=0, cwd=None):
        proc = subprocess.run([sys.executable, '-B', str(script), *args],
                              cwd=cwd or self.cwd, capture_output=True, text=True,
                              encoding='utf-8')
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        self.assertNotIn('Traceback', proc.stderr)
        if code:
            self.assertEqual(proc.stdout, '')
            self.assertIn('usage:', proc.stderr)
        return proc.stdout

    def test_probe_catalogs(self):
        source = SHARED / 'select_probe.py'
        index = {}
        for root, own, other in ((PHOTO, 'P12-KITCHEN', 'H12-MARKET'),
                                 (HUMAN, 'H12-MARKET', 'P12-KITCHEN')):
            cases = json.loads((root / 'assets/probes.json').read_text(encoding='utf-8'))
            self.assertTrue(index.keys().isdisjoint(cases))
            index.update(cases)
            with tempfile.TemporaryDirectory() as folder:
                installed = shutil.copytree(root, Path(folder) / '单装 skill')
                script = installed / 'scripts/select_probe.py'
                self.assertEqual(self.cli(script, '--list').splitlines(), sorted(cases))
                self.assertEqual(self.cli(script, own, cwd=installed), cases[own] + '\n')
                self.assertEqual(self.cli(source, own), cases[own] + '\n')
                self.cli(script, other, code=2)
                self.cli(script, '--self-test')
        self.assertEqual(self.cli(source, '--list').splitlines(), sorted(index))
        self.cli(source, '--self-test', cwd=ROOT)

    def test_shared_index_does_not_shadow_duplicate_ids(self):
        folder = self.cwd / 'shared'
        folder.mkdir()
        script = shutil.copy(SHARED / 'select_probe.py', folder)
        for root in (PHOTO, HUMAN):
            assets = self.cwd / 'skills' / root.name / 'assets'
            assets.mkdir(parents=True)
            (assets / 'probes.json').write_text(json.dumps({'duplicate': root.name}),
                                                encoding='utf-8')
        self.cli(script, 'duplicate', code=2)

    def test_release_arguments(self):
        # A real audit without evidence must run but never produce a release pass.
        for file in ('review.json', '-review.json'):
            (self.cwd / file).write_text('{}', encoding='utf-8')
        photo = shutil.copytree(PHOTO, self.cwd / '摄影')
        human = shutil.copytree(HUMAN, self.cwd / '人物')
        for folder in (SHARED, photo / 'scripts', human / 'scripts'):
            script = folder / 'release_suite.py'
            with self.subTest(folder=folder):
                help_text = self.cli(script, '--help')
                for name in ('manifest', 'photo_root', 'human_root'):
                    self.assertIn(name, help_text)
                normal = json.loads(self.cli(script, 'review.json', photo, human))
                self.assertFalse(normal['ready'])
                self.assertEqual(normal['required'], 17)
                self.assertEqual(normal['passed'], {})
                self.assertFalse(normal['video_verified'])
                self.assertFalse(normal['formal_user_acceptance'])
                self.assertEqual(json.loads(self.cli(script, '--', '-review.json', photo, human)),
                                 normal)
                self.cli(script, '--self-test', code=2)

    def test_missing_audit_inputs(self):
        (self.cwd / 'review.json').write_text('{}', encoding='utf-8')
        (self.cwd / 'partial.json').write_text('{', encoding='utf-8')
        for root in (PHOTO, HUMAN):
            with tempfile.TemporaryDirectory() as folder:
                installed = shutil.copytree(root, Path(folder) / root.name)
                script = installed / 'scripts/release_suite.py'
                self.cli(script, 'review.json', installed.parent / PHOTO.name,
                         installed.parent / HUMAN.name, code=2)
        for file in ('missing.json', 'partial.json'):
            self.cli(SHARED / 'release_suite.py', file, PHOTO, HUMAN, code=2)
