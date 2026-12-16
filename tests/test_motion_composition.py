"""Exercise the actual prompt export, not synthetic image or video quality."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


SCRIPT = Path(__file__).resolve().parents[1] / "skills/video-prompt-reverse/scripts/compile_prompt.py"
LAYOUT = "推进全程人物锁画右，视线左上留空，抬眼后帽檐不能裁掉"
SHARED = "地面反光保持在路缘内"


class MotionComposition(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        evidence = []
        for index, (role, caption) in enumerate([
            ("opening", "行人停步"), ("extraction_only", "仅供看图的黄铜面具与水彩色块"),
            ("ending", "行人抬眼"),
        ], 1):
            # Distinct local files stand in for frames; no pixels are analyzed.
            path = self.root / f"查阅 {index}.png"
            Image.new("RGB", (90, 160), (40 * index, 50, 60)).save(path)
            evidence.append(dict(id=f"E0{index}", shot_id="S01", timestamp=(index - 1) * 1.75,
                                 path=str(path), role=role, caption_zh=caption, caption_en=role))
        self.shot = dict(
            id="S01", start=0, end=4, shot_size="中近景", camera_angle="平视",
            composition=LAYOUT, opening_frame="E01", ending_frame="E03", subject_action="缓慢抬头",
            motion_trajectory="脚下不动", expression_change="", camera_motion="匀速推近",
            camera_speed="先慢后停", transition_in="cut", transition_out="cut",
            sound_and_music="雨声", confidence=0.9, evidence_timestamps=[0, 3.5],
        )
        self.spec = {
            "schema_version": "1.3", "source": {"sha256": "a" * 64, "duration_seconds": 4,
                                                "width": 90, "height": 160},
            "intent": {"task_mode": "recreate", "content_policy": "transform-only"},
            "global": {"continuity_invariants": [SHARED], "visual_style": "铅笔笔触",
                       "identity_anchors": ["左颧雀斑"], "wardrobe_material_anchors": ["红围巾"]},
            "shots": [self.shot], "visual_evidence": evidence,
            "negative_constraints": dict.fromkeys(("identity", "anatomy", "wardrobe_props", "environment",
                                                   "motion_physics", "camera_editing", "rendering"), []),
            "english_prompt": {"positive": "Push in. Stay screen right with headroom.", "negative": ""},
            "uncertainties": [],
        }

    def export(self, mode, target="kling"):
        spec = self.root / "逐镜记录.json"
        spec.write_text(json.dumps(self.spec, ensure_ascii=False), encoding="utf-8")
        out = Path(tempfile.mkdtemp(dir=self.root))
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(spec), "--target", target,
                                 "--mode", mode, "--output-dir", str(out)], cwd=self.root,
                                capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        return out

    def test_push_in_keeps_eyeline_and_hat_clearance_after_camera_motion(self):
        for mode in ("i2v", "flf2v"):
            with self.subTest(mode=mode):
                out = self.export(mode)
                self.assertIn(LAYOUT, (out / "timeline.md").read_text(encoding="utf-8"))
                for filename in ("prompt_zh.txt", "prompt_native.txt"):
                    text = (out / filename).read_text(encoding="utf-8")
                    self.assertIn("[S01｜0.00-4.00秒]", text)
                    self.assertIn(SHARED, text)
                    self.assertEqual(text.count(LAYOUT), 1)
                    self.assertLess(text.index("匀速推近，先慢后停"), text.index(LAYOUT))
                    self.assertLess(text.index(LAYOUT), text.index("行人抬眼"))
                    for unrelated in ("左颧雀斑", "铅笔笔触", "红围巾", "黄铜面具", "查阅"):
                        self.assertNotIn(unrelated, text)
                plan = json.loads((out / "generation_plan.json").read_text(encoding="utf-8"))
                self.assertEqual((plan["aspect_ratio"], plan["target"]), ("9:16", "kling"))
                keys = sorted(path.read_bytes() for path in (out / "keyframes").iterdir())
                expected = [1, 3] if mode == "flf2v" else [1]
                self.assertEqual(keys, sorted((self.root / f"查阅 {n}.png").read_bytes() for n in expected))

    def test_local_layout_does_not_spread_to_the_reverse_angle_or_repeat_a_global_lock(self):
        self.spec["intent"] = {}  # default recreate
        self.spec["source"]["duration_seconds"] = 8
        self.spec["shots"].append(dict(self.shot, id="S02", start=4, end=8, opening_frame="E04",
                                       ending_frame="演员离开", composition=" " + SHARED + " ",
                                       evidence_timestamps=[4]))
        first = self.spec["visual_evidence"][0]
        self.spec["visual_evidence"].append(dict(first, id="E04", shot_id="S02", timestamp=4))
        out = self.export("i2v", "seedance")
        text = (out / "prompt_native.txt").read_text(encoding="utf-8")
        left, right = text.split("[S02｜")
        self.assertIn(LAYOUT, left)
        self.assertNotIn(LAYOUT, right)
        self.assertEqual(text.count(SHARED), 1)

    def test_unreviewed_slots_are_not_resolved_as_composition(self):
        for layout in ("", "无法从视频可靠判断", "待确认。", "待核", "E02", "参考：“E02”。", "./layout.png"):
            with self.subTest(layout=layout):
                self.shot["composition"] = layout
                out = self.export("flf2v", "generic")
                text = (out / "prompt_native.txt").read_text(encoding="utf-8")
                self.assertNotIn("构图：", text)
                self.assertNotIn("黄铜面具", text)
                self.assertIn("匀速推近", text)

    def test_fraction_and_literal_type_survive_without_the_reference_path(self):
        for approved in ("转身前视线左上留 1/3，保留右侧原字「E02  A」",
                         "主角卡左 1/3；右边留出原字 “V  /II”", "上沿空出 1 /3，保留原字「A /B」"):
            with self.subTest(layout=approved):
                self.shot["composition"] = approved + "（参考：C:/docs/layout.png）"
                out = self.export("i2v")
                for name in ("prompt_native.txt", "prompt_zh.txt"):
                    text = (out / name).read_text(encoding="utf-8")
                    self.assertIn(approved, text)
                    self.assertNotIn("layout.png", text)
                    self.assertNotIn("黄铜面具", text)

    def test_do_not_rewrite_another_task_or_an_authored_copy_surface(self):
        for task in ("transfer", "repair", "optimize"):
            self.spec["intent"]["task_mode"] = task
            self.assertNotIn(LAYOUT, (self.export("i2v") / "prompt_zh.txt").read_text(encoding="utf-8"))
        self.spec["intent"]["task_mode"] = "recreate"
        self.assertEqual((self.export("t2v") / "prompt_zh.txt").read_text(encoding="utf-8").count(LAYOUT), 1)
        self.spec["chinese_prompt"] = {"positive_i2v": "只留获准的推近。"}
        self.spec["target_prompts"] = {"kling": {"native_prompt_i2v": "再慢一拍。"}}
        out = self.export("i2v")
        self.assertEqual((out / "prompt_zh.txt").read_text(encoding="utf-8"), "中文正面提示词\n\n只留获准的推近。\n")
        self.assertEqual((out / "prompt_native.txt").read_text(encoding="utf-8"), "再慢一拍。\n")
        english = self.spec["english_prompt"]["positive"]
        self.assertEqual((self.export("flf2v", "wan") / "prompt_native.txt").read_text(encoding="utf-8"),
                         english + "\n")


if __name__ == "__main__":
    unittest.main()
