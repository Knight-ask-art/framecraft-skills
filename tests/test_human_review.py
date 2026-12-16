"""Ordinary still-review CLI, using synthetic colour tiles, not acceptance evidence."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


GATE = Path(__file__).resolve().parents[1] / 'skills/realistic-human-skin/scripts/human_gate.py'
STATIC = ('physical_state', 'regional_texture', 'restrained_imperfections', 'highlight_distribution')


def observations(skin=('S1', 'S2', 'S3', 'S4')):
    keys = ('identity', 'anatomy', 'expression', *skin, 'environment', 'lighting', 'capture_style', 'overall')
    return {k: dict(state='improved' if k == 'lighting' else 'same', evidence='fixture') for k in keys}


class HumanReview(unittest.TestCase):
    def tile(self, key, color):
        p = self.folder / (key + '.png')
        Image.new('RGB', (8, 8), color).save(p)
        return dict(id=key, path=p.name, observation='fixture',
                    sha256=hashlib.sha256(p.read_bytes()).hexdigest())

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)
        self.folder = self.cwd / '人物复核'
        self.folder.mkdir()
        self.record = dict(
            case_id='H06', user_feedback='pending', autonomous_test=False,
            media_evidence={key: self.tile(key, color) for key, color in
                            [('original', 'red'), ('baseline', 'red'),
                             ('identity_anchor', 'green'), ('candidate', 'blue')]},
            gates={f'H{i}': dict(state='not_applicable' if i == 6 else 'pass', evidence='fixture')
                   for i in range(9)},
            comparisons=observations(), style_preservation_evidence='fixture',
            identity_continuity_evidence='fixture',
            execution=dict(tool='fixture', track='reference_generate', capability='B',
                           source_id='identity_anchor', binding_evidence='fixture',
                           postprocessed=False, output_evidence='fixture'))

    def cli(self, *args, code=0):
        p = subprocess.run([sys.executable, '-B', str(GATE), *args], cwd=self.cwd,
                           capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        self.assertNotIn('Traceback', p.stderr)
        if code:
            self.assertFalse(p.stdout)
            self.assertIn('usage:', p.stderr)
        else:
            return json.loads(p.stdout)

    def check(self, expected, encoding='utf-8'):
        path = self.folder / '记录.json'
        path.write_text(json.dumps(self.record, ensure_ascii=False), encoding=encoding)
        result = self.cli(path)
        self.assertEqual(result['status'], expected, result)
        self.assertIs(result['video_pass'], False)
        self.assertIs(result['technical_still_pass'], expected in ('candidate', 'promote'))
        self.assertIs(result['user_accepted'], expected == 'promote')
        self.assertIs(result['update_baseline'], expected == 'promote')
        return result

    def test_current_and_historical_sets_are_complete_alternatives(self):
        self.check('candidate')
        self.record['comparisons'] = observations(STATIC)
        self.check('candidate')
        self.record['user_feedback'] = 'accepted'
        self.check('promote')
        self.record['comparisons']['S1'] = dict(state='same', evidence='fixture')
        self.check('hold')  # duplicate alias
        del self.record['comparisons']['physical_state']
        self.check('hold')  # mixed set
        del self.record['comparisons']['S1']
        self.check('hold')  # missing
        self.record['comparisons'] = observations(STATIC)
        del self.record['style_preservation_evidence']
        self.check('hold')

    def test_evidenced_regression_beats_unknown_independent_of_order(self):
        self.record['user_feedback'] = 'accepted'
        c = self.record['comparisons']
        c['identity']['state'] = 'unknown'
        self.check('hold')
        c['overall']['state'] = 'regressed'
        forward = self.check('reject')
        self.assertIn('overall', forward['reason'])
        self.assertEqual(forward['unknown_comparisons'], ['comparisons.identity'])
        self.record['comparisons'] = dict(reversed(c.items()))
        self.assertEqual(self.check('reject'), forward)
        c['overall']['evidence'] = '  '
        self.check('hold')  # a bare label is not an observation

    def test_unknown_gate_cannot_hide_observed_loss(self):
        self.record['gates']['H2']['state'] = 'unknown'
        self.check('hold')
        self.record['comparisons']['overall']['state'] = 'regressed'
        self.assertEqual(self.check('reject')['unknown_gates'], ['H2'])

    def test_different_original_requires_its_own_comparison(self):
        r = self.record
        r['media_evidence']['baseline'] = self.tile('baseline', 'yellow')
        self.check('hold')
        r['comparisons']['overall']['state'] = 'regressed'
        self.check('reject')
        r['comparisons']['overall']['state'] = 'same'
        r['original_comparisons'] = observations(STATIC)
        self.check('candidate')
        r['comparisons']['identity']['state'] = 'unknown'
        self.check('hold')
        r['original_comparisons']['regional_texture']['state'] = 'regressed'
        result = self.check('reject')
        self.assertIn('original_comparisons', result['reason'])
        self.assertIn('regional_texture', result['reason'])
        self.assertEqual(result['unknown_comparisons'], ['comparisons.identity'])
        r['original_comparisons']['regional_texture']['state'] = 'unknown'
        r['comparisons']['identity']['state'] = 'regressed'
        self.check('reject')
        r['comparisons']['identity']['state'] = 'same'
        self.check('hold')

    def test_identical_original_does_not_erase_explicit_record(self):
        self.check('candidate')
        self.record['user_feedback'] = 'accepted'
        self.record['original_comparisons'] = observations()
        self.record['original_comparisons']['identity']['state'] = 'regressed'
        self.check('reject')
        self.record['original_comparisons']['identity']['state'] = 'unknown'
        self.check('hold')
        self.record['original_comparisons'] = None
        self.check('hold')

    def test_no_gain_does_not_hide_missing_original(self):
        self.record['comparisons']['lighting']['state'] = 'same'
        self.check('keep_baseline')
        (self.folder / 'original.png').unlink()
        self.check('hold')

    def local_skin_edit(self, dimensions=STATIC):
        r = self.record
        media = r['media_evidence']
        media['baseline'] = self.tile('baseline', 'yellow')
        media['edit_source'] = dict(self.tile('edit_source', 'purple'),
                                    identity_anchor_id=media['identity_anchor']['id'])
        r.update(case_id='H08', user_feedback='accepted', comparisons=observations(dimensions),
                 original_comparisons=observations(STATIC),
                 real_references=[dict(url='https://example.invalid/fixture', viewed=True,
                                       scope='fixture', observation='fixture', limitations='fixture')])
        r['original_comparisons']['highlight_distribution']['state'] = 'improved'
        r['execution'].update(track='strict_edit', capability='A', source_id='edit_source',
                              edit_scope_evidence='fixture: local skin only')
        return r

    def test_h08_lighting_gain_and_better_skin_than_original_do_not_beat_baseline(self):
        r = self.local_skin_edit()
        files = {p: p.read_bytes() for p in self.folder.glob('*.png')}
        self.assertIn('H08', self.check('keep_baseline')['reason'])
        r['user_feedback'] = 'pending'
        self.check('keep_baseline')
        for dimension in STATIC:
            with self.subTest(dimension=dimension):
                r['comparisons'][dimension]['state'] = 'improved'
                self.check('candidate')
                r['comparisons'][dimension]['state'] = 'same'
        self.assertEqual(files, {p: p.read_bytes() for p in self.folder.glob('*.png')})
        r['media_evidence']['edit_source']['sha256'] = '0' * 64
        self.check('hold')

    def test_h08_exact_skin_target_not_interchangeable_with_other_gains(self):
        r = self.local_skin_edit()
        r['comparisons']['regional_texture']['state'] = 'improved'
        r['target_dimension'] = 'highlight_distribution'
        self.check('keep_baseline')
        r['comparisons']['highlight_distribution']['state'] = 'improved'
        self.check('promote')
        for invalid in ('overall', 'lighting', 'S1', 'unknown', None, []):
            with self.subTest(target=invalid):
                r['target_dimension'] = invalid
                self.check('hold')
        r['target_dimension'] = 'highlight_distribution'
        r['comparisons']['highlight_distribution']['state'] = 'unknown'
        self.check('hold')
        r['original_comparisons']['identity']['state'] = 'regressed'
        self.check('reject')

    def test_h08_historical_skin_set_and_binding_still_apply(self):
        r = self.local_skin_edit(('S1', 'S2', 'S3', 'S4'))
        self.check('keep_baseline')
        r['comparisons']['S2']['state'] = 'improved'
        self.check('promote')
        r['target_dimension'] = 'S2'
        self.check('promote')
        r['execution']['source_id'] = 'baseline'
        self.check('hold')

    def test_still_only_bound_reference_and_explicit_rejection(self):
        self.record['comparisons'] = observations(STATIC)
        initial = deepcopy(self.record)
        self.record['case_id'] = 'H09'
        self.check('hold')
        self.record = initial
        self.record['execution']['source_id'] = 'baseline'
        self.check('hold')
        self.record['user_feedback'] = 'rejected'
        self.check('reject')

    def test_bom_and_nonrecords(self):
        self.check('candidate', encoding='utf-8-sig')
        for record in (None, [], dict(self.record, case_id=[]), dict(self.record, comparisons=None)):
            with self.subTest(record=type(record).__name__):
                self.record = record
                self.check('hold')

    def test_unreadable_json_and_option_terminator(self):
        self.cli('absent.json', code=2)
        path = self.cwd / '-record.json'
        path.write_bytes(b'{')
        self.cli('--', path.name, code=2)
        path.write_text(json.dumps(self.record), encoding='utf-8')
        # An existing record outside its evidence directory must not pass.
        self.assertEqual(self.cli('--', path.name)['status'], 'hold')
