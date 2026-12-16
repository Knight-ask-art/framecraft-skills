"""Opt-in local FFmpeg tests. Only small synthetic media, in a disposable folder."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).with_name("roughcut_qc.py").resolve()
NORMALIZE = ["--normalize", "--canvas", "320x180", "--fps", "25"]


def call(*args, env=None, cwd=None):
    return subprocess.run([sys.executable, "-B", str(CLI), *args], cwd=cwd, env=env,
                          capture_output=True, encoding="utf-8", timeout=60)


class Logic(unittest.TestCase):
    def test_self_test_and_missing_binary(self):
        empty = dict(os.environ, PATH="")
        result = call("--self-test", env=empty)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["media"], "unavailable")
        for cmd in (["probe", "a.mp4"], ["verify", "a.mp4"],
                    ["concat", "a.mp4", "b.mp4", "-o", "dest.mp4"]):
            p = call(*cmd, env=empty)
            self.assertEqual(p.returncode, 2)
            self.assertIn("missing ffprobe", json.loads(p.stdout)["reason"])


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "media tools unavailable")
class Media(unittest.TestCase):
    @classmethod
    def ff(cls, *args):
        return subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-nostdin", "-n", *args],
                              cwd=cls.root, stdin=subprocess.DEVNULL, check=True,
                              stdout=subprocess.PIPE, timeout=60).stdout

    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="roughcut-test-")
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name).resolve()
        folder = cls.root / "门 店"
        folder.mkdir()
        cls.first = folder / "蓝 '一.mp4"
        cls.second = folder / "红.mp4"
        cls.edits = folder / "剪辑.json"
        cls.edits.write_bytes(json.dumps([cls.first.name, cls.second.name], ensure_ascii=False).encode("utf-8"))
        color = "color=red:s=320x180:r=25:d=1"
        tone = "sine=frequency=777:sample_rate=48000:duration=1"
        for c, path in (("blue", cls.first), ("red", cls.second)):
            cls.ff("-f", "lavfi", "-i", color.replace("red", c), "-c:v", "libx264", path)
        cls.ff("-i", cls.second, "-c", "copy", "-video_track_timescale", "90000", "clock.mp4")
        cls.ff("-f", "lavfi", "-i", "color=green:s=180x320:r=24:d=1", "-c:v", "libx264", "vertical.mp4")
        for name, source in [("tone", tone), ("silent", "anullsrc=r=48000:cl=stereo:d=1"), ("edges", tone)]:
            effects = []
            if name == "edges":
                when = "enable='lt(t,0.32)+gte(t,0.68)'"
                effects = ["-vf", "drawbox=w=iw:h=ih:color=black:t=fill:" + when, "-af", "volume=0:" + when]
            cls.ff("-f", "lavfi", "-i", color, "-f", "lavfi", "-i", source, *effects,
                   "-c:v", "libx264", "-c:a", "aac", name + ".mp4")
        # 45 complete AAC packets, no edit list or negative timestamp. Not typical AAC priming.
        cls.ff("-f", "lavfi", "-i", tone[:-1] + "0.938667", "-c:a", "aac", "-use_editlist", "0", "sound.m4a")
        cls.ff("-f", "lavfi", "-i", color[:-1] + "0.96", "-i", "sound.m4a",
               "-c:v", "libx264", "-c:a", "copy", "aligned.mp4")

    def cli(self, *args, code=0):
        result = call(*args, cwd=self.root)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return json.loads(result.stdout)

    def test_probe_verify_and_mismatch(self):
        data = self.cli("probe", "tone.mp4")
        self.assertEqual((data["width"], data["height"], data["fps"], data["duration_s"]), (320, 180, 25, 1))
        self.assertTrue(data["audio_present"])
        check = self.cli("verify", "tone.mp4", "--expect-duration", "2", "--expect-size", "180x320",
                         "--expect-fps", "24", "--expect-audio", "absent", code=1)
        self.assertEqual(len(check["unmet_expectations"]), 4)
        self.assertEqual(check["loudness"]["state"], "measured")
        self.assertAlmostEqual(check["loudness"]["integrated_lufs"], -21.5, delta=1)
        mute = self.cli("verify", self.first, "--expect-audio", "absent")
        self.assertEqual(mute["loudness"]["state"], "no_audio")
        self.assertEqual(mute["review"], [])

    def test_edges_are_review_not_failure(self):
        data = self.cli("verify", "edges.mp4")
        self.assertEqual(data["status"], "review")
        self.assertCountEqual(data["review"], ["black_start", "black_end", "silence_start", "silence_end"])
        self.assertEqual(len(data["intervals"]), 4)
        self.assertAlmostEqual(data["intervals"][0]["end_s"], 0.32, delta=0.04)

    def test_manifest_order_and_copy(self):
        cmd = ["concat", "--manifest", self.edits, "-o", "joined.mp4"]
        initial = set(self.root.rglob("*"))
        preview = self.cli(*cmd)
        self.assertEqual(set(self.root.rglob("*")), initial)
        self.assertTrue(preview["dry_run"])
        self.assertIsInstance(preview["argv"], list)
        self.assertIn("-n", preview["argv"])
        self.assertIn("copy", preview["argv"])
        self.assertEqual([x["path"] for x in preview["inputs"]], [str(self.first), str(self.second)])
        rendered = self.cli(*cmd, "--execute")
        self.assertEqual(rendered["mode"], "stream_copy")
        self.assertEqual(rendered["postcheck"]["frames"], 50)
        self.assertEqual(rendered["postcheck"]["duration_s"], 2)

        def decoded(path):
            output = self.ff("-i", path, "-map", "0:v", "-f", "framemd5", "-")
            return [s.split(b",")[-1] for s in output.splitlines() if not s.startswith(b"#")]

        self.assertEqual(decoded("joined.mp4"), decoded(self.first) + decoded(self.second))

    def test_manifest_rejections(self):
        bad = self.root / "bad.json"
        for record in ({"files": []}, ["tone.mp4", 1], ["tone.mp4", "https://invalid.example/test.mp4"],
                       ["tone.mp4", "multi\nline.mp4"], ["tone.mp4", "tone.mp4", ""]):
            bad.write_bytes(json.dumps(record).encode("utf-8"))
            self.cli("concat", "--manifest", bad, "-o", "never.mp4", "--execute", code=2)
        self.cli("concat", "--manifest", self.first, "-o", "never.mp4", code=2)
        self.cli("concat", "--manifest", self.edits, self.first, "-o", "never.mp4", code=2)
        self.cli("concat", "--manifest", self.edits, "-o", "never.mov", code=2)
        self.assertFalse((self.root / "never.mp4").exists())

    def test_no_overwrite_input_alias_or_existing(self):
        existing = self.root / "existing.mp4"
        existing.write_bytes(b"keep me")
        alias = self.root / "alias.mp4"
        os.link(self.first, alias)
        before = hashlib.sha256(self.first.read_bytes()).digest()
        for path in (existing, alias, self.first):
            denied = self.cli("concat", "--manifest", self.edits, "-o", path, "--execute", code=2)
            self.assertIn("exists", denied["reason"])
        self.assertEqual(existing.read_bytes(), b"keep me")
        self.assertEqual(hashlib.sha256(self.first.read_bytes()).digest(), before)

    def test_audio_packet_alignment(self):
        held = self.cli("concat", "tone.mp4", "tone.mp4", "-o", "unsafe.mp4", "--execute", code=2)
        self.assertIn("priming", held["reason"])
        self.assertFalse((self.root / "unsafe.mp4").exists())
        result = self.cli("concat", "aligned.mp4", "aligned.mp4", "-o", "safe.mp4", "--execute")
        self.assertEqual(result["mode"], "stream_copy")
        self.assertEqual(result["postcheck"]["frames"], 48)
        self.assertAlmostEqual(result["postcheck"]["audio_duration_s"], 1.92, places=4)

    def test_clock_and_canvas_mismatch(self):
        for other in ("clock.mp4", "vertical.mp4"):
            self.cli("concat", self.first, other, "-o", "conflict.mp4", "--execute", code=2)
        self.assertFalse((self.root / "conflict.mp4").exists())
        self.cli("concat", self.first, "vertical.mp4", "--normalize", "-o", "missing.mp4", code=2)
        ready = self.cli("concat", self.first, "vertical.mp4", "--normalize", "--canvas", "320x180",
                         "--fps", "30000/1001", "-o", "fit.mp4", "--execute")
        self.assertEqual(ready["postcheck"]["fps_fraction"], "30000/1001")
        self.assertEqual(ready["postcheck"]["frames"], 60)
        self.assertFalse(ready["postcheck"]["audio_present"])

    def test_mixed_audio_requires_opt_in(self):
        cmd = ["concat", "tone.mp4", self.first, *NORMALIZE, "-o", "mixed.mp4"]
        self.cli(*cmd, "--execute", code=2)
        self.assertFalse((self.root / "mixed.mp4").exists())
        data = self.cli(*cmd, "--fill-silence", "--execute")
        self.assertEqual(data["silent_fill_clips"], [2])
        self.assertIn("silence_end", data["postcheck"]["review"])
        self.assertEqual(data["postcheck"]["channels"], 2)

    def test_lufs_explicit_and_postchecked(self):
        cmd = ["concat", "tone.mp4", "tone.mp4", *NORMALIZE, "-o", "level.mp4"]
        self.assertNotIn("loudnorm", " ".join(self.cli(*cmd, "--dry-run")["argv"]))
        data = self.cli(*cmd, "--lufs", "-14", "--execute")
        meter = data["postcheck"]["loudness"]
        self.assertAlmostEqual(meter["integrated_lufs"], -14, delta=1)
        self.assertLessEqual(meter["true_peak_dbtp"], -1)
        silent = self.cli("concat", "silent.mp4", "silent.mp4", *NORMALIZE, "--lufs", "-14",
                          "-o", "unmeasurable.mp4", "--execute", code=2)
        self.assertIn("omit --lufs", silent["reason"])
        self.assertFalse((self.root / "unmeasurable.mp4").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
