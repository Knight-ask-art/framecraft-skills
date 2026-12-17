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
    ('修表台的冷日光要留，暖台灯只照工作垫，故意保留两种光色。保持曝光，只调色，怎样检查暖光是否漫到窗边？',
     'photo', 'daylight-practical-spill', 'grade', ('color',),
     ('pool-intent', 'source-footprints', 'spill-comparison'), '已确认越界', 'camera'),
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

    def test_source_shadow_loss_outweighs_a_stale_local_detail_label(self):
        case = next(c for c in CASES if c[2] == 'lowkey-skin')
        evidence = self.opts(case[5], '--evidence')
        grade = ('--scope', 'grade', '--allow', 'value')
        for report in ('原片脸颊暗部细节已经完全丢失', '源素材的眼窝已经一片死黑',
                       '原片暗部层次全丢了', '源片面颊阴影已经剪切成纯黑'):
            with self.subTest(report=report):
                query = ('低调深肤人像，' + report + '，只调色', 'photo')
                result = self.run_case(query, *grade, *evidence)
                self.assertEqual(result['status'], 'needs_evidence')
                self.assertIsNone(result['proposed_change'])
                self.assertEqual(result['missing_evidence'], {})
                self.assertEqual(list(result['held_evidence']), ['local-detail'])
                self.assertIn('原片', result['held_evidence']['local-detail'])
        query = ('低调深肤人像，原片脸颊暗部细节已经完全丢失', 'photo')
        partial = self.run_case(query, *grade, '--hold', 'skin-anchor')
        self.assertEqual(set(partial['held_evidence']), {'skin-anchor', 'local-detail'})
        self.assertEqual(list(partial['missing_evidence']), ['view-transform'])
        self.assertEqual(self.run_case(query, *grade, *evidence, '--protect', 'value')['status'],
                         'blocked_scope')
        for control in ('监看屏上脸颊暗部细节已经完全丢失，原片仍有层次',
                        '原片背景暗部细节已经完全丢失，面颊仍有细节',
                        '原片脸颊暗部细节并未丢失', '原片眼窝很暗但还有层次'):
            with self.subTest(control=control):
                out = self.run_case(('低调深肤人像，' + control, 'video'), *grade, *evidence)
                self.assertEqual(out['status'], 'candidate_checklist')
                self.assertIn('局部明度', out['proposed_change'])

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

    def test_moire_keeps_fixed_framing_but_not_just_centered_framing(self):
        case = next(c for c in CASES if c[2] == 'pattern-moire')
        permissions = ('--allow', 'framing', '--allow', 'camera')
        evidence = self.opts(case[5], '--evidence')
        capture = ('--scope', 'capture', *permissions, *evidence)
        fixed = '海报上两人正中对称，取景固定，服装有摩尔纹。'
        for query in (fixed, fixed + '可以调整取景。', '固定机位，衣服有摩尔纹', '保持原构图，服装有摩尔纹',
                      '裁切不变，服装有摩尔纹，但可以调整机位', 'Moiré on fabric, framing is fixed.'):
            with self.subTest(query=query):
                result = self.run_case((query, 'photo'), *capture)
                self.assertEqual(result['status'], 'blocked_scope')
                self.assertIn('framing', result['blocked_changes'])
                self.assertIsNone(result['proposed_change'])
                self.assertNotIn('试拍', result['checks']['angle-distance-test'])
        for query in ('服装有摩尔纹，机位已固定', '服装有摩尔纹，机位和取景都固定了',
                      '服装有摩尔纹，只诊断，不许动机位', '服装有摩尔纹，不许动机位',
                      '服装有摩尔纹，机位别动'):
            with self.subTest(query=query):
                result = self.run_case((query, 'photo'), *capture)
                self.assertEqual(result['status'], 'blocked_scope')
                self.assertIn('framing', result['blocked_changes'])
                self.assertIsNone(result['proposed_change'])
        camera = self.run_case(('相机固定，服装有摩尔纹', 'photo'), *capture)
        self.assertIn('camera', camera['blocked_changes'])
        self.assertIn('resolution-check', camera['checks'])
        self.assertIsNone(camera['proposed_change'])
        centered = fixed.replace('取景固定，', '')
        for query in (centered, '取景不固定，服装有摩尔纹',
                      '回放里仅看到服装有摩尔纹，允许调整角度。', '只看到了服装有摩尔纹，允许试拍。'):
            with self.subTest(query=query):
                result = self.run_case((query, 'photo'), *capture)
                self.assertEqual(result['status'], 'candidate_checklist')
                self.assertIn('试拍', result['proposed_change'])
        review = self.run_case((fixed, 'photo'), '--scope', 'inspect', *permissions, *evidence)
        self.assertEqual(review['status'], 'review_only')
        self.assertIn('framing', review['protected'])
        self.assertIsNone(review['proposed_change'])
        self.assertIn('源素材', review['checks']['resolution-check'])
        self.assertNotIn('试拍', review['checks']['angle-distance-test'])
        pending = self.run_case((fixed, 'photo'))
        self.assertEqual(pending['status'], 'needs_evidence')
        self.assertEqual(set(pending['missing_evidence']), set(case[5]))
        self.assertNotIn('试拍', pending['missing_evidence']['angle-distance-test'])
        self.assertIsNone(pending['proposed_change'])
        pending = self.run_case((centered, 'photo'), '--scope', 'capture', *permissions)
        self.assertEqual(pending['status'], 'needs_evidence')
        self.assertIsNone(pending['proposed_change'])
        flicker = next(c for c in CASES if c[2] == 'practical-flicker')
        shutter = self.run_case(('固定机位，灯光频闪', 'video'), '--scope', 'capture', '--allow', 'camera',
                                *self.opts(flicker[5], '--evidence'))
        self.assertEqual(shutter['status'], 'candidate_checklist')
        self.assertNotIn('camera', shutter['blocked_changes'])
        for query in ('回放里仅看到灯光频闪，允许调整拍摄时基。',
                      '回放里只看到了灯光频闪，允许调整拍摄时基。'):
            with self.subTest(query=query):
                shutter = self.run_case((query, 'video'), '--scope', 'capture', '--allow', 'camera',
                                        *self.opts(flicker[5], '--evidence'))
                self.assertEqual(shutter['status'], 'candidate_checklist')
                self.assertIn('短 A/B', shutter['proposed_change'])

    def test_moire_inspection_only_keeps_existing_comparisons_without_reshooting(self):
        case = next(c for c in CASES if c[2] == 'pattern-moire')
        capture = ('--scope', 'capture', '--allow', 'framing', '--allow', 'camera',
                   *self.opts(case[5], '--evidence'))
        for query in ('服装有摩尔纹，仅允许查看纹路', '服装有摩尔纹，只准验证',
                      '服装有摩尔纹，只诊断', '服装有摩尔纹，只看纹路',
                      '服装有摩尔纹，仅允许检查纹路'):
            with self.subTest(query=query):
                result = self.run_case((query, 'photo'), *capture)
                self.assertEqual(result['status'], 'blocked_scope')
                self.assertIn('light_field', result['protected'])
                self.assertNotIn('试拍', result['checks']['angle-distance-test'])
                self.assertIsNone(result['proposed_change'])
        held = self.run_case(case, '--hold', 'angle-distance-test')
        self.assertEqual(held['status'], 'needs_evidence')
        self.assertIn('已有', held['held_evidence']['angle-distance-test'])
        self.assertNotIn('试拍', held['held_evidence']['angle-distance-test'])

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

    def test_daylight_and_practical_spill_needs_each_zone_not_a_camera_adjustment(self):
        case = next(c for c in CASES if c[2] == 'daylight-practical-spill')
        options = ('--scope', 'grade', '--allow', 'color')
        complete = self.opts(case[5], '--evidence')
        for absent in case[5]:
            with self.subTest(absent=absent):
                known = self.opts([k for k in case[5] if k != absent], '--evidence')
                result = self.run_case(case, *options, *known)
                self.assertEqual(result['status'], 'needs_evidence')
                self.assertEqual(list(result['missing_evidence']), [absent])
                self.assertIsNone(result['proposed_change'])
        allowed = self.run_case(case, *options, *complete, '--allow', 'camera')
        self.assertEqual(allowed['status'], 'candidate_checklist')
        self.assertTrue({'camera', 'value', 'light_field', 'shadow_geometry', 'intrinsic_color'}
                        <= set(allowed['protected']))
        self.assertIn('light.relation.mixed-source-separation', allowed['related'])
        self.assertIn('同一材质', allowed['checks']['spill-comparison'])
        self.assertIn('交界', allowed['acceptance'])
        self.assertIn('不改曝光', allowed['proposed_change'])
        review = self.run_case(case, *complete)
        self.assertEqual(review['status'], 'review_only')
        self.assertIsNone(review['proposed_change'])
        for constraint in ('不调色', '只检查', '只改相机', '不改曝光和颜色', '保持曝光和颜色'):
            with self.subTest(constraint=constraint):
                query = '冷窗光和暖台灯交界串色，' + constraint
                out = self.run_case((query, 'photo'), *options, *complete)
                self.assertEqual(out['status'], 'blocked_scope')
                self.assertIsNone(out['proposed_change'])
        for flags in (('--scope', 'capture', '--allow', 'camera'),
                      ('--scope', 'grade', '--allow', 'camera'), (*options, '--protect', 'color')):
            with self.subTest(flags=flags):
                out = self.run_case(case, *flags, *complete)
                self.assertEqual(out['status'], 'blocked_scope')
                self.assertIsNone(out['proposed_change'])

    def test_light_pool_does_not_infer_daylight_or_erase_a_real_second_symptom(self):
        for query in ('餐桌上方的暖吊灯和冷窗光交界有点脏，曝光不变',
                      'Cool daylight by the window and a warm desk lamp: check color spill. Keep exposure.'):
            with self.subTest(query=query):
                result = self.run_case((query, 'video'))
                self.assertEqual(result.get('workflow'), 'daylight-practical-spill')
                self.assertEqual(result['status'], 'needs_evidence')
        for query in ('日光灯与台灯交界串色', '冷窗光下没有暖台灯，只看偏色',
                      '冷日光下的墙面串色', '暖台灯只照书页', '窗光和台灯都挺好'):
            with self.subTest(control=query):
                self.assertNotIn('daylight-practical-spill',
                                 [r['id'] for r in self.run_case((query, 'photo'))['candidates']])
        both = self.run_case(('窗外过曝，冷窗光和暖台灯的交界还在串色', 'photo'))
        self.assertEqual(both['status'], 'needs_context')
        self.assertEqual({c['id'] for c in both['candidates']}, {'backlit-window', 'daylight-practical-spill'})
        self.assertIsNone(both['proposed_change'])

    def test_practical_coverage_needs_a_real_question_not_a_look_alone(self):
        case = next(c for c in CASES if c[2] == 'daylight-practical-spill')
        flags = ('--scope', 'grade', '--allow', 'color', *self.opts(case[5], '--evidence'))
        for query in ('自然光从车窗进来，暖顶灯的颜色溢到了窗边扶手上，想核对一下。',
                      '天光和钨丝灯各照半张纸，怎么判断交界是否越界？'):
            with self.subTest(query=query):
                result = self.run_case((query, 'video'))
                self.assertEqual(result.get('workflow'), case[2])
                self.assertEqual(result['status'], 'needs_evidence')
        for look in ('窗边冷日光，暖台灯只照垫子，保持曝光',
                     '冷窗光和暖阅读灯，两种颜色都要保留，混光就是我要的效果。',
                     '自然光和暖顶灯的交界很好看，保留这种冷暖分区'):
            with self.subTest(look=look):
                result = self.run_case((look, 'video'), *flags)
                self.assertEqual(result['status'], 'no_candidate')
                self.assertIsNone(result['proposed_change'])
        other = '冷窗光和暖顶灯，混光不是问题，只想请你看一下灯牌频闪'
        result = self.run_case((other, 'video'), '--scope', 'capture', '--allow', 'camera',
                               *self.opts(CASES[2][5], '--evidence'))
        self.assertEqual(result.get('workflow'), 'practical-flicker')
        self.assertEqual(result['status'], 'blocked_scope')
        self.assertIsNone(result['proposed_change'])

    def test_question_is_not_a_negative_and_each_coordinated_lock_survives(self):
        case = next(c for c in CASES if c[2] == 'daylight-practical-spill')
        query = '冷日光和暖阅读灯交界有没有溢色？'
        opts = ('--scope', 'grade', '--allow', 'color')
        complete = (*opts, *self.opts(case[5], '--evidence'))
        missing = self.run_case((query, 'photo'), *opts)
        self.assertEqual(missing['status'], 'needs_evidence')
        self.assertEqual(missing['negative_phrases'], [])
        for lock in ('保留现有曝光和颜色', '保留原有的色彩与当前曝光', '曝光和颜色不变',
                     '颜色和曝光不变', 'keep existing exposure and colour', 'keep colors and exposure'):
            with self.subTest(lock=lock):
                out = self.run_case((query + lock, 'photo'), *complete)
                self.assertEqual(out['status'], 'blocked_scope')
                self.assertTrue({'camera', 'color', 'value'} <= set(out['protected']))
                self.assertEqual(out['blocked_changes'], ['color'])
                self.assertIsNone(out['proposed_change'])
        allowed = self.run_case((query + '保持原有曝光，只调色', 'photo'), *complete)
        self.assertEqual(allowed['status'], 'candidate_checklist')
        self.assertIn('camera', allowed['protected'])
        denied = self.run_case(('冷日光和暖阅读灯交界没有溢色', 'photo'), *complete)
        self.assertIn('溢色', denied['negative_phrases'])
        self.assertIsNone(denied['proposed_change'])

    def test_exposure_lock_is_not_a_symptom_or_permission_to_test_exposure(self):
        opts = ('--scope', 'capture', '--allow', 'camera', *self.opts(CASES[0][5], '--evidence'))
        for query in ('窗边冷日光，暖台灯只照垫子，保持曝光，如何检查串色？',
                      '窗逆光，保持曝光', '窗逆光，曝光不变', 'backlit window, keep exposure'):
            with self.subTest(query=query):
                result = self.run_case((query, 'photo'), *opts)
                self.assertEqual(result['status'], 'blocked_scope')
                self.assertIn('camera', result['protected'])
                self.assertIsNone(result['proposed_change'])
        allowed = self.run_case(('窗边曝光怎么定？', 'photo'), *opts)
        self.assertEqual(allowed['status'], 'candidate_checklist')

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
