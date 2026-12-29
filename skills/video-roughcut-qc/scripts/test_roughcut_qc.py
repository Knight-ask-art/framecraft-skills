"""Opt-in local FFmpeg tests. Only small synthetic media, in a disposable folder."""
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


CLI = Path(__file__).with_name("roughcut_qc.py").resolve()
NORMALIZE = ["--normalize", "--canvas", "320x180", "--fps", "25"]


def call(*args, env=None, cwd=None):
    return subprocess.run([sys.executable, "-B", str(CLI), *args], cwd=cwd, env=env,
                          capture_output=True, encoding="utf-8", timeout=60)


class Logic(unittest.TestCase):
    def test_audio_tail_clock_precision_and_decimal_fallback(self):
        spec = importlib.util.spec_from_file_location("roughcut_qc", CLI)
        qc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(qc)
        info = dict(duration_source="video", duration_s=1.0, audio_duration_s=0.95)
        video = dict(codec_type="video", time_base="1/10000000")
        audio = dict(codec_type="audio", time_base="1/48000", duration_ts=45600)
        streams = [audio, video]
        self.assertTrue(qc.audio_tail_matches(info, streams))  # no video ticks
        self.assertFalse(qc.audio_tail_matches(dict(info, audio_duration_s=None), streams))
        video["duration_ts"] = 10000004  # 1.0000004 rounds to 1.000000, but >50 ms apart
        self.assertFalse(qc.audio_tail_matches(info, streams))
        video["duration_ts"] = 9999996
        self.assertTrue(qc.audio_tail_matches(info, streams))
        audio["duration_ts"] = 45599  # contradicts reported 0.950000 by one sample
        with self.assertRaises(qc.Hold):
            qc.audio_tail_matches(info, streams)

    def test_stereo_peak_boundaries_and_incomplete_evidence(self):
        spec = importlib.util.spec_from_file_location("roughcut_qc", CLI)
        qc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(qc)
        info = dict(audio_present=True, channels=2, audio_duration_s=1, sample_rate_hz=48000)
        doc = dict(streams=[dict(codec_type="audio", channel_layout="stereo")])
        log = "".join("[Parsed_astats_3 @ 0xabc] " + s + "\n" for s in (
            "Channel: 1", "Peak level dB: -50.000000", "Channel: 2", "Peak level dB: -49.999999",
            "Overall", "Number of samples: 48000", "Number of NaNs: 0.000000", "Number of Infs: 0.000000"))
        report = qc.stereo_signal(log, info, doc)
        self.assertEqual(report["at_or_below_threshold"], ["left"])
        for bad in ("", log + log, log.replace("48000", "0"), log.replace("48000", "24000"),
                    log.replace("Channel: 2", "Channel: 1"), log.replace("-50.000000", "nan"),
                    log.replace("NaNs: 0", "NaNs: 1"), log.replace("Infs: 0", "Infs: 1")):
            with self.assertRaises(qc.Hold):
                qc.stereo_signal(bad, info, doc)
        with self.assertRaises(qc.Hold):
            qc.stereo_signal(log, info, dict(streams=[dict(codec_type="audio")]))
        row = "nb_samples=1024|channels=2|channel_layout=stereo\n"
        self.assertEqual(qc.stereo_frames([row, row], 2048), 2)
        for last in ("", row + row, row.replace("stereo", "unknown"), row.replace("channels=2", "channels=1"),
                     row.replace("1024", "1000")):
            with self.assertRaises(qc.Hold):
                qc.stereo_frames([row, last], 2048)

        def timed(pts, offset):
            return f"pts={pts}|duration=1024|pkt_pos={offset}|pkt_size=4096|sample_fmt=s16|" + row

        for last in ("", timed(-1, 5000), timed(0, 5000), timed(1025, 5000), timed(1024, 800),
                     timed(1024, 5000).replace("stereo", "unknown")):
            with self.assertRaises(qc.Hold):
                qc.stereo_frames([timed(0, 800), last], 2048, hashlib.sha256())

    def test_display_collision_retry_recognizes_exact_windows_filter_thread_error(self):
        spec = importlib.util.spec_from_file_location("roughcut_qc", CLI)
        qc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(qc)
        path = Path("conflict.mp4")
        info = dict(path=str(path), video_codec="h264", audio_present=False,
                    stream_rotation_ccw=90, width=320, height=180, fps=25,
                    sample_aspect_ratio="1:1", duration_s=1)
        decoded = subprocess.CompletedProcess([], 0, "frame=25\nprogress=end\n", "")
        for diagnostic in (
                "[vf#0:0 @ 0x123] Task finished with error code: -17 (File exists)",
                "[vf#0:0 @ 00000224ec5cefc0] Task finished with error: File exists\r\n"):
            with self.subTest(diagnostic=diagnostic), \
                    patch.object(qc, "probe", return_value=(info, {})), \
                    patch.object(qc, "run", side_effect=[qc.Hold("ffmpeg failed", diagnostic=diagnostic),
                                                       decoded]) as run, \
                    patch.object(qc, "scan_orientation", return_value=None) as scan:
                report = qc.verify(path, {"blackdetect"})
                self.assertIn("display_transform_unverified", report["review"])
                self.assertEqual(report["display"]["state"], "review")
                scan.assert_called_once_with(info, 90, 32 * 600 * 120)
                first, retry = (call.args[0] for call in run.call_args_list)
                self.assertEqual(retry[:10] + retry[12:], first)
                self.assertEqual(retry[10:12], ["-bsf:v", "h264_metadata=display_orientation=remove"])
                self.assertEqual(retry[retry.index("-i") + 1], str(path))
                self.assertEqual(retry[-3:], ["-f", "null", "-"])
        for codec, diagnostic in (
                ("h264", "File exists"),
                ("h264", "[out#0/null @ 0x123] Task finished with error: File exists"),
                ("h264", "[vf#0:0 @ 0x123] Task finished with error: File exists elsewhere"),
                ("hevc", "[vf#0:0 @ 0x123] Task finished with error: File exists")):
            with self.subTest(codec=codec, diagnostic=diagnostic), \
                    patch.object(qc, "probe", return_value=(dict(info, video_codec=codec), {})), \
                    patch.object(qc, "run", side_effect=qc.Hold("ffmpeg failed", diagnostic=diagnostic)) as run:
                with self.assertRaises(qc.Hold):
                    qc.verify(path, {"blackdetect"})
                self.assertEqual(run.call_count, 1)

    def test_parse_capabilities_accepts_ffmpeg_7_and_8_flag_widths(self):
        spec = importlib.util.spec_from_file_location("roughcut_qc", CLI)
        qc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(qc)
        legend = ("Filters:\n  T.. = Timeline support\n  .S. = Slice threading\n"
                  "  A = Audio input/output\n  V = Video input/output\n"
                  "  N = Dynamic number and/or type of input/output\n"
                  "  | = Source or sink filter\n  ------\n")
        ffmpeg7 = legend + (
            " TSC acompressor       A->A       Compress.\n"
            " ..S blackdetect        V->V       Detect.\n"
            " ... lut3d              V->V       Apply LUT.\n"
        )
        ffmpeg8 = legend + (
            " TS aap               AA->A      Apply affine projection.\n"
            " .. blackdetect       V->V       Detect black.\n"
            " .. colorspace        V->V       Convert colorspace.\n"
        )
        self.assertEqual(qc.parse_capabilities("-filters", ffmpeg7),
                         {"acompressor", "blackdetect", "lut3d"})
        self.assertEqual(qc.parse_capabilities("-filters", ffmpeg8),
                         {"aap", "blackdetect", "colorspace"})
        encoders = ("Encoders:\n  V..... = Video\n  A..... = Audio\n  S..... = Subtitle\n"
                    " .F.... = Frame-level multithreading\n  ------\n"
                    " V....D libx264              H.264\n"
                    " A....D aac                  AAC\n"
                    " V..... rawvideo             raw video\n")
        self.assertEqual(qc.parse_capabilities("-encoders", encoders),
                         {"libx264", "aac", "rawvideo"})
        with self.assertRaises(ValueError):
            qc.parse_capabilities("-formats", "Formats:\n")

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

    def test_probe_preflight_only_needs_ffprobe(self):
        spec = importlib.util.spec_from_file_location("roughcut_qc", CLI)
        qc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(qc)
        calls = []
        def which(name):
            calls.append(name)
            return name if name == "ffprobe" else None
        version = subprocess.CompletedProcess([], 0, stdout="ffprobe version test", stderr="")
        with patch.object(qc.shutil, "which", side_effect=which), patch.object(qc, "run", return_value=version), \
             patch.object(qc, "local", return_value=Path("a.mp4")), patch.object(qc, "probe", return_value=({}, {})):
            result = qc.cli(["probe", "a.mp4"])
            self.assertEqual(result["versions"], {"ffprobe": "ffprobe version test"})
            self.assertEqual(calls, ["ffprobe"])
            for cmd in (["verify", "a.mp4"], ["concat", "a.mp4", "b.mp4", "-o", "dest.mp4"]):
                with self.assertRaisesRegex(qc.Hold, "missing ffmpeg"):
                    qc.cli(cmd)

    def test_local_protocol_and_missing_output_parent(self):
        spec = importlib.util.spec_from_file_location("roughcut_qc", CLI)
        qc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(qc)
        for name in ("https://host/a.mp4", "file:a.mp4", "concat:a.mp4", "tcp:a.mp4",
                     "//host/share/a.mp4", '\\\\host\\share\\a.mp4', "multi\nline.mp4"):
            with self.subTest(name=name), self.assertRaisesRegex(qc.Hold, "use a local file"):
                qc.local(name)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaisesRegex(qc.Hold, "output parent folder does not exist") as err:
                qc.local(str(root / "missing" / "cut.mp4"), output=True)
            self.assertEqual(err.exception.report["parent"], str(root / "missing"))
            self.assertFalse((root / "missing").exists())
            if os.name == "nt":
                with self.assertRaisesRegex(qc.Hold, "use a local file"):
                    qc.local(str(root / "local.mp4:stream.mp4"))
            else:
                path = root / "01:02.mp4"
                path.touch()
                self.assertEqual(qc.local(path.name, base=root), path.resolve())
                self.assertEqual(qc.local(str(path)), path.resolve())

    def test_require_media_env_fails_when_tools_missing(self):
        required = dict(os.environ, PATH="", FRAMECRAFT_REQUIRE_MEDIA="1")
        for script, cls_name in (
            ("test_roughcut_qc.py", "Media"),
            ("test_roughcut_color.py", "Video"),
            ("test_roughcut_cadence.py", "Media"),
        ):
            with self.subTest(script=script):
                suite = Path(__file__).with_name(script)
                p = subprocess.run([sys.executable, "-B", str(suite), cls_name], capture_output=True,
                                   encoding="utf-8", env=required, timeout=60)
                self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertIn("FRAMECRAFT_REQUIRE_MEDIA=1", p.stdout + p.stderr)


