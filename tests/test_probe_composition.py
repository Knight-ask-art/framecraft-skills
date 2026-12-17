"""Offline anamorphic framing, from a real probe to the actual prompt package."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/video-prompt-reverse/scripts"
LAYOUT = "正中方牌左右对称，两边红蓝边条都不裁"


def cli(script, *args):
    return subprocess.run([sys.executable, "-B", SCRIPTS / script, *args],
                          capture_output=True, encoding="utf-8", timeout=45)


def spec(manifest):
    frames = manifest["frames"]
    shot = dict(id="S01", start=0, end=manifest["source"]["duration_seconds"], shot_size="全景",
                camera_angle="平视", composition=LAYOUT, opening_frame="E01", ending_frame="E02",
                subject_action="静置", motion_trajectory="", expression_change="", camera_motion="固定",
                camera_speed="", transition_in="cut", transition_out="cut", sound_and_music="",
                confidence=1, evidence_timestamps=[item["timestamp"] for item in frames])
    evidence = [dict(id=f"E0{n}", role=role, shot_id="S01", timestamp=item["timestamp"], path=item["path"],
                     caption_zh="中央白牌", caption_en="White sign in center")
                for n, (item, role) in enumerate(zip(frames, ("opening", "ending")), 1)]
    return {"schema_version": "1.3", "source": manifest["source"], "intent": {"task_mode": "recreate"},
            "global": {}, "shots": [shot], "visual_evidence": evidence, "uncertainties": [],
            "english_prompt": {"positive": "Preserve the central square sign and both edges.", "negative": ""},
            "negative_constraints": dict.fromkeys(("identity", "anatomy", "wardrobe_props", "environment",
                                                   "motion_physics", "camera_editing", "rendering"), [])}


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
class ProbeComposition(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def probe(self, sar, folder="probe"):
        # 180 x 256 stored pixels must be square at 64:45 sample aspect.
        video = self.root / f"{folder}.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                        "color=black:s=720x576:r=8:d=1,drawbox=x=270:y=160:w=180:h=256:c=white:t=fill,"
                        "drawbox=x=0:y=0:w=12:h=576:c=red:t=fill,drawbox=x=708:y=0:w=12:h=576:c=blue:t=fill,"
                        f"setsar={sar}", "-c:v", "libx264", "-threads:v", "1", str(video)], check=True)
        out = self.root / folder
        result = cli("probe_video.py", video, "--output-dir", out, "--contact-sheet",
                     "--sheet-cols", "1", "--sheet-rows", "1", "--max-frames", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads((out / "video_manifest.json").read_text(encoding="utf-8"))

    def compile(self, data, mode, ratio):
        path, out = self.root / "plan.json", self.root / mode
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        result = cli("validate_spec.py", path)
        self.assertEqual(result.returncode, 0, result.stderr)
        result = cli("compile_prompt.py", path, "--target", "kling", "--mode", mode, "--output-dir", out)
        self.assertEqual(result.returncode, 0, result.stderr)
        for filename in ("generation_plan.json", "reproducibility.json"):
            report = json.loads((out / filename).read_text(encoding="utf-8"))
            self.assertEqual(report["aspect_ratio"], ratio)
        text = (out / "prompt_native.txt").read_text(encoding="utf-8")
        self.assertIn(LAYOUT, text)
        if mode == "t2v":
            self.assertIn(f"{ratio} 画幅", text)
        else:
            for side, frame in zip(("first", "last"), data["visual_evidence"]):
                self.assertEqual(Path(report["keyframes"][0][side + "_frame"]).read_bytes(),
                                 Path(frame["path"]).read_bytes())

    def test_widescreen_sign_and_both_edges_survive_frames_sheet_and_handoff(self):
        record = self.probe("64/45")
        source = record["source"]
        self.assertEqual((source["width"], source["height"]), (720, 576))
        for key, margin, size in (("frames", 0, (1280, 720)), ("contact_sheets", 8, (480, 270))):
            for entry in record[key]:
                with Image.open(entry["path"]) as image:
                    w, h = size
                    self.assertEqual(image.size, (w + 2 * margin, h + 2 * margin))
                    area = image.crop((margin, margin, margin + w, margin + h)).convert("RGB")
                    self.assertGreater(area.getpixel((4, h // 2))[0], 190)
                    self.assertGreater(area.getpixel((w - 5, h // 2))[2], 190)
                    # Ignore contact sheet labels at the top.
                    white = area.convert("L").crop((0, h // 4, w, h * 3 // 4)).point(lambda p: 255 if p > 210 else 0)
                    left, top, right, bottom = white.getbbox()
                    self.assertAlmostEqual(right - left, bottom - top, delta=4)
                    self.assertAlmostEqual(left + right, w, delta=4)
        self.assertEqual(source["verified_geometry"]["display_aspect_ratio"], "16:9")
        for mode in ("t2v", "flf2v"):
            self.compile(spec(record), mode, "16:9")

    def test_square_samples_are_not_widened_and_odd_ratios_are_not_guessed(self):
        square = self.probe("1/1")
        self.assertNotIn("verified_geometry", square["source"])
        self.compile(spec(square), "t2v", "5:4")
        other = self.probe("17/12", "odd")
        self.compile(spec(other), "flf2v", "85:48")

    def test_anamorphic_display_matrix_stops_before_replacing_frames(self):
        record = self.probe("64/45")
        rotated = self.root / "turned.mp4"
        # Frame-level metadata can be absent from ffprobe's stream summary.
        subprocess.run(["ffmpeg", "-v", "error", "-i", record["source"]["path"], "-c", "copy",
                        "-bsf:v", "h264_metadata=display_orientation=insert:rotate=180", str(rotated)], check=True)
        folder = self.root / "probe"
        before = {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}
        result = cli("probe_video.py", rotated, "--output-dir", folder, "--overwrite")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("geometry", result.stderr)
        self.assertEqual({p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}, before)

    def test_stream_summary_cannot_hide_a_mid_clip_change(self):
        # Even when the first SAR sticks in FFmpeg's filter input, the decoded TS
        # frames expose two different ratios. B-frames off keeps PTS consecutive.
        def segment(name, size, sar, offset):
            file = self.root / name
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            f"color=black:s={size}:r=10:d=1,setsar={sar}", "-output_ts_offset", offset,
                            "-c:v", "libx264", "-bf", "0", "-threads:v", "1", "-f", "mpegts", file], check=True)
            return file.read_bytes()

        first = segment("first.ts", "720x576", "64/45", "0")
        for name, size, sar in (("ratio", "720x576", "16/15"), ("size", "360x288", "64/45")):
            with self.subTest(change=name):
                source, out = self.root / (name + ".ts"), self.root / name
                source.write_bytes(first + segment(name + "-end.ts", size, sar, "1"))
                result = cli("probe_video.py", source, "--output-dir", out, "--max-frames", "2")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("geometry", result.stderr)
                self.assertFalse(out.exists())

    def test_conflict_or_stale_record_stops_before_overwrite(self):
        record = self.probe("64/45")
        self.compile(spec(record), "flf2v", "16:9")
        out = self.root / "flf2v"
        def snapshot():
            return {file: file.read_bytes() for file in out.rglob("*") if file.is_file()}
        before = snapshot()
        for edits in ({"display_aspect_ratio": "5:4"}, {"rotation": 90}, {"sha256": "b" * 64},
                      {"sample_aspect_ratio": "7:5", "display_aspect_ratio": "7:4"}):
            with self.subTest(edits=edits):
                data = spec(record)
                source = data["source"] = record["source"].copy()
                if "display_aspect_ratio" in edits:
                    source["verified_geometry"] = {**source["verified_geometry"], **edits}
                else:
                    source.update(edits)
                path = self.root / "edits.json"
                path.write_text(json.dumps(data), encoding="utf-8")
                result = cli("compile_prompt.py", path, "--mode", "flf2v", "--target", "kling",
                             "--output-dir", out, "--overwrite")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("geometry", result.stderr)
                self.assertEqual(snapshot(), before)


if __name__ == "__main__":
    unittest.main()
