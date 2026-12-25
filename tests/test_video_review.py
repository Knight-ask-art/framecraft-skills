"""Offline checks for local evidence extraction and accounting."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
PROBE = SKILLS / "video-prompt-reverse/scripts/probe_video.py"
window = runpy.run_path(str(PROBE))["review_window"]
summarize = runpy.run_path(str(SKILLS / "video-roughcut-qc/scripts/usage_ledger.py"))["summarize"]


class ReviewRoutes(unittest.TestCase):
    def test_motion_and_return_review_do_not_reinstate_old_defaults(self):
        def read(path):
            return (SKILLS / path).read_text(encoding="utf-8")

        action = read("action-choreography/references/fight-design.md")
        self.assertIn("可见的动机", action)
        self.assertIn("新归属", action)
        self.assertNotIn("砍掉看不清的碎手活", action)
        self.assertIn("谁能跟上", read("storyboard-director/references/shot-cards.md"))
        self.assertIn("音乐分轨", read("cinematic-sound/references/score.md"))
        motion = read("kling-video/references/18-motion-and-continuity.md")
        self.assertIn("普通参考数组与显式首尾字段", motion)
        self.assertIn("不重试、换线或降低规格", motion)
        qc = read("video-roughcut-qc/references/qc-standards.md")
        for doc in (qc, motion, read("framecraft/references/video-audio-core.md")):
            self.assertIn("最后 12–24 帧", doc)
            self.assertNotIn("延帧补齐", doc)
            self.assertNotIn("裁净延帧", doc)
        self.assertIn("若重叠则报缺口", qc)
        for flag in ("--frame-range", "--tail-frames"):
            self.assertIn(flag, qc)
            self.assertIn(flag, read("video-prompt-reverse/SKILL.md"))


class ReviewWindow(unittest.TestCase):
    def test_no_silent_thinning_or_wraparound(self):
        self.assertIsNone(window(60, None, None, 12))
        self.assertEqual(window(60, [24, 36], None, 12), range(24, 36))
        self.assertEqual(window(5, None, 24, 24), range(5))
        self.assertEqual(window(60, None, 12, 12), range(48, 60))
        for bounds, tail in [([-1, 2], None), ([4, 4], None), ([0, 61], None),
                             ([2, 15], None), (None, -1), (None, 0), (None, 13)]:
            with self.subTest(bounds=bounds, tail=tail), self.assertRaises(ValueError):
                window(60, bounds, tail, 12)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
    def test_range_matches_tail_across_a_flash(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            video = root / "sample.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "color=black:s=160x90:r=10:d=1", "-vf",
                            "drawbox=color=white:t=fill:enable=eq(n\\,8),setsar=1",
                            "-c:v", "mpeg4", str(video)], check=True)
            results = []
            for flag in (["--frame-range", "7", "10"], ["--tail-frames", "3"]):
                target = root / flag[0]
                subprocess.run([sys.executable, str(PROBE), str(video), "--output-dir",
                                str(target), *flag], check=True, stdout=subprocess.PIPE)
                report = json.loads((target / "video_manifest.json").read_text(encoding="utf-8"))
                self.assertEqual(report["sampling"]["frame_range"], [7, 10])
                self.assertEqual(report["sampling"]["decoded_frame_count"], 10)
                frames = report["frames"]
                self.assertEqual([f["source_index"] for f in frames], [7, 8, 9])
                self.assertEqual([round(f["timestamp"], 3) for f in frames], [.7, .8, .9])
                self.assertNotEqual(frames[0]["sha256"], frames[1]["sha256"])
                results.append([f["sha256"] for f in frames])
            self.assertEqual(*results)


class UsageLedger(unittest.TestCase):
    def test_documented_example_and_failed_charge(self):
        doc = (SKILLS / "video-roughcut-qc/references/usage-ledger.md").read_text(encoding="utf-8")
        ledger = json.loads(doc.split("```json")[1].split("```")[0])
        report = summarize(ledger)
        self.assertEqual(report["asset_sources"], ["c"])
        self.assertEqual(report["batch_utilization"], .4)
        self.assertEqual(report["selected_utilization"], .8)
        self.assertEqual(report["completed_quote"], 4)
        self.assertEqual(report["unsettled"], ["b"])
        self.assertIsNone(report["cost_per_used_second"])
        ledger["attempts"][1]["net_paid"] = 1
        self.assertEqual(summarize(ledger)["cost_per_used_second"], 1.25)

    def test_zero_usage_pending_and_inconsistent_inputs(self):
        clip = dict(id="cut", status="completed", source_s="10/24", used_s=0, net_paid=1)
        ledger = dict(currency="CNY", attempts=[clip])
        self.assertIsNone(summarize(ledger)["cost_per_used_second"])
        self.assertIsNone(summarize(ledger)["selected_utilization"])
        self.assertIsNone(summarize(dict(currency="CNY", attempts=[
            dict(id="open", status="pending", net_paid=0)]))["net_paid"])
        for change in [dict(used_s=.5), dict(status="failed"), dict(currency="USD"),
                       dict(source_s=True), dict(net_paid=-1), dict(used_s="nan")]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                summarize(dict(ledger, attempts=[dict(clip, **change)]))
        with self.assertRaises(ValueError):
            summarize(dict(ledger, attempts=[clip, clip]))
