"""Opt-in checks for verify --expect-cadence. No fixtures outside the temporary directory."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).with_name("roughcut_qc.py").resolve()
spec = importlib.util.spec_from_file_location("roughcut_qc", CLI)
qc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qc)


def verify(*args):
    return subprocess.run([sys.executable, "-B", str(CLI), "verify", *args],
                          capture_output=True, encoding="utf-8", timeout=60)


class Grid(unittest.TestCase):
    def setUp(self):
        self.start = 2**53 + 7  # float timestamps would conceal a one-tick error
        self.video = dict(time_base="1/1000", start_pts=self.start, nb_frames="4", duration_ts=160)
        self.rows = [f"pts={self.start + n}|duration=40\n" for n in (0, 40, 80, 120)]

    def grid(self, rows=None, rate="25", **changes):
        video = dict(self.video, **changes)
        return qc.cadence_grid(self.rows if rows is None else rows, video, int(video["nb_frames"]), qc.rate(rate))

    def test_incomplete_scan_never_reports_success_or_mismatch(self):
        for fields in [dict(time_base=None), dict(time_base="1/0"), dict(time_base="1/10"),
                       dict(start_pts=None), dict(start_pts=self.start + 1), dict(duration_ts=None),
                       dict(duration_ts=161), dict(nb_frames="2"), dict(nb_frames="2304001")]:
            with self.subTest(fields=fields), self.assertRaises(qc.Hold):
                self.grid(**fields)
        for row in ("pts=N/A|duration=40", "pts=120|duration=N/A", "pts=120|duration=0",
                    "best_effort_timestamp=120|duration=40", "x" * 256, self.rows[-2], self.rows[0]):
            with self.subTest(row=row), self.assertRaises(qc.Hold):
                self.grid(self.rows[:-1] + [row])
        for rows in ([], self.rows[:3], self.rows + self.rows, [self.rows[0], self.rows[2]]):
            with self.assertRaises(qc.Hold):
                self.grid(rows)

    def test_drop_tick_jitter_and_tail(self):
        self.assertEqual(self.grid()["state"], "compatible")
        jump = self.grid(self.rows[:1] + self.rows[2:], nb_frames="3")
        self.assertEqual(jump["first_mismatch"]["duration_ticks"], 80)
        jitter = self.rows.copy()
        jitter[2] = f"pts={self.start + 81}|duration=39"
        self.assertEqual(self.grid(jitter)["first_mismatch"]["frame"], 2)
        short = self.rows[:-1] + [f"pts={self.start + 120}|duration=30"]
        tail = self.grid(short, duration_ts=150)
        self.assertEqual(tail["first_mismatch"], dict(frame=4, start_s=0.12, duration_ticks=30))

    def test_rational_clock_does_not_allow_cumulative_drift(self):
        # All gaps are 33 or 34 ticks; the first three short steps already drift a full tick.
        rows = [f"pts={self.start + n}|duration=33" for n in (0, 33, 66, 99, 133, 167)]
        drift = self.grid(rows, "30000/1001", nb_frames="6", duration_ts=200)
        self.assertEqual(drift["first_mismatch"]["frame"], 3)
        # Last sample and track end may be quantized separately, never by two ticks.
        film = [f"pts={self.start + n}|duration=41" for n in (0, 42, 83, 125)]
        result = self.grid(film, "24000/1001", duration_ts=167)
        self.assertEqual((result["last_duration_ticks"], result["last_interval_ticks"]), (41, 42))
        with self.assertRaises(qc.Hold):
            self.grid(film, "24000/1001", duration_ts=168)
        with self.assertRaises(qc.Hold):
            self.grid(film, "24000/1001", duration_ts=166)

    def test_rates_and_legacy_help(self):
        self.assertIn("avg_frame_rate", verify("--help").stdout)
        for rate in ("0", "-25", "121", "25/0", "nan"):
            result = verify("unused.mp4", "--expect-cadence", rate)
            self.assertEqual(result.returncode, 2)
            self.assertIn("1..120 fps", result.stderr)


def require_media_tools(reason="media tools unavailable"):
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return
    if os.environ.get("FRAMECRAFT_REQUIRE_MEDIA") == "1":
        raise AssertionError(f"FRAMECRAFT_REQUIRE_MEDIA=1 but {reason}")
    raise unittest.SkipTest(reason)


class Media(unittest.TestCase):
    def setUp(self):
        require_media_tools()
        temp = tempfile.TemporaryDirectory(prefix="cadence-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def ff(self, *args):
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", *args],
                       cwd=self.root, check=True, timeout=60)

    def facts(self, name):
        fields = "stream=avg_frame_rate,time_base,duration_ts,nb_frames:frame=pts,duration,pict_type"
        data = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                        "-show_entries", fields, "-of", "json", name],
                                       cwd=self.root, timeout=60)
        doc = json.loads(data)
        return doc["streams"][0], doc["frames"]

    def check(self, name, *args, code=0):
        result = verify(self.root / name, *args)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_same_picture_count_average_and_duration_different_presentations(self):
        self.ff("-f", "lavfi", "-i", "testsrc2=s=160x90:r=25:d=0.8", "-c:v", "libx264",
                "-bf", "0", "-video_track_timescale", "1000", "uniform.mp4")
        # Retimestamp the very same encoded pictures, including a 60-tick final sample.
        timing = "setts=pts='PTS-20*mod(N,2)':dts='DTS-20*mod(N,2)':duration='20+40*mod(N,2)'"
        self.ff("-i", "uniform.mp4", "-c", "copy", "-bsf:v", timing,
                "-video_track_timescale", "1000", "alternating.mp4")

        def files():
            return {p.name: hashlib.sha256(p.read_bytes()).digest() for p in self.root.iterdir()}

        before = files()
        for name, widths in [("uniform.mp4", [40] * 20), ("alternating.mp4", [20, 60] * 10)]:
            stream, frames = self.facts(name)
            self.assertEqual(stream, dict(avg_frame_rate="25/1", time_base="1/1000",
                                          duration_ts=800, nb_frames="20"))
            self.assertEqual([f["pts"] for f in frames], [sum(widths[:i]) for i in range(20)])
            self.assertEqual([f["duration"] for f in frames], widths)
            legacy = self.check(name, "--expect-fps", "25", "--expect-duration", "0.8")
            self.assertEqual(legacy["status"], "measured")
            self.assertNotIn("cadence", legacy)
        uniform = self.check("uniform.mp4", "--expect-cadence", "25")
        self.assertEqual(uniform["cadence"]["state"], "compatible")
        wrong = self.check("uniform.mp4", "--expect-fps", "24", "--expect-cadence", "25", code=1)
        self.assertEqual(wrong["unmet_expectations"], {"fps": "24"})
        bad = self.check("alternating.mp4", "--expect-fps", "25", "--expect-cadence", "25", code=1)
        self.assertEqual(bad["unmet_expectations"], {"cadence": "25"})
        self.assertEqual(bad["cadence"]["first_mismatch"], dict(frame=1, start_s=0, duration_ticks=20))
        self.assertEqual((bad["cadence"]["max_ticks"], bad["cadence"]["frames_checked"]), (60, 20))
        self.assertEqual(before, files())

    def test_b_frames_quantized_and_incomplete(self):
        self.ff("-f", "lavfi", "-i", "testsrc2=s=160x90:r=30000/1001:d=1", "-c:v", "libx264",
                "-bf", "3", "-video_track_timescale", "1000", "clock.mp4")
        stream, frames = self.facts("clock.mp4")
        self.assertIn("B", {frame["pict_type"] for frame in frames})
        self.assertEqual(stream["time_base"], "1/1000")
        grid = self.check("clock.mp4", "--expect-cadence", "30000/1001")["cadence"]
        self.assertEqual((grid["state"], grid["min_ticks"], grid["max_ticks"]), ("compatible", 33, 34))
        wrong = self.check("clock.mp4", "--expect-cadence", "25", code=1)
        self.assertEqual(wrong["status"], "mismatch")
        self.ff("-i", "clock.mp4", "-frames:v", "2", "-c:v", "libx264", "short.mp4")
        self.assertEqual(self.check("short.mp4", "--expect-cadence", "25", code=2)["status"], "hold")
        self.ff("-i", "clock.mp4", "-c", "copy", "no-count.mkv")
        self.assertNotIn("nb_frames", self.facts("no-count.mkv")[0])
        self.assertEqual(self.check("no-count.mkv", "--expect-cadence", "25", code=2)["status"], "hold")

    def test_quantized_tail_is_not_silently_accepted(self):
        self.ff("-f", "lavfi", "-i", "testsrc2=s=160x90:r=24000/1001:d=3", "-c:v", "libx264",
                "-video_track_timescale", "1000", "film.mp4")
        stream, frames = self.facts("film.mp4")
        check = self.check("film.mp4", "--expect-cadence", "24000/1001")
        last = frames[-1]
        if stream["duration_ts"] - last["pts"] != last["duration"]:
            self.assertEqual(check["status"], "review")
            self.assertIn("cadence_tail_rounding", check["review"])
        self.assertEqual(check["cadence"]["last_interval_ticks"], 42)
        self.assertEqual(check["cadence"]["last_duration_ticks"], last["duration"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
