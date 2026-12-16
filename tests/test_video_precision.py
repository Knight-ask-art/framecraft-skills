"""Display measured cuts faithfully; do not retime the source or imply model fidelity."""
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


COMPILER = Path(__file__).resolve().parents[1] / "skills/video-prompt-reverse/scripts/compile_prompt.py"


class VideoPrecision(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.frame = self.root / "frame.png"
        Image.new("RGB", (16, 9), "red").save(self.frame)

    def export(self, spans, *, mode="t2v", fps=None, authored=False, transition=None):
        # These files stand in for selected evidence, not a second probe test.
        shots, frames = [], []
        for i, (start, end) in enumerate(spans, 1):
            sid, eid = f"S{i:02}", f"E{i:02}"
            shots.append(dict(id=sid, start=start, end=end, shot_size="全景", camera_angle="平视",
                              composition="满幅", opening_frame=eid, ending_frame="静止",
                              subject_action="保持", expression_change="", motion_trajectory="无",
                              camera_motion="固定", camera_speed="无", sound_and_music="无",
                              transition_in="切入", transition_out="切出", confidence=1,
                              evidence_timestamps=[start]))
            frames.append(dict(id=eid, shot_id=sid, timestamp=start, role="opening",
                               caption_zh="色卡", caption_en="card", path=str(self.frame)))
            if mode == "flf2v":
                frames.append(dict(frames[-1], id=f"L{i:02}", role="ending", timestamp=(start + end) / 2))
        if transition is not None:
            frames.append(dict(frames[-1], id="T01", role="transition", timestamp=transition))
        source = dict(sha256="a" * 64, duration_seconds=spans[-1][1], fps=fps)
        spec = dict(schema_version="1.3", source=source, intent={}, shots=shots, visual_evidence=frames,
                    english_prompt=dict(positive="Hold and cut.", negative=""), uncertainties=[],
                    negative_constraints=dict.fromkeys(("identity", "anatomy", "wardrobe_props", "environment",
                                                        "motion_physics", "camera_editing", "rendering"), []))
        spec["global"] = {}
        if authored:
            spec.update(chinese_prompt={"positive": "按原稿切。"}, target_prompts={"generic": "保留原节奏。"})
        path = self.root / "spec.json"
        path.write_text(json.dumps(spec), encoding="utf-8")
        out = Path(tempfile.mkdtemp(dir=self.root))
        proc = subprocess.run([sys.executable, "-B", str(COMPILER), str(path), "--mode", mode,
                               "--target", "generic", "--output-dir", str(out)],
                              capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual((out / "generation_spec.json").read_bytes(), path.read_bytes())
        plan = json.loads((out / "generation_plan.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["duration_seconds"], spans[-1][1])
        if mode != "t2v":
            self.assertEqual([k["first_timestamp"] for k in plan["keyframes"]], [s for s, _ in spans])
        return {p.name: p.read_text(encoding="utf-8") for p in out.iterdir() if p.suffix in (".md", ".txt")}

    def check_times(self, package, times):
        rows = package["timeline.md"].splitlines()[2:]
        self.assertEqual(len(rows), len(times))
        for i, ((start, end), row) in enumerate(zip(times, rows), 1):
            span = Decimal(end) - Decimal(start)
            self.assertGreater(span, 0)
            self.assertIn(f"| S{i:02} | {start}-{end}s / {span:f}s |", row)
            self.assertIn("入：切入；出：切出", row)
            for name in ("prompt_native.txt", "prompt_zh.txt"):
                self.assertIn(f"[S{i:02}｜{start}-{end}秒]", package[name])
                self.assertIn(f"约 {times[-1][1]} 秒", package[name])

    def test_one_frame_insert_keeps_one_shared_cut_on_every_copy_surface(self):
        for mode in ("t2v", "i2v"):
            with self.subTest(mode=mode):
                out = self.export([(0, .5), (.5, 121 / 240), (121 / 240, 1)], mode=mode, fps=240)
                self.check_times(out, [("0.000000", "0.500000"), ("0.500000", "0.504167"),
                                       ("0.504167", "1.000000")])
                self.assertIn("E03 | S03 | 0.504167s | opening", out["evidence_gallery.md"])

    def test_short_source_and_adjacent_submillisecond_frames_need_no_fps_guess(self):
        self.check_times(self.export([(0, .000375), (.000375, .000625)], mode="flf2v"),
                         [("0.000000", "0.000375"), ("0.000375", "0.000625")])
        self.check_times(self.export([(0, 7e-9)]), [("0.00000000000", "0.00000000700")])

    def test_narrow_edit_gap_is_not_a_shared_boundary_and_long_shots_still_have_cuts(self):
        self.check_times(self.export([(0, .501), (.502, 2)]),
                         [("0.000000", "0.501000"), ("0.502000", "2.000000")])
        self.check_times(self.export([(0, 121 / 240), (121 / 240, 1)], fps=240),
                         [("0.000000", "0.504167"), ("0.504167", "1.000000")])

    def test_distinct_evidence_roles_do_not_merge_into_a_single_millisecond(self):
        out = self.export([(0, 4)], transition=.0003)
        self.assertIn("E01 | S01 | 0.000000s | opening", out["evidence_gallery.md"])
        self.assertIn("T01 | S01 | 0.000300s | transition", out["evidence_gallery.md"])

    def test_tiny_numbers_and_large_integer_endpoints_stay_distinct(self):
        out = self.export([(0, 1e-90)])
        self.assertIn("[S01｜0-1e-90秒]", out["prompt_zh.txt"])
        self.assertIn("0-1e-90s / 1e-90s", out["timeline.md"])
        self.check_times(self.export([(2**53 + 2, 2**53 + 3)]),
                         [("9007199254740994.00", "9007199254740995.00")])

    def test_ordinary_timing_and_authored_copy_are_not_rewritten(self):
        self.check_times(self.export([(0, 13 / 24), (13 / 24, 1)], fps=24),
                         [("0.00", "0.54"), ("0.54", "1.00")])
        out = self.export([(0, .004)], authored=True)
        self.assertEqual(out["prompt_native.txt"], "保留原节奏。\n")
        self.assertEqual(out["prompt_zh.txt"], "中文正面提示词\n\n按原稿切。\n")
        self.assertEqual(out["prompt_en.txt"], "English Positive Prompt\n\nHold and cut.\n")
        self.assertIn("0.000000-0.004000s / 0.004000s", out["timeline.md"])


if __name__ == "__main__":
    unittest.main()
