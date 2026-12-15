"""Color workflow discovery and claim boundaries in the standalone lighting CLI."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


LIGHTING = Path(__file__).resolve().parents[1] / 'skills/lighting-design'
SCRIPT = LIGHTING / 'scripts/knowledge_base.py'
PREFIX = 'perception.concept.'


class ColorWorkflows(unittest.TestCase):
    def command(self, *args, code=0):
        result = subprocess.run([sys.executable, '-B', str(SCRIPT), *args],
                                cwd=LIGHTING.parent, capture_output=True,
                                text=True, encoding='utf-8')
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertNotIn('Traceback', result.stderr)
        return result

    def find(self, query, *args):
        data = json.loads(self.command('search', query, '--limit', '1', *args).stdout)
        return data, [x['entry'] for x in data['matches']]

    def top_card(self, query, item, *args):
        data, entries = self.find(query, *args)
        self.assertEqual([e['id'] for e in entries], [PREFIX + item])
        self.assertEqual(data['status'], 'candidates_only')
        entry = entries[0]
        self.assertEqual(entry['use'], 'review')
        self.assertEqual(entry['clauses'], [])
        self.assertEqual(entry['verification']['visual'], 'not_performed')
        self.assertTrue(entry['conditions'] and entry['avoid'] and entry['repair'])
        self.assertTrue(entry['source_refs'])
        return data, entry

    def test_local_skin_cast_preserves_the_person(self):
        for q in ('同一演员进门后肤色变绿，窗光和店灯混光',
                  'please fix skin under mixed lighting after walking in'):
            with self.subTest(query=q):
                _, card = self.top_card(q, 'skin-cross-illuminants', '--medium', 'video')
                self.assertIn('identity', card['protect'])
                self.assertIn('同一受光区', card['observable'])
                self.assertIn('获授权的重照明', card['repair'])

    def test_reverse_angle_color_check_keeps_intentional_changes(self):
        _, card = self.top_card('正反打换机位后镜头颜色跳了', 'shot-color-continuity',
                                '--medium', 'video')
        self.assertIn('参考镜', card['variables'])
        self.assertIn('连续回放', card['repair'])
        self.assertIn('故意变化', card['repair'])

    def test_product_truth_needs_a_reference(self):
        _, card = self.top_card('电商主图要还原实物颜色，保留商品本色',
                                'product-color-fidelity', '--medium', 'photo')
        self.assertIn('镜面高光', card['observable'])
        self.assertIn('不用高光像素采色', card['avoid'])
        self.assertIn('无批准色样', card['repair'])
        self.assertIn('实物验收待核', card['repair'])

    def test_monitoring_and_export_not_a_creative_lut(self):
        _, card = self.top_card('监看正常但导出颜色不一致', 'monitor-export-discrepancy')
        self.assertIn('重导入', card['repair'])
        self.assertIn('已烘入变换', card['variables'])
        data, _ = self.top_card('不要查找表，监看与导出不一致',
                                'monitor-export-discrepancy', '--path', 'grade')
        self.assertIn('filter.post.lut', data['excluded_candidates'])

    def test_title_check_without_invented_smoke(self):
        _, card = self.top_card('烟雾海报上的标题看不清', 'graphic-text-readability')
        self.assertIn('最差常见背景帧', card['observable'])
        self.assertIn('适用网页', card['basis'])
        data, _ = self.top_card('不加烟雾，海报标题可读性', 'graphic-text-readability')
        self.assertIn('medium.relation.smoke', data['excluded_candidates'])
        self.assertTrue(data['intent_review_required'])

    def test_short_color_matching_request_needs_context(self):
        data, matches = self.find('对色')
        self.assertEqual(data['status'], 'ambiguous_candidates_only')
        self.assertTrue(data['intent_review_required'])
        self.assertEqual(len(matches), 1)
        self.assertEqual(set(data['exact_matches']), {
            PREFIX + 'shot-color-continuity', PREFIX + 'product-color-fidelity'})
        self.top_card('对色', 'product-color-fidelity', '--medium', 'photo')
        data, matches = self.find('对色', '--use', 'design')
        self.assertEqual(data['status'], 'context_excluded_exact')
        self.assertEqual(matches, [])

    def test_manual_recipe_still_candidate_and_no_auto_selection(self):
        recipe = json.loads(self.command('recipe', 'recipe.rain-mixed-light').stdout)
        self.assertEqual(recipe['status'], 'candidate_recipe_not_approved')
        self.assertIn('appearance.relation.mixed-source-color', recipe['recipe']['entries'])
        self.assertIn('no automatic expansion', recipe['note'])
        catalog = json.loads(self.command('validate-catalog').stdout)
        self.assertEqual(catalog['status'], 'catalog_valid')
        self.assertEqual(catalog['visual_validation'], 'not_performed')
