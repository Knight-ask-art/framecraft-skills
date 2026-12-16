"""Audit declared poster placements, not the pixels of a finished poster."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "tools/scene_continuity.py"
HAND = "前景持票手位于画高的68%到84%"
STRIP = "副标净区横跨全宽，位于画高的80%到90%"
LAYOUT = f"标题移上，脸居中；{HAND}；{STRIP}；底部留给界面"


class CopyClearance(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(SCRIPT.with_name("scene_examples.json").read_bytes())["poster"]
        self.plan["shots"][1]["framing"] = LAYOUT

    def cli(self, code=0, *, plain=False):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "两版海报.json"
            original = json.dumps(self.plan, ensure_ascii=False).encode()
            path.write_bytes(original)
            args = [] if plain else ["--json"]
            result = subprocess.run([sys.executable, "-B", SCRIPT, "--plan", path, *args],
                                    cwd=folder, capture_output=True, encoding="utf-8", timeout=60)
            self.assertEqual(path.read_bytes(), original)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout[:300])
        if plain:
            return result.stdout
        data = json.loads(result.stdout)
        self.assertIs(data["submitted"], False)
        self.assertIs(data["visual_pass"], False)
        if code:
            self.assertEqual(data["status"], "hold")
            self.assertNotIn("shots", data)
            return data["reason"]
        self.assertEqual(data["status"], "plan_only")
        self.assertEqual([x["fields"]["capture_profile"]["framing"] for x in data["shots"]],
                         [x["framing"] for x in self.plan["shots"]])
        self.assertEqual(data["shots"][1]["fields"]["edit_scope"]["preserve"], self.plan["locks"])

    def test_protected_hand_intersects_full_width_band(self):
        reason = self.cli(2)
        for term in ("第 2 镜", "前景持票手", "副标净区", "画高", "80%", "84%", "未验图"):
            self.assertIn(term, reason)
        self.assertEqual(reason.count("？"), 1)
        output = self.cli(2, plain=True)
        self.assertIn(reason, output)
        self.assertNotIn("H｜", output)

    def test_permission_to_adapt_is_not_a_revised_position(self):
        guide = SCRIPT.parents[1] / "skills/framecraft/references/routing-matrix.md"
        layout = f"{HAND}；{STRIP}"
        self.assertIn(layout, guide.read_text(encoding="utf-8"))
        self.plan["locks"]["geometry"] = "文字区避开人手"
        self.plan["brief"] += "允许调整，但先确认调整哪处。"
        self.plan["shots"][1]["framing"] = layout
        reason = self.cli(2)
        self.assertEqual(reason.count("？"), 1)
        self.assertIn("未改构图", reason)

    def test_independent_horizontal_design_with_a_vertical_strip(self):
        self.plan["brief"] = "车票海报做横竖两版，文字区避开票面商标，原字不变。"
        self.plan["locks"]["geometry"] = "文字区避开商标"
        self.plan["shots"][0]["framing"] = "标题净区纵贯全高，位于画宽的0%至15.5%；商标位于画宽的14%至25%"
        reason = self.cli(2)
        for term in ("第 1 镜", "商标", "画宽", "14%", "15.5%"):
            self.assertIn(term, reason)

    def test_proposed_and_touching_positions_do_not_overlap(self):
        for extent in ("62%到78%", "64%到80%", "90%到100%"):
            with self.subTest(extent=extent):
                self.plan["shots"][1]["framing"] = LAYOUT.replace("68%到84%", extent)
                self.cli()
        self.assertIn("回声  A", self.cli(plain=True))

    def test_no_inference_from_incomplete_or_noncurrent_designs(self):
        for layout in (LAYOUT.replace("全宽", "右半宽"), LAYOUT.replace("横跨全宽，", ""),
                       LAYOUT.replace("横跨全宽，位于画高", "纵贯全高，位于画宽"),
                       LAYOUT.replace("84%", "104%"), LAYOUT.replace("68%到84%", "84%到68%"),
                       LAYOUT + "；" + HAND, LAYOUT.replace("68%到84%", "82%到82%"),
                       LAYOUT.replace("前景持票手", "前景持票手不"), f"原字「{LAYOUT}」",
                       "旧版；" + LAYOUT, LAYOUT + "；以上是反例"):
            with self.subTest(layout=layout):
                self.plan["shots"][1]["framing"] = layout
                self.cli()

    def test_only_the_bound_lock_and_this_shot_can_trigger(self):
        for lock in ("脸和票边完整", "文字区避开脸", "不要求文字区避开人手", "原字「文字区避开人手」"):
            with self.subTest(lock=lock):
                self.plan["locks"]["geometry"] = lock
                self.cli()
        self.plan["locks"]["geometry"] = "文字区避开人手"
        self.plan["shots"][0]["framing"] = HAND
        self.plan["shots"][1]["framing"] = STRIP
        self.cli()
