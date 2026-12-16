"""Public CLI acceptance of distinct, authored production decision checkpoints."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/lighting-design/scripts/knowledge_base.py'
CASES = (
    ('采访的窗外过曝了，脸得清楚', 'photo', 'backlit-window', 'capture', ('camera',),
     ('reference-frame', 'capture-latitude', 'priority-region'), '一次只改一个变量', 'geometry'),
    ('商铺彩墙反色太明显', 'photo', 'bounce-color-cast', 'capture', ('light_field',),
     ('reference-frame', 'bounce-path', 'neutral-control'), '反弹路径', 'intrinsic_color'),
    ('led flicker on stage during a take', 'video', 'practical-flicker', 'capture', ('camera',),
     ('motion-clip', 'capture-settings', 'source-cycle'), '不提供固定快门', 'light_field'),
    ('两台相机的Log混在一起怎么组接', 'video', 'camera-input-normalization', 'grade', ('color',),
     ('input-encodings', 'view-transform', 'common-target'), '不改母片', 'light_field'),
    ('下午补拍的影子跟上午镜头不同', 'video', 'daylight-continuity',
     'capture', ('light_field', 'camera', 'shadow_geometry'),
     ('lighting-log', 'sequence-clip', 'story-intent'), '相对光向', 'identity'),
    ('深肤色压黑，脸颊已经糊成一块了', 'photo', 'lowkey-skin', 'grade', ('value',),
     ('skin-anchor', 'local-detail', 'view-transform'), '局部明度', 'intrinsic_color'),
    ('远看白瓷没层次，和布景连起来', 'photo', 'highkey-ceramic', 'capture', ('camera',),
     ('reference-frame', 'capture-latitude', 'finish-reference'), '高光都压成灰', 'material'),
    ('Costume has a moiré pattern on the front', 'video', 'pattern-moire',
     'capture', ('camera', 'framing'),
     ('pattern-crop', 'resolution-check', 'angle-distance-test'), '真实纹路', 'material'),
    ('舞台蓝灯剪切，只在几个镜头发生', 'video', 'stage-led-saturation', 'grade', ('color',),
     ('source-channels', 'view-transform', 'cue-intent'), '彩度映射', 'intrinsic_color'),
    ('Can we convert HDR to SDR for a web edit?', 'video', 'hdr-sdr-trim', 'output', ('output',),
     ('hdr-encoding', 'sdr-target', 'sample-clips'), '独立 SDR 分支', 'medium'),
    ('做封面之前要印刷软打样', 'other', 'print-proof', 'output', ('output',),
     ('print-condition', 'source-profile', 'color-priority'), '输出副本', 'intrinsic_color'),
    ('角色换场色板全跑掉，人物不是同一套颜色', 'illustration',
     'animation-look-continuity', 'art', ('color',),
     ('character-model', 'scene-palette', 'cut-pair'), '场次变体', 'identity'),
)


class ProductionDiagnostics(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name)

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, '-B', str(SCRIPT), *args], cwd=self.cwd,
                                capture_output=True, encoding='utf-8', text=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        return result

    @staticmethod
    def opts(items, option):
        return [part for x in items for part in (option, x)]

    def run_case(self, case, *opts):
        query, medium, *_ = case
        data = json.loads(self.cli('diagnose', query, '--medium', medium, *opts).stdout)
        self.assertFalse(data['executed'])
        self.assertEqual(data['visual_validation'], 'not_performed')
        return data

    def test_scenarios_require_specific_evidence_before_suggesting(self):
        for case in CASES:
            query, _, workflow, scope, changes, checks, key, preserve = case
            with self.subTest(workflow=workflow):
                partial_opts = ('--scope', scope, *self.opts(changes,'--allow'),
                                *self.opts(checks[:-1], '--evidence'))
                held = self.run_case(case, *partial_opts)
                self.assertEqual(held['workflow'], workflow)
                self.assertEqual(held['status'], 'needs_evidence')
                self.assertEqual(list(held['missing_evidence']), [checks[-1]])
                self.assertIsNone(held['proposed_change'])
                self.assertIn(preserve, held['protected'])
                self.assertTrue(held['acceptance'] and held['fallback'])
                self.assertTrue(all(s['url'].startswith('https://') for s in held['sources']))
                adverse = self.run_case(case, *partial_opts, '--hold', checks[-1])
                self.assertEqual(adverse['status'], 'needs_evidence')
                self.assertEqual(adverse['missing_evidence'], {})
                self.assertEqual(list(adverse['held_evidence']), [checks[-1]])
                self.assertIsNone(adverse['proposed_change'])
                candidate = self.run_case(case, *partial_opts, '--evidence', checks[-1])
                self.assertEqual(candidate['status'], 'candidate_checklist')
                self.assertEqual(candidate['missing_evidence'], {})
                self.assertIn(key, candidate['proposed_change'])

    def test_explicit_protection_and_scope_cannot_be_bypassed(self):
        case = CASES[1]
        options = self.opts(case[5], '--evidence')
        locked = self.run_case(case, '--scope', 'capture', '--allow', 'light_field',
                               '--protect', 'light_field', *options)
        self.assertEqual(locked['blocked_changes'], ['light_field'])
        self.assertEqual(locked['status'], 'blocked_scope')
        self.assertIsNone(locked['proposed_change'])
        wrong = self.run_case(case, '--scope', 'grade', '--allow', 'light_field', *options)
        self.assertEqual(wrong['status'], 'blocked_scope')
        self.assertIsNone(wrong['proposed_change'])

    def test_negation_and_only_grade_cannot_authorize_camera(self):
        generic = CASES[2]
        opts = ('--scope','capture','--allow','camera',*self.opts(generic[5], '--evidence'))
        for query in ('灯光频闪，不要改快门', '灯光频闪，别动相机', '灯光频闪，只调色',
                      'led flicker, grade only'):
            with self.subTest(query=query):
                result = self.run_case((query, *generic[1:]), *opts)
                self.assertEqual(result['status'], 'blocked_scope')
                self.assertIsNone(result['proposed_change'])
        excluded = self.run_case(('不要灯光频闪，只检查别的', *generic[1:]))
        self.assertEqual(excluded['status'], 'no_candidate')
        self.assertIsNone(excluded['proposed_change'])

    def test_locked_field_does_not_stop_an_independent_allowed_grade(self):
        case = CASES[5]
        query = '不要重照明，深肤色压黑了，只调色'
        result = self.run_case((query, *case[1:]), '--scope','grade','--allow','value',
                               *self.opts(case[5], '--evidence'))
        self.assertEqual(result['status'], 'candidate_checklist')
        self.assertIn('light_field', result['protected'])
        self.assertIn('shadow_geometry', result['protected'])
        self.assertIn('局部明度', result['proposed_change'])

    def test_ambiguity_no_hits_wrong_medium_and_partial_permission(self):
        query = ('镜头有条纹彩带', 'video')
        ambiguous = self.run_case(query)
        self.assertEqual(ambiguous['status'], 'needs_context')
        self.assertEqual({x['id'] for x in ambiguous['candidates']},
                         {'pattern-moire', 'practical-flicker'})
        self.assertIsNone(ambiguous['proposed_change'])
        for unknown in ('帮我做得好看一点', 'skin copy not cameratexturemoired'):
            self.assertEqual(self.run_case((unknown,'photo'))['status'], 'no_candidate')
        wrong_medium = self.run_case(('角色换场色板', 'photo'))
        self.assertEqual(wrong_medium['status'], 'no_candidate')
        self.assertEqual(wrong_medium['context_excluded'], ['animation-look-continuity'])
        moire = CASES[7]
        limited = self.run_case(moire,'--scope','capture','--allow','camera',
                                *self.opts(moire[5], '--evidence'))
        self.assertEqual(limited['unauthorized_changes'], ['framing'])
        self.assertEqual(limited['status'], 'blocked_scope')
        self.assertIsNone(limited['proposed_change'])

    def test_natural_combinations_are_not_whole_sentence_aliases(self):
        samples = [
            ('两台相机混录的S-Log3和Log C4，一台暗一台偏灰，怎样合到一条线上？',
             'video', 'camera-input-normalization'),
            ('同一母版要交平台的 HDR 和网站的 SDR，那两份如何复核？',
             'video', 'hdr-sdr-trim'),
            ('计划把 HDR 转 SDR 做一份审片版', 'video', 'hdr-sdr-trim'),
            ('动画角色白天配色已经定了，转夜景时衣服的颜色跳了',
             'illustration', 'animation-look-continuity'),
            ('在白色背景前，白色瓷杯的轮廓不见，手边只有普通相机',
             'photo', 'highkey-ceramic'),
            ('LED 频闪和屏幕有条带', 'video', 'practical-flicker'),
            ('排查舞台灯过饱和', 'video', 'stage-led-saturation'),
        ]
        for query, medium, workflow in samples:
            with self.subTest(workflow=workflow):
                result = self.run_case((query, medium))
                self.assertEqual(result['status'], 'needs_evidence')
                self.assertEqual(result['workflow'], workflow)
                self.assertIsNone(result['proposed_change'])
        for query in ('舞台表演', 'HDR 片段很好看', '两台相机要放哪里',
                      '白色陶瓷作为日景道具'):
            with self.subTest(control=query):
                self.assertEqual(self.run_case((query, 'video'))['status'], 'no_candidate')

    def test_inspection_request_outweighs_conflicting_capture_flags(self):
        case = CASES[0]
        for query in ('只是看一下窗逆光，不改曝光', '窗外过曝，不动相机',
                      '严禁更改相机设置，检查窗逆光'):
            with self.subTest(query=query):
                result = self.run_case((query, *case[1:]), '--scope', 'capture',
                                       '--allow', 'camera', *self.opts(case[5], '--evidence'))
                self.assertEqual(result['status'], 'blocked_scope')
                self.assertIsNone(result['proposed_change'])

    def test_external_source_untouched_and_inspection_cannot_apply_change(self):
        fixture = self.cwd / '保留母版.fixture'
        fixture.write_bytes(b'FRAMECRAFT synthetic source fixture')
        prior = hashlib.sha256(fixture.read_bytes()).hexdigest()
        case = CASES[9]
        out = self.run_case(case, *self.opts(case[5], '--evidence'), '--allow', 'output')
        self.assertEqual(out['status'], 'review_only')
        self.assertIsNone(out['proposed_change'])
        allowed = self.run_case(case, '--scope', 'output', *self.opts(case[5], '--evidence'),
                                '--allow', 'output')
        self.assertEqual(allowed['status'], 'candidate_checklist')
        self.assertEqual(hashlib.sha256(fixture.read_bytes()).hexdigest(), prior)
        self.assertEqual(list(self.cwd.iterdir()), [fixture])
        err = self.cli('diagnose', case[0], '--evidence', str(fixture), code=1)
        self.assertIn('E_UNKNOWN_PRODUCTION_EVIDENCE', err.stderr)
        self.assertEqual(err.stdout, '')
        err = self.cli('diagnose', case[0], '--evidence', 'hdr-encoding',
                       '--hold', 'hdr-encoding', code=1)
        self.assertIn('E_CONTRADICTORY_PRODUCTION_EVIDENCE', err.stderr)
