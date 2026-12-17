"""Can the framing instruction stand alone once a layout-only reference leaves?"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools/scene_continuity.py"
STILL = ROOT / "docs/visual-evidence/blue-source.webp"


class CompositionReference(unittest.TestCase):
    def setUp(self):
        examples = json.loads(SCRIPT.with_name("scene_examples.json").read_text(encoding="utf-8"))
        self.plan = examples["poster"]
        self.plan["brief"] = "人物手持车票，附件 B 仅借构图；竖版单独重排，不裁横图。"
        self.plan["reference"] = {"id": "B", "role": "composition", "sha256": sha256(STILL.read_bytes()).hexdigest()}

    def cli(self, *args, code=0):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "横竖两版.json"
            path.write_text(json.dumps(self.plan, ensure_ascii=False), encoding="utf-8")
            proc = subprocess.run([sys.executable, "-B", str(SCRIPT), "--plan", str(path),
                                   "--reference", str(STILL), *args], cwd=tmp, capture_output=True,
                                  text=True, encoding="utf-8", timeout=60)
        self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout)
        return proc.stdout

    def test_missing_layout_on_last_shot_holds_the_entire_handoff(self):
        shot = self.plan["shots"][-1]
        shot["framing"] = "构图按参考图 B"
        result = self.cli(code=2)
        self.assertIn("第 2 镜", result)
        self.assertIn("占幅", result)
        self.assertNotIn("H｜", result)
        for ref in ("如图所示", "9:16 竖版，沿用附件Ｂ的构图。", "same framing as reference B"):
            with self.subTest(ref=ref):
                shot["framing"] = ref
                data = json.loads(self.cli("--json", code=2))
                self.assertEqual(data["status"], "hold")
                self.assertNotIn("shots", data)
                self.assertIs(data["visual_pass"], False)
                self.assertIs(data["submitted"], False)

    def test_exact_artwork_and_deliberate_symmetry_survive(self):
        self.plan["reference"]["id"] = "回声  A"
        text = "正面居中对称，票在两手之间，四角不裁；上方保留原字「回声  A」，下方留副标净区"
        self.plan["shots"][-1]["framing"] = text
        result = self.cli()
        for phrase in (text, "不上传", "明确排除：烟雾", "未生成、未验图"):
            self.assertIn(phrase, result)
        data = json.loads(self.cli("--json"))
        self.assertEqual(data["status"], "plan_only")
        fields = data["shots"][-1]["fields"]
        self.assertEqual(fields["capture_profile"]["framing"], text)
        self.assertEqual(fields["reference_source"], self.plan["reference"])

    def test_mention_alone_is_not_a_dangling_framing(self):
        text = "不沿用参考图 B，竖版脸居中，票根完整入画"
        self.plan["shots"][-1]["framing"] = text
        self.assertIn(text, self.cli())

    def test_bound_slot_is_not_a_framing_instruction(self):
        for name, pointer in (("B", "Ｂ"), ("1", "1"), ("L-8", "ｌ－８"),
                              ("L-8", "只借 L-8 的构图"), ("L-8", "参考图：L-8"),
                              ("L-8", "构图：按 L-8"), ("L-8", "see reference: L-8")):
            with self.subTest(pointer=pointer):
                self.plan["reference"]["id"] = name
                self.plan["shots"][0]["framing"] = pointer
                self.assertIn("第 1 镜", self.cli(code=2))

    def test_literal_and_ordinary_framing_words_are_not_slot_ids(self):
        for name, text in (("居中", "居中"), ("正面", "正面"), ("L-8", "「L-8」")):
            with self.subTest(name=name):
                self.plan["reference"]["id"] = name
                self.plan["shots"][0]["framing"] = text
                data = json.loads(self.cli("--json"))
                self.assertEqual(data["shots"][0]["fields"]["capture_profile"]["framing"], text)

    def test_other_reference_roles_keep_their_existing_handoff(self):
        for role, label in (("style", "风格"), ("subject", "主体")):
            with self.subTest(role=role):
                self.plan["reference"]["role"] = role
                self.plan["brief"] = "按单一指定用途核对附件 B"
                result = self.cli()
                self.assertIn(f"附件 B 只借{label}，不继承其他属性。", result)
                self.assertNotIn("不上传", result)
