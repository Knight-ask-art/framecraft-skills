"""CLI entry points keep working with stdout wrappers."""
import contextlib
import io
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class WrappedStdout(unittest.TestCase):
    def test_cli_help_with_stdout_without_reconfigure(self):
        for relative in (
            "skills/framecraft/scripts/cinema.py",
            "skills/character-reference-gallery/scripts/gallery.py",
            "skills/visual-style-library/scripts/export_lut.py",
            "skills/visual-style-library/scripts/render.py",
        ):
            script = ROOT / relative
            with self.subTest(script=relative), patch.object(sys, "argv", [str(script), "--help"]), \
                    patch.object(sys, "path", [str(script.parent), *sys.path]), \
                    patch.dict(sys.modules), contextlib.redirect_stdout(io.StringIO()) as output:
                with self.assertRaises(SystemExit) as raised:
                    runpy.run_path(str(script), run_name="__main__")
                self.assertEqual(raised.exception.code, 0)
                self.assertIn("usage:", output.getvalue())
