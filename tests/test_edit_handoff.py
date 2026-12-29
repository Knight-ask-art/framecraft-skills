import copy
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/video-roughcut-qc/scripts/export_edit_handoff.py"
BASE = {
    "schema": "framecraft.edit-handoff/1", "approved": True, "duration_ms": 5000, "no_bgm": True,
    "clips": [
        {"shot_id": "S02", "source": "素材 A.mp4", "source_in_ms": 0, "source_out_ms": 2000,
         "timeline_in_ms": 2000, "timeline_out_ms": 4000},
        {"shot_id": "S01", "source": "素材 A.mp4", "source_in_ms": 6000, "source_out_ms": 8000,
         "timeline_in_ms": 0, "timeline_out_ms": 2000}
    ],
    "dialogue": [{"in_ms": 1800, "out_ms": 2400, "kind": "OS", "speaker": "甲", "text": "=原句，换行\n保留"}],
    "audio_cues": [{"in_ms": 0, "out_ms": 4000, "kind": "ambience", "note": "底声", "track": "A2",
                    "source": "./room tone.wav"}],
    "silent_windows": [{"in_ms": 4000, "out_ms": 5000}],
    "subtitles": [{"in_ms": 1800, "out_ms": 2400, "text": "=原句，换行\n保留", "verified": True}]
}


class EditHandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def call(self, doc, *, srt=False):
        manifest = self.root / "manifest.json"
        manifest.write_text(json.dumps(doc, ensure_ascii=True), encoding="utf-8-sig")
        args = [sys.executable, str(SCRIPT), str(manifest), "--output-dir", str(self.root / "out")]
        if srt:
            args.append("--srt")
        return subprocess.run(args, capture_output=True, text=True, encoding="utf-8")

    def read(self, name):
        with (self.root / "out" / name).open(encoding="utf-8-sig", newline="") as h:
            return list(csv.DictReader(h))

    def assert_blocked(self, doc, *, srt=False):
        res = self.call(doc, srt=srt)
        self.assertEqual(res.returncode, 2, res.stderr)
        self.assertFalse((self.root / "out").exists())
        self.assertNotIn("Traceback", res.stderr)

    def test_verified_manifest_real_cli(self):
        result = self.call(BASE, srt=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = self.read("timeline.csv")
        self.assertEqual([r["shot_id"] for r in rows], ["S01", "S02"])
        self.assertEqual(rows[0]["source"], rows[1]["source"])
        self.assertEqual(self.read("dialogue.csv")[0]["text"], "'=原句，换行\n保留")
        self.assertEqual(self.read("audio_cues.csv")[-1]["kind"], "full_silence")
        self.assertIn("no_bgm", [r["kind"] for r in self.read("audio_cues.csv")])
        self.assertEqual((self.root / "out" / "subtitles.srt").read_text(encoding="utf-8"),
                         "1\n00:00:01,800 --> 00:00:02,400\n=原句，换行\n保留\n\n")
        before = (self.root / "out" / "timeline.csv").read_bytes()
        self.assertEqual(self.call(BASE).returncode, 2)
        self.assertEqual((self.root / "out" / "timeline.csv").read_bytes(), before)

    def test_no_subtitle_without_explicit_option(self):
        self.assertEqual(self.call(BASE).returncode, 0)
        self.assertFalse((self.root / "out" / "subtitles.srt").exists())

    def test_invalid_bounds_and_approval(self):
        for k, val in (("duration_ms", True), ("duration_ms", 5000.0), ("duration_ms", float("inf")),
                       ("duration_ms", float("nan")), ("duration_ms", -1), ("approved", 1)):
            with self.subTest(k=k, val=val):
                doc = copy.deepcopy(BASE)
                doc[k] = val
                self.assert_blocked(doc)

    def test_conflicts(self):
        changes = [
            ("clips", 0, "shot_id", "s01"), ("clips", 0, "timeline_in_ms", 1000),
            ("clips", 0, "source", "https://example.org/video.mp4"),
            ("dialogue", 0, "out_ms", 4500), ("audio_cues", 0, "kind", "BGM"),
            ("audio_cues", 0, "out_ms", 4500), ("subtitles", 0, "verified", False),
            ("subtitles", 0, "text", "yes\n\n2"), ("subtitles", 0, "text", "x --> y"),
            ("dialogue", 0, "text", "\ud800")
        ]
        for group, idx, key, val in changes:
            with self.subTest(group=group, key=key, val=val):
                doc = copy.deepcopy(BASE)
                doc[group][idx][key] = val
                self.assert_blocked(doc, srt=True)

    def test_unknown_fields_are_not_silently_dropped(self):
        doc = copy.deepcopy(BASE)
        doc["silent_window"] = doc.pop("silent_windows")
        self.assert_blocked(doc)

    def test_explicit_local_label_and_resume(self):
        doc = copy.deepcopy(BASE)
        doc["clips"][0]["source"] = "./take:01.mp4"
        doc["silent_windows"] = [{"in_ms": 2400, "out_ms": 3000, "resume": "脚步声"}]
        doc["audio_cues"][0]["out_ms"] = 1800
        self.assertEqual(self.call(doc).returncode, 0)
        self.assertEqual(self.read("timeline.csv")[1]["source"], "./take:01.mp4")
        silence = next(row for row in self.read("audio_cues.csv") if row["kind"] == "full_silence")
        self.assertIn("恢复首声：脚步声", silence["note"])

    def test_overlapping_subtitles(self):
        doc = copy.deepcopy(BASE)
        doc["subtitles"].append({"in_ms": 2000, "out_ms": 2500, "text": "重叠", "verified": True})
        self.assert_blocked(doc, srt=True)


if __name__ == "__main__":
    unittest.main()