def require_media_tools(reason="media tools unavailable"):
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return
    if os.environ.get("FRAMECRAFT_REQUIRE_MEDIA") == "1":
        raise AssertionError(f"FRAMECRAFT_REQUIRE_MEDIA=1 but {reason}")
    raise unittest.SkipTest(reason)


class Media(unittest.TestCase):
    @classmethod
    def ff(cls, *args):
        return subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-nostdin", "-n", *args],
                              cwd=cls.root, stdin=subprocess.DEVNULL, check=True,
                              stdout=subprocess.PIPE, timeout=60).stdout

    @classmethod
    def setUpClass(cls):
        require_media_tools()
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

    def test_half_frame_conversion_uses_video_clock_before_rounding(self):
        # 14/24 s = 17.5 frames at 30 fps. Rounded text 0.583333 gives
        # 17.49999, so the old plan expected 17 and rejected the correct cut.
        self.ff("-f", "lavfi", "-i", "color=blue:s=320x180:r=24",
                "-frames:v", "14", "-c:v", "libx264", "short.mp4")
        args = ["concat", "short.mp4", "tone.mp4", "short.mp4", "--normalize",
                "--canvas", "320x180", "--fps", "30", "--fill-silence", "-o", "cut30.mp4"]
        plan = self.cli(*args)
        self.assertEqual(plan["expected"]["frames"], 18 + 30 + 18)
        self.assertEqual(plan["silent_fill_clips"], [1, 3])
        self.assertEqual(" ".join(plan["argv"]).count("atrim=end_sample=28800"), 2)
        self.assertFalse((self.root / "cut30.mp4").exists())
        saved = self.cli(*args, "--execute")
        self.assertEqual(saved["expected"], plan["expected"])
        self.assertEqual(saved["postcheck"]["frames"], 66)
        raw = self.ff("-i", "cut30.mp4", "-an", "-pix_fmt", "rgb24", "-f", "rawvideo", "-")
        stride = 320 * 180 * 3
        self.assertEqual(len(raw), stride * 66)
        self.assertEqual([raw[i] > raw[i+2] for i in range(0, len(raw), stride)],
                         [False] * 18 + [True] * 30 + [False] * 18)

    def test_phone_display_and_orientation_of_both_shots(self):
        if b"-display_rotation" not in self.ff("-h", "full"):
            self.skipTest("need FFmpeg display-matrix fixture support")
        # The yellow corner distinguishes a correct turn from a mirror or a double turn.
        picture = ("color=blue:s=320x180:d=1:r=25,drawbox=0:0:160:180:color=red:t=fill,"
                   "drawbox=0:0:90:90:color=yellow:t=fill")
        self.ff("-f", "lavfi", "-i", picture, "-c:v", "libx264", "marker.mp4")
        names = ["左 '转.mp4", "右转.mp4"]
        for name, angle in zip(names, (90, -90)):
            self.ff("-display_rotation", str(angle), "-i", "marker.mp4", "-c", "copy", name)
            check = self.cli("verify", name, "--expect-size", "320x180", "--expect-display-size", "180x320")
            self.assertEqual(check["display"]["rotation_ccw"], angle)
            self.assertEqual(check["display"]["frames_checked"], 25)
        wrong = self.cli("verify", "marker.mp4", "--expect-display-size", "180x320", code=1)
        self.assertEqual(wrong["unmet_expectations"], {"display_size": [180, 320]})
        self.assertEqual(self.cli("verify", names[0], "--expect-size", "180x320", code=1)["status"], "mismatch")

        cmd = ["concat", *names, "-o", "竖版.mp4"]
        initial = set(self.root.rglob("*"))
        hashes = [hashlib.sha256((self.root / path).read_bytes()).digest() for path in names]
        self.cli(*cmd, "--execute", code=2)
        self.cli(*cmd, "--bake-rotation", "--execute", code=2)
        cmd.extend(["--normalize", "--canvas", "180x320", "--fps", "25"])
        self.cli(*cmd, "--execute", code=2)
        cmd.append("--bake-rotation")
        preview = self.cli(*cmd)
        self.assertEqual(preview["status"], "dry_run")
        self.assertEqual([x["display"]["rotation_ccw"] for x in preview["inputs"]], [90, -90])
        self.assertEqual(set(self.root.rglob("*")), initial)
        saved = self.cli(*cmd, "--execute")
        self.assertEqual(saved["status"], "written")
        self.assertEqual(saved["postcheck"]["display"],
                         dict(state="checked", rotation_ccw=0, dimensions=[180, 320], frames_checked=50))
        self.assertEqual(hashes, [hashlib.sha256((self.root / path).read_bytes()).digest() for path in names])
        raw = self.ff("-noautorotate", "-i", "竖版.mp4", "-pix_fmt", "rgb24", "-f", "rawvideo", "-")
        stride = 180 * 320 * 3
        self.assertEqual(len(raw), 50 * stride)
        red, yellow, blue = (1, 0, 0), (1, 1, 0), (0, 0, 1)
        for n in range(50):
            corners = []
            for y in (40, 280):
                for x in (45, 135):
                    pos = n * stride + (180 * y + x) * 3
                    corners.append(tuple(int(c > 128) for c in raw[pos:pos + 3]))
            expected = [blue, blue, yellow, red] if n < 25 else [red, yellow, blue, blue]
            self.assertEqual(corners, expected, n)

    def test_reflection_fractional_and_conflicting_turns_do_not_render(self):
        if b"-display_rotation" not in self.ff("-h", "full"):
            self.skipTest("need FFmpeg display-matrix fixture support")
        self.ff("-display_rotation", "90", "-display_hflip", "-i", self.first, "-c", "copy", "flip.mp4")
        self.ff("-display_rotation", "90.5", "-i", self.first, "-c", "copy", "almost.mp4")
        self.ff("-display_rotation", "90", "-i", self.first, "-c", "copy", "-bsf:v",
                "h264_metadata=display_orientation=insert:rotate=-90", "conflict.mp4")
        before = set(self.root.rglob("*"))
        for path in ("flip.mp4", "almost.mp4", "conflict.mp4"):
            self.assertIn("display_transform_unverified", self.cli("verify", path)["review"])
            self.cli("verify", path, "--expect-display-size", "180x320", code=2)
            for mode in ("--dry-run", "--execute"):
                held = self.cli("concat", self.second, path, *NORMALIZE, "--bake-rotation",
                                "-o", "uncertain.mp4", mode, code=2)
                self.assertEqual(held["clip"], 2)
        self.assertEqual(set(self.root.rglob("*")), before)

    def test_hidden_first_or_late_frame_transform_blocks_copy_and_normalize(self):
        self.ff("-i", self.second, "-c", "copy", "plain.mp4")
        self.ff("-i", self.second, "-c", "copy", "-bsf:v",
                "h264_metadata=display_orientation=insert:rotate=90", "hidden.mp4")
        (self.root / "delayed.txt").write_bytes(b"file 'plain.mp4'\nfile 'hidden.mp4'\n")
        self.ff("-f", "concat", "-safe", "1", "-i", "delayed.txt", "-c", "copy", "late.mp4")
        before = set(self.root.rglob("*"))
        for path in ("hidden.mp4", "late.mp4"):
            self.assertEqual(self.cli("probe", path)["stream_rotation_ccw"], 0)
            self.assertEqual(self.cli("verify", path)["display"]["state"], "review")
            for options in ([], NORMALIZE):
                for mode in ("--dry-run", "--execute"):
                    held = self.cli("concat", path, self.second, *options, "-o", "hidden-out.mp4", mode, code=2)
                    self.assertIn("unverified display", held["reason"])
        self.assertEqual(set(self.root.rglob("*")), before)

    def test_residual_rotation_on_real_staged_file_prevents_publication(self):
        if b"-display_rotation" not in self.ff("-h", "full"):
            self.skipTest("need FFmpeg display-matrix fixture support")
        spec = importlib.util.spec_from_file_location("roughcut_qc", CLI)
        qc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(qc)
        verify = qc.verify

        def add_residual_matrix(path, filters):
            # Exercise the actual postcheck with a bad encode, not a made-up report.
            modified = path.with_name("rotated.mp4")
            self.ff("-display_rotation", "90", "-i", path, "-c", "copy", modified)
            modified.replace(path)
            return verify(path, filters)

        before = set(self.root.rglob("*"))
        with patch.object(qc, "verify", add_residual_matrix), self.assertRaises(qc.Hold) as caught:
            qc.cli(["concat", str(self.first), str(self.second), "--execute", "-o", str(self.root / "bad-cut.mp4")])
        self.assertIn("display_transform", caught.exception.report["expected"])
        self.assertEqual(caught.exception.report["measured"]["display"]["rotation_ccw"], 90)
        self.assertEqual(set(self.root.rglob("*")), before)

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

    def test_stereo_signal_is_opt_in_not_track_presence_or_mix_loudness(self):
        # AAC on one side only; valid dual mono with a pause; low, nonzero right.
        for name, pan in (("only-left", "c0=c0|c1=0*c0"), ("only-right", "c0=0*c0|c1=c0"),
                          ("dual", "c0=c0|c1=c0,volume=0:enable='between(t,0.3,0.65)'"),
                          ("low-right", "c0=c0|c1=0.001*c0")):
            self.ff("-i", "tone.mp4", "-af", "pan=stereo|" + pan, "-c:v", "copy", "-c:a", "aac",
                    name + ".mp4")

        def snapshot():
            return {p: hashlib.sha256(p.read_bytes()).digest() for p in self.root.rglob("*") if p.is_file()}

        before = snapshot()
        flag = "--expect-stereo-signal"
        for name, side in (("only-left.mp4", "right"), ("only-right.mp4", "left")):
            old = self.cli("verify", name, "--expect-audio", "present")
            self.assertEqual((old["status"], old["channels"], old["review"]), ("measured", 2, []))
            self.assertNotIn("stereo_signal", old)
            checked = self.cli("verify", name, "--expect-audio", "present", flag, code=1)
            self.assertEqual(checked["status"], "mismatch")
            self.assertEqual(checked["loudness"], old["loudness"])
            self.assertEqual(set(checked["unmet_expectations"]), {"stereo_signal"})
            result = checked["stereo_signal"]
            self.assertGreater(result["frames_checked"], 0)
            self.assertEqual(result["at_or_below_threshold"], [side])
            self.assertIsNone(result["sides"][side]["sample_peak_dbfs"])
            self.assertTrue(result["sides"][side]["zero_peak"])
        low = self.cli("verify", "low-right.mp4", flag, code=1)["stereo_signal"]
        self.assertEqual(low["at_or_below_threshold"], ["right"])
        self.assertLess(low["sides"]["right"]["sample_peak_dbfs"], -50)
        both = self.cli("verify", "dual.mp4", flag)
        self.assertEqual(both["stereo_signal"]["state"], "compatible")
        self.assertTrue(any(e["kind"] == "silence" for e in both["intervals"]))
        silent = self.cli("verify", "silent.mp4", flag, code=1)["stereo_signal"]
        self.assertEqual(silent["at_or_below_threshold"], ["left", "right"])
        for name, reason in ((self.first, "no_audio"), ("tone.mp4", "not_two_channels")):
            self.assertEqual(self.cli("verify", name, flag, code=1)["stereo_signal"]["reason"], reason)
        self.assertEqual(self.cli("verify", self.first, "--expect-audio", "absent", flag, code=2)["status"],
                         "hold")
        self.assertEqual(snapshot(), before)

    def test_explicit_mono_window_loses_a_cue_despite_stereo_peaks_and_audible_bed(self):
        # Same 375 Hz ambience throughout. Only the 1500 Hz cue changes sign on R.
        flag = "--expect-mono-window"
        cue = [flag, "1.500", "1.750", "4"]
        for name, sign in (("same.mov", 1), ("opposite.mov", -1)):
            raw = bytearray(4 * 192000)
            for n in range(192000):
                a = round(4096 * math.sin(2 * math.pi * n / 128))
                c = round(8192 * math.sin(2 * math.pi * n / 32)) if 72000 <= n < 84000 else 0
                struct.pack_into("<hh", raw, 4 * n, a + c, a + sign * c)
            (self.root / "mix.pcm").write_bytes(raw)
            self.ff("-f", "lavfi", "-i", "color=blue:s=96x64:r=25:d=4", "-f", "s16le", "-ar", "48000",
                    "-channel_layout", "stereo", "-i", "mix.pcm", "-c:v", "libx264", "-c:a", "pcm_s16le", name)
            self.assertEqual(self.ff("-i", name, "-map", "0:a", "-f", "s16le", "-"), raw)
            args = ["verify", name, "--expect-audio", "present", "--expect-stereo-signal"]
            old = self.cli(*args)
            self.assertNotIn("mono_window", old)
            self.assertEqual((old["status"], old["intervals"], old["stereo_signal"]["state"]),
                             ("measured", [], "compatible"))
            new = self.cli(*args, *cue, code=int(sign < 0))
            self.assertEqual(new["stereo_signal"], old["stereo_signal"])
            self.assertEqual(new["loudness"], old["loudness"])
            window = new["mono_window"]
            self.assertEqual((window["start_sample"], window["end_sample_exclusive"]), (72000, 84000))
            self.assertAlmostEqual(window["loss_db"], 0 if sign > 0 else 6.989991, places=5)
            self.assertEqual(set(new["unmet_expectations"]), set() if sign > 0 else {"mono_window"})

        args = ["verify", "opposite.mov", flag]
        self.assertAlmostEqual(self.cli(*args, "0", "4", "1")["mono_window"]["loss_db"], 0.969101, places=5)
        self.assertEqual(self.cli(*args, "1.75", "2", "0")["mono_window"]["loss_db"], 0)
        self.assertEqual(self.cli(*args, "1.5", "1.75", "7")["status"], "measured")
        for invalid in (["1.5", "1.5", "1"], ["0.00001", "1", "1"], ["1", "4.1", "1"], ["1", "2", "nan"],
                        ["1", "2", "1", *cue], ["1", "2", "1", "--expect-audio", "absent"]):
            self.assertEqual(self.cli(*args, *invalid, code=2)["status"], "hold")
        self.ff("-ss", "0.25", "-i", "opposite.mov", "-c", "copy", "edited.mov")
        for name, pan in (("nothing.mov", "0*c0|c1=0*c0"), ("cancel.mov", "c0|c1=-1*c0")):
            self.ff("-i", "same.mov", "-af", "pan=stereo|c0=" + pan, "-c:v", "copy", "-c:a", "pcm_s16le", name)
        for name in ("edited.mov", "nothing.mov", "tone.mp4", self.first):
            self.assertEqual(self.cli("verify", name, *cue, code=2)["status"], "hold")
        null = self.cli("verify", "cancel.mov", *cue, code=1)["mono_window"]
        self.assertTrue(null["zero_fold"])
        self.assertIsNone(null["loss_db"])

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

    def test_normalize_includes_exact_50ms_audio_tails_but_not_one_sample_more(self):
        # A 1s shot with either a 50 ms short or a 50 ms long audio tail.
        def shot(samples):
            name = f"audio-{samples}.mov"
            self.ff("-i", self.second, "-f", "lavfi", "-i", "sine=duration=1.2:sample_rate=48000",
                    "-af", f"atrim=end_sample={samples}", "-c:v", "copy", "-c:a", "pcm_s16le",
                    "-movie_timescale", "48000", name)
            return name

        args = ["concat", shot(45600), shot(50400), *NORMALIZE, "-o", "tails.mp4"]
        plan = self.cli(*args)
        self.assertEqual([x["audio_duration_s"] for x in plan["inputs"]], [0.95, 1.05])
        data = self.cli(*args, "--execute")
        self.assertEqual(data["postcheck"]["frames"], 50)
        self.assertAlmostEqual(data["postcheck"]["audio_duration_s"], 2, delta=0.025)
        for samples in (45599, 50401):
            held = self.cli("concat", "tone.mp4", shot(samples), *NORMALIZE,
                            "-o", "outside.mp4", "--execute", code=2)
            self.assertIn(">50 ms", held["reason"])
            self.assertEqual(held["clip"], 2)
            self.assertFalse((self.root / "outside.mp4").exists())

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

    @unittest.skipIf(os.name == "nt", "colon filenames are invalid on Windows")
    def test_posix_colon_filename_probe_and_concat(self):
        path = self.root / "01:02.mp4"
        shutil.copyfile(self.second, path)
        self.assertEqual(self.cli("probe", path.name)["status"], "probed")
        result = self.cli("concat", path.name, path.name, "-o", "03:04.mp4", "--execute")
        self.assertEqual(result["status"], "written")
        self.assertTrue((self.root / "03:04.mp4").is_file())
        # Probe works with a PATH containing only the required binary.
        folder = self.root / "probe-only"
        folder.mkdir()
        (folder / "ffprobe").symlink_to(shutil.which("ffprobe"))
        p = call("probe", path.name, env=dict(os.environ, PATH=str(folder)), cwd=self.root)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(set(json.loads(p.stdout)["versions"]), {"ffprobe"})

    def test_lufs_explicit_and_postchecked(self):
        cmd = ["concat", "tone.mp4", "tone.mp4", *NORMALIZE, "-o", "level.mp4"]
        self.assertNotIn("loudnorm", " ".join(self.cli(*cmd, "--dry-run")["argv"]))
        for target in (-14, -16, -23):
            with self.subTest(target=target):
                args = [*cmd[:-1], f"level{target}.mp4", "--lufs", str(target)]
                preview = self.cli(*args)
                self.assertIn(f"loudnorm=I={target}:TP=-2", " ".join(preview["argv"]))
                self.assertIn(f"{target} LUFS", preview["loudness_target"])
                data = self.cli(*args, "--execute")
                self.assertEqual(preview["loudness_target"], data["loudness_target"])
                meter = data["postcheck"]["loudness"]
                self.assertAlmostEqual(meter["integrated_lufs"], target, delta=1)
                self.assertLessEqual(meter["true_peak_dbtp"], -1)
        silent = self.cli("concat", "silent.mp4", "silent.mp4", *NORMALIZE, "--lufs", "-14",
                          "-o", "unmeasurable.mp4", "--execute", code=2)
        self.assertIn("omit --lufs", silent["reason"])
        self.assertFalse((self.root / "unmeasurable.mp4").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
