"""CLI parity and UTF-8 BOM compatibility for the Framecraft spec validator."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


VALIDATOR = Path(__file__).resolve().parents[1] / "skills/framecraft/scripts/validate_spec.py"


class ValidateSpecCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)

    def write_json(self, name, payload, *, encoding="utf-8"):
        path = self.base / name
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding=encoding)
        return str(path)

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(VALIDATOR), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_reference_object_and_array_repeatable(self):
        obj = self.write_json("one.json", {
            "reference_id": "角色",
            "role": "identity",
            "verified_attached": False,
        })
        arr = self.write_json("many.json", [
            {"reference_id": "角色", "role": "identity", "verified_attached": True},
            {"reference_id": "画风", "role": "style"},
        ])
        run = self.cli("--reference", obj, "--reference", arr, "--json")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        report = json.loads(run.stdout)
        self.assertTrue(report["valid"])
        self.assertEqual([f["kind"] for f in report["files"]], ["reference", "reference"])
        self.assertEqual([f["path"] for f in report["files"]], [obj, arr])
        self.assertEqual(report["warning_count"], 1)
        self.assertEqual(report["warnings"][0]["code"], "REFERENCE_UNVERIFIED_IDENTITY")

    def test_bom_supported_for_every_document_kind(self):
        args = []
        for kind, payload in (
            ("scene", {"schema_version": "framecraft.scene/1", "required_text": "江南"}),
            ("shot", {"schema_version": "framecraft.shot/1"}),
            ("sequence", {"schema_version": "framecraft.sequence/1"}),
            ("reference", {"reference_id": "人物", "role": "identity", "verified_attached": True}),
        ):
            path = self.write_json(f"{kind}.json", payload, encoding="utf-8-sig")
            self.assertTrue(Path(path).read_bytes().startswith(b"\xef\xbb\xbf"))
            args.extend([f"--{kind}", path])
        run = self.cli(*args, "--json")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        report = json.loads(run.stdout)
        self.assertTrue(report["valid"])
        self.assertEqual([f["kind"] for f in report["files"]], ["scene", "shot", "sequence", "reference"])
        self.assertEqual(report["diagnostics"], [])

    def test_reference_validation_error_exit_one(self):
        path = self.write_json("bad-reference.json", ["not a reference"])
        run = self.cli("--reference", path, "--json")
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        report = json.loads(run.stdout)
        self.assertFalse(report["valid"])
        self.assertEqual(report["errors"][0]["code"], "REFERENCE_INVALID")

    def test_bad_input_exit_two(self):
        malformed = self.base / "malformed.json"
        malformed.write_bytes(b"\xef\xbb\xbf{")
        bad_utf8 = self.base / "bad-encoding.json"
        bad_utf8.write_bytes(b'\xef\xbb\xbf"\xff"')
        for path, message in (
            (malformed, "invalid JSON"),
            (bad_utf8, "UTF-8"),
            (self.base / "missing.json", "cannot read"),
        ):
            with self.subTest(path=path.name):
                run = self.cli("--reference", str(path))
                self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
                self.assertIn(message, run.stderr)
                self.assertNotIn("Traceback", run.stderr)

    def test_help_and_usage_include_reference(self):
        run = self.cli("--help")
        self.assertEqual(run.returncode, 0)
        self.assertIn("--reference", run.stdout)
        run = self.cli()
        self.assertEqual(run.returncode, 2)
        self.assertIn("--reference", run.stderr)


if __name__ == "__main__":
    unittest.main()
