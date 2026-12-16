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

    def compare(self, cases, *arguments, expect=0, handoff_id=None):
        self.save('notes.json', {'version': 'framecraft-sunburst-scene-compensation/1',
                                 'handoff_id': handoff_id or self.packet['handoff_id'], 'cases': cases})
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

    def test_packaged_example_is_valid(self):
        example = self.cli('assets/handoff-v2/examples/handoff.json', '--scene-compensation',
                           'assets/scene-compensation/example.json')
        self.assertEqual(example['scene_compensation']['status'], 'candidate_pending_review')
        self.assertNotIn('relative neutral reference', example['scene_compensation']['candidate_text'])


if __name__ == '__main__':
    unittest.main()
