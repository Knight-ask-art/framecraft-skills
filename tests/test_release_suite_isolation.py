"""Release audit isolation with real skill gates and synthetic local imports."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'shared/release_suite.py'
SPEC = importlib.util.spec_from_file_location('release_suite_isolation', SCRIPT)
SUITE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SUITE)


class ReleaseSuiteIsolation(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def make_gate(self, label):
        root = self.root / label
        scripts = root / 'scripts'
        scripts.mkdir(parents=True)
        (scripts / 'media_check.py').write_text(f'LABEL = {label!r}\n', encoding='utf-8')
        package = scripts / 'local_pack'
        package.mkdir()
        (package / '__init__.py').write_text('', encoding='utf-8')
        (package / 'child.py').write_text(f'LABEL = {label!r}\n', encoding='utf-8')
        (scripts / 'gate.py').write_text(
            'from media_check import LABEL\n'
            'def lazy():\n'
            '    from local_pack.child import LABEL as nested\n'
            '    import media_check\n'
            '    return LABEL, media_check.LABEL, nested\n', encoding='utf-8')
        return root

    def test_import_does_not_reconfigure_caller_streams(self):
        stdout, stderr = Mock(), Mock()
        with patch.object(sys, 'stdout', stdout), patch.object(sys, 'stderr', stderr):
            for script in (SCRIPT, *(ROOT / 'skills' / name / 'scripts/release_suite.py'
                                     for name in ('realistic-photography', 'realistic-human-skin'))):
                spec = importlib.util.spec_from_file_location('stream_test', script)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
        stdout.reconfigure.assert_not_called()
        stderr.reconfigure.assert_not_called()

    def test_separate_gate_imports_restore_caller_modules(self):
        first, second = self.make_gate('photo'), self.make_gate('human')
        sentinel = {name: types.ModuleType(name) for name in
                    ('media_check', 'local_pack', 'local_pack.child', 'gate', 'unrelated')}
        path = list(sys.path)
        with patch.dict(sys.modules, sentinel):
            for label, root in [('photo', first), ('human', second), ('photo', first)]:
                with SUITE.load_gate(root, 'gate.py') as gate:
                    self.assertEqual(gate.lazy(), (label, label, label))
                    self.assertIs(sys.modules['unrelated'], sentinel['unrelated'])
                    self.assertIs(sys.modules['gate'], gate)
                for name, module in sentinel.items():
                    self.assertIs(sys.modules[name], module)
                self.assertEqual(sys.path, path)

    def test_import_and_call_failure_restore_cache(self):
        root = self.make_gate('failure')
        gate = root / 'scripts/gate.py'
        gate.write_text('import media_check\nraise RuntimeError("cannot load")\n', encoding='utf-8')
        marker = types.ModuleType('media_check')
        expected_path = list(sys.path)
        with patch.dict(sys.modules, {'media_check': marker}):
            with self.assertRaisesRegex(RuntimeError, 'cannot load'):
                with SUITE.load_gate(root, 'gate.py'):
                    self.fail('failed gate yielded')
            self.assertIs(sys.modules['media_check'], marker)
            gate.write_text('import media_check\ndef call(): raise RuntimeError("call failed")\n',
                            encoding='utf-8')
            with self.assertRaisesRegex(RuntimeError, 'call failed'):
                with SUITE.load_gate(root, 'gate.py') as module:
                    module.call()
            self.assertIs(sys.modules['media_check'], marker)
            self.assertEqual(sys.path, expected_path)

    def test_missing_spec_or_loader_is_import_error(self):
        root = self.make_gate('invalid')
        marker = types.ModuleType('media_check')
        expected_path = list(sys.path)
        for spec in (None, importlib.util.spec_from_loader('gate', loader=None)):
            with self.subTest(spec=spec), patch.dict(sys.modules, {'media_check': marker}), \
                 patch.object(SUITE.importlib.util, 'spec_from_file_location', return_value=spec):
                with self.assertRaisesRegex(ImportError, 'cannot load gate'):
                    with SUITE.load_gate(root, 'gate.py'):
                        self.fail('invalid spec yielded')
                self.assertIs(sys.modules['media_check'], marker)
                self.assertEqual(sys.path, expected_path)

    def test_real_gates_bind_own_media_check(self):
        for name, filename in [('realistic-photography', 'regression_gate.py'),
                               ('realistic-human-skin', 'human_gate.py')]:
            root = ROOT / 'skills' / name
            with self.subTest(name=name), SUITE.load_gate(root, filename) as gate:
                actual = Path(gate.inspect_image.__globals__['__file__']).resolve()
                self.assertEqual(actual, root / 'scripts/media_check.py')

    def test_symlinks_rejected_before_hashing(self):
        target = self.root / 'source.txt'
        target.write_text('evidence', encoding='utf-8')
        directory = self.root / 'folder'
        directory.mkdir()
        for name, dest, is_directory in [
            ('file', target, False), ('folder-link', directory, True),
            ('dangling', self.root / 'missing.txt', False),
            ('dangling-dir', self.root / 'missing-dir', True)
        ]:
            with self.subTest(name=name):
                link = self.root / name
                try:
                    link.symlink_to(dest, target_is_directory=is_directory)
                except OSError as exc:
                    self.skipTest('symlink unavailable: ' + str(exc))
                try:
                    with self.assertRaisesRegex(ValueError, 'unexpected symlink'):
                        SUITE.tree_hash(self.root)
                finally:
                    link.unlink()

    def test_cli_broken_link_fails_without_executing_gate(self):
        photo, human = self.make_gate('photo'), self.make_gate('human')
        marker = self.root / 'executed'
        (photo / 'scripts/regression_gate.py').write_text(
            f'from pathlib import Path\nPath({str(marker)!r}).touch()\n', encoding='utf-8')
        link = human / 'broken'
        try:
            link.symlink_to(human / 'missing')
        except OSError as exc:
            self.skipTest('symlink unavailable: ' + str(exc))
        manifest = self.root / 'manifest.json'
        manifest.write_text(json.dumps({}), encoding='utf-8')
        proc = subprocess.run([sys.executable, str(SCRIPT), str(manifest), str(photo), str(human)],
                              capture_output=True, encoding='utf-8')
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn('unexpected symlink', proc.stderr)
        self.assertNotIn('Traceback', proc.stderr)
        self.assertFalse(marker.exists())
