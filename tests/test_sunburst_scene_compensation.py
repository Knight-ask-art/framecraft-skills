"""Compare original draft, one opt-in compensation and inverse controls via the public CLI."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_sunburst_draft import SKILL, seal


class SunburstSceneCompensation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / '单独 安装'
        shutil.copytree(SKILL, self.root)
        fixtures = self.root / 'assets/handoff-v2/examples'
        self.packet = json.loads((fixtures / 'handoff.json').read_text(encoding='utf-8'))
        self.offer = json.loads((fixtures / 'capability.json').read_text(encoding='utf-8'))
        self.literal = '票上只印「渡口  03\nTIDE · 7:05」，其余勿加字。'
        self.packet['task']['context'] = [
            {'id': 'ctx:color', 'owner': 'host',
             'text': '室内一盏暖橘台灯形成局部暖光；窗边已有中性灰布，由冷调漫射窗光照亮。'},
            {'id': 'ctx:roles', 'owner': 'host',
             'text': '左侧店员保留圆眉，视线已落在票面；右侧旅客保留方下颌，正转眼看票。'},
            {'id': 'ctx:light', 'owner': 'host',
             'text': '门框挡住照向右侧旅客的主光，允许暗侧眼睛处于阴影，不增设正面补光。'},
            {'id': 'ctx:exact', 'owner': 'host', 'text': self.literal},
        ]
        self.packet['relations'] = []
        self.save('brief.json', seal(self.packet, 'handoff_id'))

    def save(self, name, value):
        (self.root / name).write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')

    def cli(self, *arguments, expect=0):
        p = subprocess.run([sys.executable, '-B', str(self.root / 'scripts/sunburst_handoff.py'), *arguments],
                           cwd=self.root, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(p.returncode, expect, p.stderr + p.stdout)
        return json.loads(p.stdout)

    def compare(self, cases, *arguments, expect=0, handoff_id=None, environment=None):
        notes = {'version': 'framecraft-sunburst-scene-compensation/1',
                 'handoff_id': handoff_id or self.packet['handoff_id'], 'cases': cases}
        if environment is not None:
            notes['environment'] = environment
        self.save('notes.json', notes)
        return self.cli('brief.json', '--scene-compensation', 'notes.json', *arguments, expect=expect)

    @staticmethod
    def cite(label, words):
        return {'context_id': 'ctx:' + label, 'excerpt': words}

    def people(self):
        return [
            {'role': self.cite('roles', '左侧店员'), 'beat': self.cite('roles', '视线已落在票面'),
             'feature': self.cite('roles', '圆眉')},
            {'role': self.cite('roles', '右侧旅客'), 'beat': self.cite('roles', '正转眼看票'),
             'feature': self.cite('roles', '方下颌')},
        ]

    def shadow(self):
        return {'lighting': 'blocked_key_no_added_fill', 'eye_detail': 'shadow_allowed',
                'subject': self.cite('light', '右侧旅客'), 'blocker': self.cite('light', '门框')}

    def test_local_warmth_and_neutral_anchor_keep_existing_objects_and_exact_text(self):
        original = self.cli('brief.json')
        notes = {'intent': 'localized_warmth', 'existing_neutral': self.cite('color', '中性灰布')}
        result = self.compare({'warm_cast': notes})
        proposal = result.pop('scene_compensation')
        self.assertEqual(original, result)
        prefix = original['text'] + '\n'
        variant = proposal['candidate_text']
        self.assertTrue(variant.startswith(prefix))
        extra = variant[len(prefix):]
        self.assertIn('intended warm light and mood', extra)
        self.assertIn('separate from the specified white balance', extra)
        self.assertIn('the existing 中性灰布', extra)
        self.assertIn('do not introduce any prop', extra)
        self.assertNotIn('left actor', extra)
        self.assertIn(self.literal, variant)
        self.assertEqual(result['coverage']['ctx:exact'], self.literal)
        self.assertFalse(proposal['executed'] or proposal['visual_acceptance'])
        self.assertNotIn('receipt', result)
        self.assertEqual(proposal['status'], 'candidate_pending_review')
        # No invented prop for the cool or neutral-base case without a bound surface.
        for intent, wanted in (('cool_base', 'requested cool base'), ('neutral_base', 'neutral base')):
            p = self.compare({'warm_cast': {'intent': intent}})['scene_compensation']
            self.assertIn(wanted, p['candidate_text'][len(prefix):])
            self.assertNotIn('relative neutral reference', p['candidate_text'][len(prefix):])
        p = self.compare({'warm_cast': dict(notes, intent='overall_warmth')})['scene_compensation']
        self.assertEqual(p['status'], 'unchanged')
        self.assertNotIn('candidate_text', p)

    def test_two_people_can_share_target_without_face_or_reaction_sync(self):
        people = self.people()
        p = self.compare({'two_person_sync': {'timing': 'independent', 'people': people}})['scene_compensation']
        text = p['candidate_text']
        self.assertIn('左侧店员: 视线已落在票面; 右侧旅客: 正转眼看票', text)
        self.assertIn('圆眉 with 左侧店员', text)
        self.assertIn('方下颌 with 右侧旅客', text)
        self.assertIn('preserve any likeness specified', text)
        self.assertNotIn('smile', text.casefold())
        p = self.compare({'two_person_sync': {'timing': 'deliberately_matched'}})['scene_compensation']
        self.assertEqual(p['status'], 'unchanged')
        self.assertNotIn('candidate_text', p)
        people[1]['beat'] = people[0]['beat']
        p = self.compare({'two_person_sync': {'timing': 'independent', 'people': people}})['scene_compensation']
        self.assertEqual(p['status'], 'needs_review')
        self.assertNotIn('candidate_text', p)

    def test_signed_role_cards_cannot_silently_exchange_features_or_beats(self):
        self.packet['task']['mode'] = 'human'
        self.packet['task']['context'] = [
            {'id': 'ctx:brief', 'owner': 'host', 'text': '两位成年人在录音室核对母带，身份不可互换。'},
            {'id': 'ctx:a', 'owner': 'host', 'text': '左侧录音师：圆眉，已垂眼检查刻度。'},
            {'id': 'ctx:b', 'owner': 'host', 'text': '右侧乐手: 方下颌，正抬头看时钟。'},
        ]
        self.packet['scope']['protected'] = [{'target': 'identity', 'strength': 'required'}]
        self.save('brief.json', seal(self.packet, 'handoff_id'))
        people = [
            {'role': self.cite('a', '左侧录音师'), 'beat': self.cite('a', '已垂眼检查刻度'),
             'feature': self.cite('a', '圆眉')},
            {'role': self.cite('b', '右侧乐手'), 'beat': self.cite('b', '正抬头看时钟'),
             'feature': self.cite('b', '方下颌')},
        ]
        cases = {'two_person_sync': {'timing': 'independent', 'people': people},
                 'warm_cast': {'intent': 'neutral_base'}}
        control = self.compare(cases)
        self.assertIn('Keep 圆眉 with 左侧录音师.', control['scene_compensation']['candidate_text'])
        for field in ('feature', 'beat'):
            with self.subTest(field=field):
                swapped = [dict(p) for p in people]
                swapped[0][field], swapped[1][field] = swapped[1][field], swapped[0][field]
                result = self.compare({**cases, 'two_person_sync': dict(cases['two_person_sync'], people=swapped)})
                self.assertEqual(result['text'], control['text'])
                note = result['scene_compensation']
                self.assertEqual(note['status'], 'needs_review')
                self.assertEqual(note['decisions']['warm_cast']['status'], 'held')
                self.assertIn('署名', note['decisions']['two_person_sync']['question'])
                self.assertNotIn('candidate_text', note)

        # One role per line in the same context; shared features need not be reassigned.
        text = '左侧录音师：圆眉，已垂眼检查刻度。\n右侧乐手: 圆眉，正抬头看时钟。'
        self.packet['task']['context'] = [{'id': 'ctx:both', 'owner': 'host', 'text': text}]
        self.save('brief.json', seal(self.packet, 'handoff_id'))
        for person in people:
            person['feature'] = self.cite('both', '圆眉')
            for item in person.values():
                item['context_id'] = 'ctx:both'
        self.assertEqual(self.compare(cases)['scene_compensation']['status'], 'candidate_pending_review')
        people[1]['beat'] = self.cite('both', '垂眼检查刻度')
        self.assertEqual(self.compare(cases)['scene_compensation']['status'], 'needs_review')

    def test_dark_family_preserves_form_real_bounce_and_existing_fill_intent(self):
        shadow = self.shadow()
        p = self.compare({'occluded_fill': shadow})['scene_compensation']
        text = p['candidate_text']
        self.assertIn('门框 blocks key light from reaching 右侧旅客', text)
        self.assertIn('cheek, same-side ear and neck in the same dark value family', text)
        self.assertIn('natural variations due to form and material', text)
        self.assertIn('existing justified ambient or reflected light', text)
        self.assertIn('Do not reveal parts hidden by the occluder', text)
        self.assertIn('do not add a frontal fill or a new catchlight', text)
        p = self.compare({'occluded_fill': {'lighting': 'specified_fill', 'eye_detail': 'clear_required'}})
        self.assertEqual(p['scene_compensation']['status'], 'unchanged')
        for eye in ('clear_required', 'unknown'):
            cases = {'occluded_fill': dict(shadow, eye_detail=eye), 'warm_cast': {'intent': 'localized_warmth'}}
            p = self.compare(cases)['scene_compensation']
            self.assertEqual(p['status'], 'needs_review')
            self.assertEqual(p['decisions']['warm_cast']['status'], 'held')
            self.assertIn('既有光路', p['decisions']['occluded_fill']['question'])
            self.assertNotIn('candidate_text', p)

    def test_unknown_stale_unbound_and_source_references_do_not_compile(self):
        p = self.compare({'warm_cast': {'intent': 'unknown'}})['scene_compensation']
        self.assertEqual(p['status'], 'needs_review')
        self.assertNotIn('candidate_text', p)
        for cases, reason, handoff_id in (
            ({'warm_cast': {'intent': 'neutral_base'}}, 'stale', 'not-current'),
            ({'warm_cast': {'intent': 'neutral_base', 'existing_neutral': self.cite('color', '新白卡')}},
             'not bound', None),
            ({'warm_cast': {'intent': 'neutral_base', 'new_prop': 'white card'}}, 'invalid', None),
            ({'occluded_fill': {'lighting': 'unknown', 'eye_detail': 'not-known'}}, 'invalid', None),
        ):
            with self.subTest(cases=cases, handoff_id=handoff_id):
                p = self.compare(cases, expect=2, handoff_id=handoff_id)
                self.assertEqual(p['status'], 'blocked')
                self.assertIn(reason, p['reason'])
                self.assertNotIn('text', p)
        self.packet['references'] = [{'id': 'base', 'role': 'style', 'asset_id': None,
                                     'locator': 'unchecked', 'use': 'exact framing',
                                     'required': True, 'requires_native_role': False}]
        self.save('brief.json', seal(self.packet, 'handoff_id'))
        p = self.compare({'warm_cast': {'intent': 'neutral_base'}}, expect=2)
        self.assertIn('reference binding', p['reason'])
        self.assertNotIn('scene_compensation', p)

    def test_candidate_does_not_change_the_original_compile_receipt(self):
        self.offer.update(compiler_id='gpt-image-26-sunburst', model='gpt-image-2.6-sunburst',
                          handoff_id=self.packet['handoff_id'])
        self.save('offer.json', seal(self.offer, 'record_id'))
        args = ['--capability', 'offer.json']
        original = self.cli('brief.json', *args)
        result = self.compare({'occluded_fill': self.shadow()}, *args)
        proposal = result.pop('scene_compensation')
        self.assertEqual(original, result)
        self.assertEqual(result['status'], 'compiled_pending_review')
        self.assertNotEqual(result['text'], proposal['candidate_text'])
        self.assertFalse(proposal['covered_by_compile_receipt'])
        self.assertFalse(result['checks']['executed'])
        self.assertTrue(proposal['semantic_review_required'])

    def location(self, scene=None, **options):
        scene = scene or ('实拍，老街面馆门墙和人行道占画面60%。从人行道侧方平视，桌椅沿门墙让出通道；'
                          '右近桌背向镜头，右边裁半。湿水泥、干水泥、木桌漆紧邻。'
                          '桌板挡住桌底的光；出餐口门槛有水渍。门口到街尾，远墙小字不用读。')
        self.packet['task']['context'].append({'id': 'ctx:place', 'owner': 'host', 'text': scene})
        self.packet['scope']['protected'] = []
        self.save('brief.json', seal(self.packet, 'handoff_id'))
        return dict({'view': 'location', 'visibility': 60,
                     'evidence': self.cite('place', scene.split('。')[0])}, **options)

    def layout(self):
        return {'layout': 'working_path', 'route': self.cite('place', '从人行道侧方平视，桌椅沿门墙让出通道'),
                'foreground_crop': self.cite('place', '右近桌背向镜头，右边裁半')}

    def finishes(self):
        return {'surfaces': [{'surface': self.cite('place', name), 'reflection': response}
                             for name, response in [('湿水泥', 'narrow'), ('干水泥', 'matte'), ('木桌漆', 'soft')]]}

    def test_shop_uses_two_evidenced_cues_not_a_preset(self):
        env = self.location()
        original = self.cli('brief.json')
        cases = {'uniform_roughness': self.finishes(), 'stage_set_layout': self.layout()}
        result = self.compare(cases, environment=env)
        proposal = result.pop('scene_compensation')
        self.assertEqual(result, original)
        self.assertEqual(proposal, self.compare(dict(reversed(list(cases.items()))),
                                                environment=env)['scene_compensation'])
        self.assertEqual(proposal['status'], 'candidate_pending_review')
        self.assertFalse(proposal['executed'] or proposal['visual_acceptance'] or proposal['covered_by_compile_receipt'])
        extra = proposal['candidate_text'].removeprefix(original['text'] + '\n')
        for phrase in ('从人行道侧方平视，桌椅沿门墙让出通道', '右近桌背向镜头，右边裁半', 'semicircle',
                       '湿水泥: narrow', '干水泥: matte', '木桌漆: soft', 'white balance'):
            self.assertIn(phrase, extra)
        for phrase in ('60%', '2K', 'quality', '1536', 'roughness', '钢桶', '街尾', '水渍'):
            self.assertNotIn(phrase, extra)
        cases['flat_cavity_fill'] = {'lighting': 'specified_fill'}
        self.assertIn('two', self.compare(cases, environment=env, expect=2)['reason'])

    def test_cavity_and_depth_do_not_erase_exact_text_or_claim_new_lighting(self):
        env = self.location()
        cavity = {'lighting': 'blocked', 'cavity': self.cite('place', '桌板挡住桌底的光'),
                  'wear': {'cause': 'moisture', 'site': self.cite('place', '出餐口门槛有水渍')}}
        depth = {'depth': 'progressive', 'planes': self.cite('place', '门口到街尾'),
                 'distant_text': {'legibility': 'not_readable', 'target': self.cite('place', '远墙小字')}}
        cases = {'flat_cavity_fill': cavity, 'cutout_depth_and_gibberish': depth}
        result = self.compare(cases, environment=env)
        text = result['scene_compensation']['candidate_text']
        self.assertTrue(text.startswith(result['text'] + '\n'))
        self.assertEqual(text.count(self.literal), 1)
        extra = text[len(result['text']):]
        for cue in ('桌板挡住桌底的光', 'bounce', 'no added fill', 'moisture', '出餐口门槛有水渍',
                    '门口到街尾', 'contrast through the air', '远墙小字', 'color and shape', 'legible'):
            self.assertIn(cue, extra)
        del cavity['wear']
        del depth['distant_text']
        text = self.compare(cases, environment=env)['scene_compensation']['candidate_text']
        extra = text[len(result['text']):]
        for cue in ('moisture', 'wear', 'sign', '远墙小字', 'color and shape', '街牌'):
            self.assertNotIn(cue, extra)

    def test_indoor_verified_setting_never_invents_a_sidewalk_or_a_crop(self):
        env = self.location('车站大厅和闸口清晰可见，占据大片画面。座椅沿内墙避开检票通道。', visibility='verified')
        cases = {'stage_set_layout': {'layout': 'working_path', 'route': self.cite('place', '座椅沿内墙避开检票通道')}}
        result = self.compare(cases, environment=env)
        extra = result['scene_compensation']['candidate_text'][len(result['text']):]
        self.assertIn('座椅沿内墙避开检票通道', extra)
        for cue in ('sidewalk', 'crop', '面馆', 'sign', 'lamp'):
            self.assertNotIn(cue, extra)
        for view in ('controlled_studio', 'fully_blurred', 'prop_only', 'portrait_only', 'unknown'):
            p = self.compare(cases, environment=dict(env, view=view))['scene_compensation']
            self.assertEqual(p['status'], 'unchanged', view)
        self.packet['task']['medium'] = 'illustration'
        self.save('brief.json', seal(self.packet, 'handoff_id'))
        self.assertEqual(self.compare(cases, environment=env)['scene_compensation']['status'], 'unchanged')

    def test_wrong_route_unknown_extent_and_exact_threshold_leave_legacy_hints_alone(self):
        env = self.location('人行道占画面30%。从人行道侧方平视，桌椅沿门墙让出通道；右近桌背向镜头，右边裁半。',
                            visibility=30)
        cases = {'stage_set_layout': self.layout(), 'warm_cast': {'intent': 'cool_base'},
                 'two_person_sync': {'timing': 'independent', 'people': self.people()}}
        legacy = dict(cases)
        del legacy['stage_set_layout']
        expected = self.compare(legacy)['scene_compensation']['candidate_text']
        for gate in (None, env, dict(env, visibility='unknown'), dict(env, visibility='verified'),
                     {'view': 'location', 'visibility': 'verified'}):
            p = self.compare(cases, environment=gate)['scene_compensation']
            self.assertEqual(p['decisions']['stage_set_layout']['status'], 'preserved', gate)
            self.assertEqual(p['candidate_text'], expected)

    def test_deliberate_geometry_readability_and_no_blur_win(self):
        env = self.location()
        for case, details in (
            ('stage_set_layout', dict(self.layout(), layout='intentional_symmetry')),
            ('stage_set_layout', dict(self.layout(), layout='locked')),
            ('flat_cavity_fill', {'lighting': 'specified_fill'}),
            ('cutout_depth_and_gibberish', {'depth': 'locked'}),
            ('cutout_depth_and_gibberish', {'depth': 'progressive', 'planes': self.cite('place', '门口到街尾'),
                                             'distant_text': {'legibility': 'required',
                                                              'target': self.cite('exact', 'TIDE · 7:05')}}),
        ):
            p = self.compare({case: details}, environment=env)['scene_compensation']
            self.assertEqual(p['status'], 'unchanged', details)
            self.assertNotIn('candidate_text', p)
        for targets, cases in (
            (['framing', 'camera'], {'stage_set_layout': self.layout(),
                                     'cutout_depth_and_gibberish': {'depth': 'progressive',
                                                                 'planes': self.cite('place', '门口到街尾')}}),
            (['material', 'value'], {'uniform_roughness': self.finishes(),
                                     'flat_cavity_fill': {'lighting': 'blocked',
                                                          'cavity': self.cite('place', '桌板挡住桌底的光')}}),
        ):
            self.packet['scope']['protected'] = [dict(target=t, strength='required') for t in targets]
            self.save('brief.json', seal(self.packet, 'handoff_id'))
            p = self.compare(cases, environment=env)['scene_compensation']
            self.assertEqual(p['status'], 'unchanged')
            self.assertNotIn('candidate_text', p)

    def test_same_value_lock_protects_face_and_location_without_hiding_evidence_errors(self):
        self.packet['task']['context'][2]['text'] += '右颊和颈部深暗，右耳因窗面反射独自亮到中间调。'
        env = self.location('车站大厅占画面60%。桌板挡住桌底的光。')
        cases = {'occluded_fill': self.shadow(),
                 'flat_cavity_fill': {'lighting': 'blocked', 'cavity': self.cite('place', '桌板挡住桌底的光')}}
        for target in ('light_field', 'shadow_geometry', 'value'):
            self.packet['scope']['protected'] = [dict(target=target, strength='required')]
            self.save('brief.json', seal(self.packet, 'handoff_id'))
            result = self.compare(cases, environment=env)
            proposal = result.pop('scene_compensation')
            self.assertEqual(result, self.cli('brief.json'))
            self.assertEqual(proposal['decisions'], {key: {'status': 'preserved'} for key in cases}, target)
            self.assertEqual(proposal['status'], 'unchanged')
            self.assertNotIn('candidate_text', proposal)
        color = {'warm_cast': {'intent': 'localized_warmth'}}
        result = self.compare({**cases, **color}, environment=env)
        self.assertEqual(result['scene_compensation']['candidate_text'],
                         self.compare(color)['scene_compensation']['candidate_text'])
        cases['occluded_fill']['eye_detail'] = 'unknown'
        p = self.compare({**cases, **color}, environment=env)['scene_compensation']
        self.assertEqual(p['status'], 'needs_review')
        self.assertNotIn('candidate_text', p)
        cases['occluded_fill']['blocker'] = self.cite('light', '新遮挡物')
        self.assertEqual(self.compare(cases, environment=env, expect=2)['status'], 'blocked')

    def test_expression_and_color_locks_do_not_stand_for_identity_or_intrinsic_color(self):
        cases = {'two_person_sync': {'timing': 'independent', 'people': self.people()},
                 'warm_cast': {'intent': 'localized_warmth'}}
        for target, preserved in (('expression', 'two_person_sync'), ('color', 'warm_cast'),
                                  ('identity', None), ('intrinsic_color', None)):
            self.packet['scope']['protected'] = [dict(target=target, strength='required')]
            self.save('brief.json', seal(self.packet, 'handoff_id'))
            p = self.compare(cases)['scene_compensation']
            for key in cases:
                self.assertEqual(p['decisions'][key]['status'], 'preserved' if key == preserved else 'applied',
                                 (target, key))

    def test_environment_threshold_cannot_be_established_by_trimming_a_limit_or_range(self):
        route = '座椅沿内墙避开检票通道'
        cases = {'stage_set_layout': {'layout': 'working_path', 'route': self.cite('place', route)}}
        for brief, clip, visibility, expected in (
            ('大厅占画面31%', '大厅占画面31%', 31, 'candidate_pending_review'),
            ('大厅占画面３０％', '大厅占画面３０％', 30, 'unchanged'),
            ('大厅占画面 ３１ ％', '大厅占画面 ３１ ％', 31, 'candidate_pending_review'),
            ('The visible environment occupies 31% of the frame.', 'occupies 31% of the frame', 31,
             'candidate_pending_review'),
            ('环境< 31%', '环境< 31%', 31, 'blocked'),
            ('环境＜ 31％', '31％', 31, 'blocked'),
            ('大厅占画面 25 – 35%', '大厅占画面 25 – 35%', 35, 'blocked'),
            ('大厅占画面 25 – 35%', '35%', 35, 'blocked'),
            ('大厅占画面不超过 31%', '31%', 31, 'blocked'),
            ('大厅占画面 31% 或更少', '大厅占画面 31%', 31, 'blocked'),
            ('大厅可辨。环境占画面30%', '大厅可辨', 'verified', 'unchanged'),
            ('大厅可辨但只占画面约30%。标价有折扣', '大厅可辨', 'verified', 'unchanged'),
            ('只有商品标签印有 31%，大厅面积未知', '31%', 31, 'blocked'),
            ('大厅面积未知；主体占画面 31%', '主体占画面 31%', 31, 'blocked'),
            ('The product occupies 31% of the frame.', 'occupies 31% of the frame', 31, 'blocked'),
            ('大厅清晰、占据大片画面', '大厅清晰、占据大片画面', 'verified',
             'candidate_pending_review'),
        ):
            with self.subTest(brief=brief, clip=clip, visibility=visibility):
                self.packet['task']['context'] = [row for row in self.packet['task']['context']
                                                   if row['id'] != 'ctx:place']
                # Independent subject percentages are not environment area evidence.
                self.packet['task']['context'][3]['text'] = '票上只印「立減 31%」。'
                env = self.location(f'{brief}。{route}。', evidence=self.cite('place', clip), visibility=visibility)
                result = self.compare(cases, environment=env, expect=2 if expected == 'blocked' else 0)
                proposal = result.get('scene_compensation', result)
                self.assertEqual(proposal['status'], expected)
                if expected != 'candidate_pending_review':
                    self.assertNotIn('candidate_text', proposal)

    def test_uncertain_or_fabricated_bindings_never_leak_partial_corrections(self):
        env = self.location()
        faces = {'occluded_fill': self.shadow()}
        material = self.finishes()['surfaces'][0]
        for case, detail in (
            ('uniform_roughness', {'surfaces': [material, material]}),
            ('flat_cavity_fill', {'lighting': 'blocked'}),
            ('cutout_depth_and_gibberish', {'depth': 'unknown'}),
            ('stage_set_layout', {'layout': 'working_path'}),
        ):
            p = self.compare({case: detail, **faces}, environment=env)['scene_compensation']
            self.assertEqual(p['status'], 'needs_review')
            self.assertEqual(p['decisions']['occluded_fill']['status'], 'held')
            self.assertNotIn('candidate_text', p)
        for gate, cases in (
            (dict(env, visibility=True), {'stage_set_layout': self.layout()}),
            (dict(env, visibility=99), {'stage_set_layout': self.layout()}),
            (dict(env, evidence=self.cite('place', '摄影棚')), {'stage_set_layout': self.layout()}),
            (env, {'uniform_roughness': {'surfaces': [material]}}),
            (env, {'uniform_roughness': {'surfaces': [material] * 4}}),
            (env, {'uniform_roughness': dict(self.finishes(), roughness=1)}),
            (env, {'flat_cavity_fill': {'lighting': 'blocked', 'cavity': self.cite('place', '深檐')}}),
            (env, {'cutout_depth_and_gibberish': {'depth': 'progressive', 'planes': self.cite('place', '门口到街尾'),
                                                'distant_text': {'legibility': 'not_readable',
                                                                 'target': self.cite('place', '新招牌')}}}),
        ):
            p = self.compare(cases, environment=gate, expect=2)
            self.assertEqual(p['status'], 'blocked')
            self.assertNotIn('text', p)

    def test_director_route_and_published_environment_example_through_public_cli(self):
        director = SKILL.parent / 'framecraft'
        self.assertIn('(references/routing-matrix.md)', (director / 'SKILL.md').read_text(encoding='utf-8'))
        matrix = (director / 'references/routing-matrix.md').read_text(encoding='utf-8')
        self.assertIn('skills/gpt-image-26-sunburst/references/scene-compensation.md', matrix)
        guide = (self.root / 'references/scene-compensation.md').read_text(encoding='utf-8')
        self.assertIn('(references/scene-compensation.md)', (self.root / 'SKILL.md').read_text(encoding='utf-8'))
        example = json.loads(guide.split('~~~json\n')[1].split('~~~')[0])
        scene = guide.split('`ctx:place` 的文字是「')[1].split('」')[0]
        self.location(scene)
        result = self.compare(**example)
        extra = result['scene_compensation']['candidate_text'][len(result['text']):]
        self.assertIn('湿水泥: narrow', extra)
        self.assertNotIn('钢桶', extra)
        self.assertNotIn('quality', extra)

    def test_packaged_example_is_valid(self):
        example = self.cli('assets/handoff-v2/examples/handoff.json', '--scene-compensation',
                           'assets/scene-compensation/example.json')
        self.assertEqual(example['scene_compensation']['status'], 'candidate_pending_review')
        self.assertNotIn('relative neutral reference', example['scene_compensation']['candidate_text'])


if __name__ == '__main__':
    unittest.main()
