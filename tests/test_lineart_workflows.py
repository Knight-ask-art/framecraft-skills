"""Text-only selection vs real local inputs. No generation or historical photo claims."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

SKILL = Path(__file__).resolve().parents[1] / 'skills' / 'clean-concept-lineart'


class LineartWorkflows(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / '线稿 独立'
        shutil.copytree(SKILL, self.root)

    def cli(self, name, *args, expect=0):
        p = subprocess.run([sys.executable, '-B', str(self.root / 'scripts' / name), *args],
                           cwd=self.root, text=True, capture_output=True, encoding='utf-8')
        self.assertEqual(p.returncode, expect, p.stderr + p.stdout)
        self.assertNotIn('Traceback', p.stderr)
        return json.loads(p.stdout)

    def retrieve(self, mode, setting, *tags):
        return self.cli('layout_kb.py', 'retrieve', '--mode', mode, '--setting', setting,
                        '--case', 'dry-workshop', '--family', 'dry', '--tags', *tags)

    def test_interior_structural_tags_match_their_english_equivalents(self):
        zh = self.retrieve('environment', 'interior', '玻璃', '地板', '天花板')
        en = self.retrieve('environment', 'interior', 'glass', 'floor', 'ceiling')
        ids = [r['id'] for r in zh['environment_knowledge']['rules']]
        self.assertEqual(ids, ['I02', 'I03', 'I04'])
        self.assertEqual(zh, en)
        self.assertEqual(set(zh['rules_by_mode']), {'environment'})
        self.assertFalse(zh['visual_acceptance'])
        self.assertEqual(zh['generation_inputs'], [])
        unknown = self.retrieve('environment', 'interior', '玻璃色')
        self.assertEqual(unknown['tags'], ['玻璃色'])
        self.assertNotIn('I03', [r['id'] for r in unknown['environment_knowledge']['rules']])

    def test_dense_street_conversion_keeps_geometry_and_binding_checks(self):
        street = ('masonry', 'window', 'roof', 'joint', 'street', 'occlusion', 'line-weight')

        def rules(*tags):
            data = self.retrieve('environment', 'architecture', *tags)
            self.assertEqual(set(data['rules_by_mode']), {'environment'})
            self.assertFalse(data['reference_binding_verified'] or data['visual_acceptance'])
            self.assertEqual(data['generation_inputs'], [])
            return [card['id'] for card in data['environment_knowledge']['rules']]

        plain = rules(*street)
        self.assertEqual(plain, ['A01', 'A02', 'A03', 'A04', 'A05', 'G01'])
        self.assertEqual(rules('geometry', 'binding'), ['G05', 'G03'])
        conversion = rules(*street, 'geometry', 'binding')
        self.assertEqual(conversion, ['G03', 'G05'] + plain[:4])
        self.assertEqual(conversion, rules('砖石', '窗户', '屋顶', '节点', '街道', '遮挡', '线重', '几何', '原图绑定'))
        self.assertEqual(rules(*street, 'geometry'), ['G03'] + plain[:5])
        self.assertEqual(rules(*street, 'binding'), ['G05'] + plain[:5])
        self.assertEqual(rules(*street, '错景'), ['G05'] + plain[:5])
        self.assertEqual(rules(*street, '原图绑定色'), plain)

    def test_single_pose_and_shared_scene_do_not_mix_modes(self):
        pose = self.retrieve('character', 'none', '坐下', '前后遮挡')
        self.assertEqual(pose, self.retrieve('character', 'none', 'sit', 'overlap'))
        self.assertIsNone(pose['environment_knowledge'])
        self.assertTrue({'C25-07', 'C25-10'} <= {r['id'] for r in pose['rules_by_mode']['character']})
        stage = self.retrieve('scene', 'architecture', '道具', '走位', '手势')
        self.assertEqual(stage, self.retrieve('scene', 'architecture', 'prop', 'blocking', 'gesture'))
        self.assertIn('S25-05', {r['id'] for r in stage['rules_by_mode']['scene']})

    def test_original_bytes_are_required_only_when_used(self):
        target = self.root / '本地 输入.png'
        # A generated solid swatch tests file routing only, not drawing quality.
        Image.new('RGB', (47, 29), (178, 193, 204)).save(target)
        signature = hashlib.sha256(target.read_bytes()).hexdigest()
        args = ['plan', '--scene', 'natural', '--case', 'seaside', '--family', 'seaside',
                '--tags', '岩石', '--research', '--capacity', '4', '--isolated', '--explicit-binding']
        a = self.cli('visual_kb.py', *args, '--target', str(target), '--arm', 'A')
        self.assertEqual(a['status'], 'ready-for-actual-preflight-not-executed')
        self.assertEqual([(r['role'], r['sha256']) for r in a['inputs']], [('target-only-geometry', signature)])
        self.assertFalse(a['execution_claim'] or a['reference_binding_verified'] or a['visual_acceptance'])
        for arm in 'BCD':
            b = self.cli('visual_kb.py', *args, '--target', str(target), '--arm', arm, expect=2)
            self.assertEqual(b['status'], 'blocked')
            self.assertIn('exact original unavailable', b['reason'])
            self.assertEqual(b['inputs'], [])
        self.assertEqual(signature, hashlib.sha256(target.read_bytes()).hexdigest())
        missing = self.cli('visual_kb.py', *args, '--target', '另一个目标.png', '--arm', 'A', expect=2)
        self.assertEqual(missing, self.cli('visual_kb.py', *args, '--arm', 'A', expect=2))
        self.assertEqual(missing['status'], 'blocked')
        self.assertFalse(missing['execution_claim'])
        self.assertEqual(missing['inputs'], [])

    def test_missing_archive_never_promises_a_restored_reference(self):
        before = self.cli('compact_store.py', 'status')
        self.assertEqual(before['original_files_present'], 0)
        invalid = self.cli('compact_store.py', 'restore', '--archive', '尚未提供.zip',
                           '--asset', 'limestone-source', expect=2)
        self.assertEqual(invalid['status'], 'blocked')
        self.assertEqual(self.cli('compact_store.py', 'status'), before)
