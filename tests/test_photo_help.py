"""Check the standalone help text, not just the process exit status."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class PhotoHelp(unittest.TestCase):
    def test_explains_review_inputs_and_limits(self):
        skill = Path(__file__).resolve().parents[1] / "skills/realistic-photography"
        with tempfile.TemporaryDirectory() as cwd:
            cli = subprocess.run(
                [sys.executable, "-B", str(skill / "scripts/regression_gate.py"), "--help"],
                cwd=cwd, capture_output=True, text=True, encoding="utf-8", check=True,
            )
        text = " ".join(cli.stdout.lower().split())
        for term in ("photography", "original", "baseline", "candidate",
                     "json", "review", "does not generate", "--self-test"):
            self.assertIn(term, text)
