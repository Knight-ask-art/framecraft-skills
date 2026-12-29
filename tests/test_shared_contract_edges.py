"""Regression checks for shared helpers and their standalone entry points."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    spec = importlib.util.spec_from_file_location('edge_' + path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class SharedContractEdges(unittest.TestCase):
    def test_import_has_no_stream_side_effects(self):
        for module in ('compose_contract', 'media_check', 'handoff_contract', 'select_probe'):
            for path in [ROOT / 'shared' / (module + '.py'),
                         *(ROOT / 'skills').glob('*/scripts/' + module + '.py')]:
                with self.subTest(path=path):
                    out, err = mock.Mock(), mock.Mock()
                    with mock.patch.object(sys, 'stdout', out), mock.patch.object(sys, 'stderr', err):
                        load(path)
                    out.reconfigure.assert_not_called()
                    err.reconfigure.assert_not_called()

    def test_compose_cli_separator_and_light_id_whitespace(self):
        record = {
            'claims': [
                {'field': 'environment', 'role': 'photography', 'value': 'window'},
                {'field': 'light_ledger', 'role': 'lighting',
                 'value': [{'id': 'window'}, {'id': 'window \t'}]},
                {'field': 'style_intent', 'role': 'user', 'value': {'medium': 'photo'}},
            ],
            'execution': {'track': 'prompt_only', 'capability': 'D'},
        }
        script = ROOT / 'skills/realistic-photography/scripts/compose_contract.py'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / '-record.json'
            path.write_text(json.dumps(record), encoding='utf-8')
            run = subprocess.run([sys.executable, str(script), '--', path.name], cwd=tmp,
                                 capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(run.returncode, 0, run.stderr)
            result = json.loads(run.stdout)
            self.assertIn('duplicate light source IDs', result['errors'])

    def test_media_digest_case_and_format(self):
        mod = load(ROOT / 'shared/media_check.py')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'image.png'
            Image.new('RGB', (2, 2)).save(path)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            item = {'path': path.name, 'sha256': digest}
            self.assertEqual(mod.inspect_image(tmp, item), mod.inspect_image(
                tmp, dict(item, sha256=digest.upper())))
            for invalid in ('x' * 64, digest + ' ', digest[:-1], True):
                with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, 'invalid evidence hash'):
                    mod.inspect_image(tmp, dict(item, sha256=invalid))
            with self.assertRaisesRegex(ValueError, 'evidence hash mismatch'):
                mod.inspect_image(tmp, dict(item, sha256='0' * 64))

    def test_duplicate_probe_whitespace_in_self_test(self):
        mod = load(ROOT / 'shared/select_probe.py')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'probes.json'
            path.write_text(json.dumps({'a': 'prompt', 'b': 'prompt '}), encoding='utf-8')
            with mock.patch.object(mod, 'CATALOGS', (path,)):
                self.assertEqual(mod.select('a'), mod.select('b'))
                with self.assertRaises(AssertionError):
                    mod.Tests('test_independent_case').test_independent_case()

    def test_visual_image_must_decode_and_stay_within_pixel_limit(self):
        mod = load(ROOT / 'shared/handoff_contract.py')
        with tempfile.TemporaryDirectory() as tmp:
            good, bad = Path(tmp) / 'good.jpg', Path(tmp) / 'bad.jpg'
            Image.new('RGB', (64, 64), 'red').save(good)
            bad.write_bytes(good.read_bytes()[:-20])
            with Image.open(bad) as im:
                im.verify()  # A superficially valid JPEG with missing scan data.
            mod.verify_visual_image(good, 'E_OUTPUT_IMAGE_UNVERIFIABLE')
            with self.assertRaisesRegex(ValueError, 'E_OUTPUT_IMAGE_UNVERIFIABLE'):
                mod.verify_visual_image(bad, 'E_OUTPUT_IMAGE_UNVERIFIABLE')
            fake = mock.MagicMock()
            fake.__enter__.return_value = fake
            fake.width, fake.height = 8001, 5000
            with mock.patch('PIL.Image.open', return_value=fake):
                with self.assertRaisesRegex(ValueError, 'unsupported image size'):
                    mod.verify_visual_image(good, 'E_BASELINE_IMAGE_UNVERIFIABLE')
            fake.verify.assert_not_called()
            fake.load.assert_not_called()

    def test_handoff_visual_cli_rejects_truncated_output_and_baseline(self):
        script = ROOT / 'skills/lighting-design/scripts/handoff_contract.py'
        mod = load(script)
        examples = script.parents[1] / 'assets/handoff-v2/examples'
        design, offer, compile_record, execution = [
            mod.read(examples / (name + '.json'))
            for name in ('handoff', 'capability', 'compile', 'not-submitted')
        ]
        compile_record['semantic_review'].update(status='accepted', reviewer='synthetic-fixture')
        compile_record = mod.seal(compile_record, 'record_id')
        execution.update(compile_id=compile_record['record_id'], status='returned',
                         authorization='user_authorized')
        def checks(ids):
            return [{'id': id_, 'status': 'not_assessable', 'evidence': 'synthetic fixture'}
                    for id_ in ids]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            good, bad = folder / 'good.jpg', folder / 'bad.jpg'
            Image.new('RGB', (64, 64), 'red').save(good)
            bad.write_bytes(good.read_bytes()[:-20])
            for output, baseline, error in (
                (good, good, None),
                (bad, good, 'E_OUTPUT_IMAGE_UNVERIFIABLE'),
                (good, bad, 'E_BASELINE_IMAGE_UNVERIFIABLE'),
            ):
                with self.subTest(output=output.name, baseline=baseline.name):
                    receipt = mod.seal(dict(execution, output_asset_id=mod.sha(output.read_bytes())), 'record_id')
                    review = mod.seal({
                        'protocol': mod.RECORD, 'kind': 'visual', 'handoff_id': design['handoff_id'],
                        'compiler_id': compile_record['compiler_id'], 'execution_id': receipt['record_id'],
                        'output_asset_id': receipt['output_asset_id'], 'reviewer': 'synthetic-fixture',
                        'relations': checks(r['id'] for r in design['relations']),
                        'protections': checks('lock:' + r['target'] for r in design['scope']['protected']),
                        'baseline': {'asset_id': mod.sha(baseline.read_bytes()), 'comparison': 'not_assessable',
                                     'evidence': 'synthetic fixture'},
                        'user_acceptance': 'not_recorded', 'note': 'synthetic fixture; no model call',
                    }, 'record_id')
                    files = []
                    for i, data in enumerate((design, offer, compile_record, receipt, review)):
                        path = folder / (str(i) + '.json')
                        path.write_text(json.dumps(data), encoding='utf-8')
                        files.append(str(path))
                    run = subprocess.run([sys.executable, str(script), 'check-visual', *files,
                                         '--text', str(examples / 'compiled.txt'),
                                         '--output', str(output), '--baseline', str(baseline)],
                                         capture_output=True, text=True, encoding='utf-8')
                    self.assertEqual(run.returncode, 2 if error else 0, run.stdout + run.stderr)
                    if error:
                        self.assertIn(error, run.stderr)
                    else:
                        result = json.loads(run.stdout)
                        self.assertTrue(result['output_bytes_verified'])
                        self.assertTrue(result['baseline_bytes_verified'])
                        self.assertFalse(result['automatic_promotion'])
