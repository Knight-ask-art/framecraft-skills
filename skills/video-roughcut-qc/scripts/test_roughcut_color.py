"""Opt-in local synthetic fixtures for the tagged SDR path; no other skill needed."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import roughcut_qc as qc


def fixture(gray=True, size=17):
    lines = ["# Framecraft v1 BT709 RGB full", 'TITLE "fixture ' + ("1.000" if gray else "0.000") + '"',
             f"LUT_3D_SIZE {size}", "DOMAIN_MIN 0 0 0", "DOMAIN_MAX 1 1 1"]
    for b in range(size):
        for g in range(size):
            for r in range(size):
                y = (2126*r + 7152*g + 722*b) / 10000
                rgb = (y, y, y) if gray else (r, g, b)
                lines.append(" ".join(f"{x/(size-1):.9f}" for x in rgb))
    return ("\n".join(lines) + "\n").encode("utf-8")


class Logic(unittest.TestCase):
    def test_bad_format_count_range_curve_or_domain(self):
        data = fixture(False)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.cube"
            for bad in (data[:-36], data + data, data.replace(b"SIZE 17", b"SIZE 99"),
                        data.replace(b"DOMAIN_MIN 0", b"DOMAIN_MIN 1"), data.replace(b"BT709", b"LOG"),
                        data.replace(b"0.062500000", b"NaN", 1), data.replace(b"0.062500000", b"2.000000000", 1),
                        data.replace(b"0.062500000", b"0.125000000", 1),
                        fixture().replace(b"0.013287500", b"0.900000000", 1)):
                path.write_bytes(bad)
                with self.assertRaises(qc.Hold):
                    qc.read_lut([str(path)], None)
            path.write_bytes(data)
            for names, pins in (([str(path)] * 2, None), ([str(path)], ["0" * 64])):
                with self.assertRaises(qc.Hold):
                    qc.read_lut(names, pins)

    def test_bounded_65_cube(self):
        data = fixture(False, 65)
        self.assertGreater(len(data), 1_300_000)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "large.cube"
            path.write_bytes(data)
            payload, report = qc.read_lut([str(path)], [sha256(data).hexdigest()])
            self.assertEqual(payload, data)
            self.assertEqual(report["size"], 65)
            self.assertTrue(report["bypass"])
            for bad in (data[:-36], data + b"0" * qc.MAX_LUT_BYTES):
                path.write_bytes(bad)
                with self.assertRaises(qc.Hold):
                    qc.read_lut([str(path)], None)

    def test_incomplete_or_mixed_frame_evidence(self):
        tags = qc.BT709
        row = "|".join(f"{k}={v}" for k, v in tags.items()) + "\n"
        self.assertEqual(qc.color_rows([row] * 2, tags, 2), 2)
        for rows in ([row], [row] * 3, [row, row.replace("tv", "pc")], [row, row.replace("bt709", "unknown")]):
            with self.assertRaises(qc.Hold):
                qc.color_rows(rows, tags, 2)
        for fields in ({"color_transfer": None}, {"color_range": None}, {"color_transfer": "smpte2084"},
                       {"color_transfer": "arib-std-b67"}, {"color_primaries": "smpte170m"},
                       {"pix_fmt": "yuvj420p"}, {"color_space": "bt2020nc"}):
            with self.assertRaises(qc.Hold):
                qc.checked_color(None, dict(tags, **fields), 2)


def require_media_tools(reason="requires local FFmpeg and ffprobe"):
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return
    if os.environ.get("FRAMECRAFT_REQUIRE_MEDIA") == "1":
        raise AssertionError(f"FRAMECRAFT_REQUIRE_MEDIA=1 but {reason}")
    raise unittest.SkipTest(reason)


class Video(unittest.TestCase):
    def setUp(self):
        require_media_tools()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "粗剪 [01], it's local"
        self.root.mkdir()
        self.look = self.root / "画面 [1], it's gray.cube"
        self.look.write_bytes(fixture())
        self.clips = [self.chart("709", "bt709", "bt709", "tv", 126),
                      self.chart("601", "smpte170m", "smpte170m", "tv", 126),
                      self.chart("RGB", "bt709", "iec61966-2-1", "pc", 140)]

    def chart(self, name, space, trc, limits, gray):
        # Same encoded patch numbers in three distinct profiles; top right
        # encodes an approximately matched *physical* gray in those profiles.
        target = self.root / (name + ".mp4")
        patches = [(100, 80, 170), (gray, 128, 128), (112, 100, 155), (96, 170, 100)]
        frame = bytes(patches[(x >= n//2) + 2*(y >= n//2)][axis]
                      for axis, n in enumerate((64, 32, 32)) for y in range(n) for x in range(n))
        flags = f"setsar=1,setparams=colorspace={space}:color_primaries={space}:color_trc={trc}:range={limits}"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pixel_format", "yuv420p", "-video_size",
                        "64x64", "-framerate", "5", "-i", "pipe:0", "-vf", flags, "-c:v", "libx264", "-crf", "0",
                        "-color_range", limits, "-colorspace", space, "-color_primaries", space, "-color_trc", trc,
                        target], input=frame * 5, check=True, timeout=30)
        return target

    def samples(self, name):
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", self.root / name,
                                       "-f", "rawvideo", "pipe:1"], timeout=30)
        self.assertEqual(len(raw), 15 * 6144)
        return [[[raw[i*6144 + start + y*n*n//4 + x*n//4] for start, n in ((0, 64), (4096, 32), (5120, 32))]
                 for y in (1, 3) for x in (1, 3)] for i in (1, 6, 11)]

    def invoke(self, name, *extra, code=0, canvas="64x64"):
        p = subprocess.run([sys.executable, "-B", "-S", qc.__file__, "concat", *self.clips, "-o", name,
                            "--normalize", "--canvas", canvas, "--fps", "5", *extra], cwd=self.root,
                           capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        data = json.loads(p.stdout)
        self.assertEqual((self.root / name).exists(), data["status"] == "written")
        return data

    def test_65_cube_applied(self):
        data = fixture(True, 65)
        self.look.write_bytes(data)
        args = ["--bt709", "--lut", self.look, "--lut-sha256", sha256(data).hexdigest()]
        preview = self.invoke("large.mp4", *args)
        self.assertEqual(preview["color"]["lut"]["size"], 65)
        result = self.invoke("large.mp4", *args, "--execute")
        self.assertEqual(result["status"], "written")
        self.assertEqual(result["color"]["lut"]["size"], 65)

    def test_three_sources_conversion_lut_and_pinned_replay(self):
        originals = [p.read_bytes() for p in self.clips]
        digest = sha256(self.look.read_bytes()).hexdigest()
        args = ["--bt709", "--lut", self.look]
        before = set(self.root.rglob("*"))
        plan = self.invoke("gray.mp4", *args)
        self.assertEqual(plan["status"], "dry_run")
        self.assertEqual(plan["color"]["lut"]["sha256"], digest)
        self.assertNotIn(str(self.look), " ".join(plan["argv"]))
        self.assertEqual(" ".join(plan["argv"]).count("lut3d=file=look.cube:interp=tetrahedral"), 3)
        missing = self.invoke("gray.mp4", *args, "--execute", code=2)
        self.assertIn("--lut-sha256", missing["reason"])
        self.assertEqual(set(self.root.rglob("*")), before)
        result = self.invoke("gray.mp4", *args, "--lut-sha256", digest, "--execute")
        self.assertEqual(plan["argv"], result["argv"])
        self.assertEqual(result["postcheck"]["color"], qc.BT709)
        normal = self.invoke("normal.mp4", "--bt709", "--execute")
        self.assertEqual(normal["postcheck"]["color"], qc.BT709)
        # Frozen FFmpeg 7.1.6 8-bit reference codes; allow rounding/encode drift.
        actual = self.samples("normal.mp4")
        for patches, target in zip(actual, [(100, 80, 170), (97, 83, 165), (91, 89, 167)]):
            self.assertTrue(all(abs(a-b) <= 2 for a, b in zip(patches[0], target)), actual)
            self.assertTrue(all(abs(a-b) <= 2 for a, b in zip(patches[1], (126, 128, 128))), actual)
        for source, gray in zip(actual, self.samples("gray.mp4")):
            for (y, _, _), (yy, u, v) in zip(source, gray):
                self.assertLessEqual(max(abs(y-yy), abs(u-128), abs(v-128)), 3)
        self.look.write_bytes(fixture(False))
        changed = self.invoke("changed.mp4", *args, "--lut-sha256", digest, "--execute", code=2)
        self.assertEqual(changed["actual"], sha256(self.look.read_bytes()).hexdigest())
        new_digest = self.invoke("zero.mp4", *args)["color"]["lut"]["sha256"]
        zero = self.invoke("zero.mp4", *args, "--lut-sha256", new_digest, "--execute")
        self.assertTrue(zero["color"]["lut"]["bypass"])
        self.assertEqual(normal["argv"], zero["argv"])
        self.assertEqual(actual, self.samples("zero.mp4"))
        self.assertEqual([p.read_bytes() for p in self.clips], originals)

    def test_odd_source_preserves_last_column_and_row_before_fit(self):
        # One bright column on the right, one dark row on the bottom. A direct
        # 4:2:0 pad can paint over that last column even before the LUT runs.
        source = self.root / "edges.mp4"
        y = bytes(198 if x == 64 else 52 if row == 40 else 120 for row in range(41) for x in range(65))
        frame = y + bytes([106]) * (33 * 21) + bytes([154]) * (33 * 21)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pixel_format", "yuv420p", "-video_size",
                        "65x41", "-framerate", "5", "-i", "pipe:0", "-vf",
                        "setsar=1,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv",
                        "-c:v", "mpeg4",
                        "-q:v", "1", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
                        "-color_trc", "bt709", source], input=frame * 5, check=True, timeout=30)
        self.clips = [source, source]
        pinned = ["--lut", self.look, "--lut-sha256", sha256(self.look.read_bytes()).hexdigest()]
        for name, options, expected_uv in [("gray.mp4", pinned, (128, 128)), ("base.mp4", [], (106, 154))]:
            with self.subTest(name=name):
                plan = self.invoke(name, "--bt709", *options, canvas="130x82")
                result = self.invoke(name, "--bt709", *options, "--execute", canvas="130x82")
                self.assertEqual(plan["argv"], result["argv"])
                self.assertEqual(result["postcheck"]["color"], qc.BT709)
                raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", self.root / name,
                                               "-f", "rawvideo", "pipe:1"], timeout=30)
                area = 130 * 82
                stride = 3 * area // 2
                self.assertEqual(len(raw), 10 * stride)
                for start in range(0, len(raw), stride):
                    self.assertGreater(raw[start + 40 * 130 + 129], 174)
                    self.assertLess(raw[start + 81 * 130 + 65], 75)
                    self.assertAlmostEqual(raw[start + 40 * 130 + 65], 120, delta=4)
                    for plane, value in enumerate(expected_uv):
                        self.assertAlmostEqual(raw[start + area + plane * area // 4 + 20 * 65 + 32], value, delta=4)

    def test_hold_no_publish_and_reprobe_after_encode(self):
        self.invoke("x.mp4", "--execute", code=2)
        self.invoke("x.mp4", "--lut", self.look, "--execute", code=2)
        self.look.write_bytes(b"incomplete")
        self.invoke("x.mp4", "--bt709", "--lut", self.look, "--lut-sha256",
                    sha256(self.look.read_bytes()).hexdigest(), "--execute", code=2)
        self.clips[-1] = self.chart("HDR", "bt709", "smpte2084", "tv", 126)
        self.invoke("x.mp4", "--bt709", "--execute", code=2)
        self.clips[-1] = self.clips[0]
        original = qc.verify

        def incorrect_encode(path, filters):
            altered = path.with_name("wrong.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "setparams=color_trc=iec61966-2-1",
                            "-c:v", "libx264", altered], check=True, timeout=30)
            altered.replace(path)
            return original(path, filters)

        dest = self.root / "x.mp4"
        with patch.object(qc, "verify", incorrect_encode), self.assertRaises(qc.Hold) as caught:
            qc.cli(["concat", *map(str, self.clips), "-o", str(dest), "--normalize", "--canvas", "64x64",
                    "--fps", "5", "--bt709", "--execute"])
        self.assertIn("color", caught.exception.report["expected"])
        self.assertFalse(dest.exists())
        self.assertFalse(list(self.root.glob("roughcut-*")))


if __name__ == "__main__":
    unittest.main()
