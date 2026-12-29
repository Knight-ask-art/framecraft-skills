"""Boundary regressions for reverse-spec IDs and contact sheet timestamp fallback."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/video-prompt-reverse/scripts"


def load_script(name):
    spec = importlib.util.spec_from_file_location(f"reverse_edge_{name}", SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ReverseSpecEdges(unittest.TestCase):
    def setUp(self):
        self.validator = load_script("validate_spec")
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        self.path = Path(self.root.name) / "spec.json"

    def spec(self, ids, evidence):
        shots = [dict(id=sid, start=i, end=i + 1, confidence=1, evidence_timestamps=[i],
                      **dict.fromkeys(self.validator.SHOT_TEXT_FIELDS, "test"))
                 for i, sid in enumerate(ids)]
        frames = [dict(id=f"E{i}", shot_id=sid, timestamp=ts, path="frame.jpg",
                       role="opening", caption_zh="画面", caption_en="frame")
                  for i, (sid, ts) in enumerate(evidence)]
        return {"schema_version": "1.2",
                "source": dict(duration_seconds=len(shots), sha256="a" * 64, sampling_timestamps=[]),
                "intent": {}, "global": {}, "shots": shots, "visual_evidence": frames,
                "negative_constraints": dict.fromkeys(self.validator.NEGATIVE_GROUPS, []),
                "english_prompt": dict(positive="Hold.", negative=""), "uncertainties": []}

    def cli(self, spec, expected_code):
        self.path.write_text(json.dumps(spec), encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPTS / "validate_spec.py"), str(self.path)],
                                capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(result.returncode, expected_code, result.stderr)
        return result.stderr

    def test_duplicate_exact_id_does_not_replace_first_range(self):
        self.cli(self.spec(["S01", "S02"], [("S01", .25), ("S02", 1.25)]), 0)
        errors = self.cli(self.spec(["S01", "S01"], [("S01", .25), ("S01", 1.25)]), 1)
        self.assertIn("shots[1].id is duplicated", errors)
        self.assertNotIn("visual_evidence[0].timestamp falls outside", errors)
        self.assertIn("visual_evidence[1].timestamp falls outside shot S01", errors)

    def test_invalid_or_casefold_duplicate_has_no_evidence_range(self):
        for sid in ("", "s01", " bad", "bad ", "bad\u3000", "x/y"):
            with self.subTest(sid=sid):
                errors = self.cli(self.spec(["S01", sid], [(sid, .25)]), 1)
                self.assertIn("shots[1].id", errors)
                self.assertIn("visual_evidence[0].shot_id must reference an existing shot", errors)
                self.assertNotIn("visual_evidence[0].timestamp falls outside", errors)

    def test_edge_whitespace_rejected_in_evidence_ids_but_internal_space_allowed(self):
        spec = self.spec(["S 01"], [("S 01", .25)])
        self.cli(spec, 0)
        for eid in (" E01", "E01 ", "\u3000E01", "E01\t"):
            with self.subTest(eid=eid):
                spec["visual_evidence"][0]["id"] = eid
                errors = self.cli(spec, 1)
                self.assertIn("visual_evidence[0].id is not a safe filename ID", errors)


class ContactSheetEdges(unittest.TestCase):
    def test_partial_drawtext_failure_rebuilds_entire_current_sheet(self):
        probe = load_script("probe_video")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            frames = []
            for i in range(6):
                src = root / f"frame{i}.jpg"
                src.write_bytes(f"source{i}".encode())
                frames.append(dict(path=str(src), timestamp=i / 2, source_index=i))
            original_bytes = {f["path"]: Path(f["path"]).read_bytes() for f in frames}
            drawtext_calls = []

            def run(argv, *, check):
                vf = argv[argv.index("-vf") + 1]
                src = Path(argv[argv.index("-i") + 1])
                dst = Path(argv[-1])
                if vf.startswith("tile="):
                    tiles = sorted(src.parent.glob(src.name.replace("%03d", "*")))
                    dst.write_bytes(b"|".join(tile.read_bytes() for tile in tiles))
                elif "drawtext=" in vf:
                    drawtext_calls.append(src.name)
                    if src.name == "frame3.jpg":
                        dst.write_bytes(b"partial-failed-output")
                        return subprocess.CompletedProcess(argv, 1, "", "drawtext failed")
                    dst.write_bytes(b"label:" + src.read_bytes())
                else:
                    self.assertNotIn("partial-failed-output", src.read_text())
                    dst.write_bytes(b"plain:" + src.read_bytes())
                return subprocess.CompletedProcess(argv, 0, "", "")

            with patch.object(probe, "run", side_effect=run):
                sheets = probe.build_contact_sheets("ffmpeg", frames, root,
                                                     cols=2, rows=1, tile_width=64)
            self.assertEqual(drawtext_calls, ["frame0.jpg", "frame1.jpg", "frame2.jpg", "frame3.jpg"])
            self.assertEqual([s["timestamp_burned"] for s in sheets], [True, False, False])
            expected = [b"label:source0|label:source1", b"plain:source2|plain:source3",
                        b"plain:source4|plain:source5"]
            self.assertEqual([Path(s["path"]).read_bytes() for s in sheets], expected)
            self.assertEqual([s["sha256"] for s in sheets],
                             [hashlib.sha256(payload).hexdigest() for payload in expected])
            self.assertEqual([s["timestamps"] for s in sheets], [[0, .5], [1, 1.5], [2, 2.5]])
            for src, payload in original_bytes.items():
                self.assertEqual(Path(src).read_bytes(), payload)

    def test_stale_partial_tile_does_not_pass_failed_fallback(self):
        probe = load_script("probe_video")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root / "frame.jpg"
            src.write_bytes(b"source")

            def run(argv, *, check):
                vf = argv[argv.index("-vf") + 1]
                dst = Path(argv[-1])
                if "drawtext=" in vf:
                    dst.write_bytes(b"partial")
                    return subprocess.CompletedProcess(argv, 1, "", "drawtext failed")
                # Report success but emit no file. A stale prior tile must not mask this.
                self.assertFalse(dst.exists())
                return subprocess.CompletedProcess(argv, 0, "", "")

            with patch.object(probe, "run", side_effect=run):
                with self.assertRaisesRegex(RuntimeError, "contact-sheet tile prep failed"):
                    probe.build_contact_sheets("ffmpeg", [dict(path=str(src), timestamp=0)], root,
                                               cols=1, rows=1, tile_width=64)
            self.assertFalse((root / "contact_sheets/contact_sheet_01.jpg").exists())


if __name__ == "__main__":
    unittest.main()
