"""Tests for the runtime environment inventory CLI (no network or FFmpeg needed)."""
from contextlib import redirect_stdout
from importlib import metadata
from importlib.util import module_from_spec, spec_from_file_location
from io import StringIO
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/framecraft/scripts/check_env.py"
spec = spec_from_file_location("check_env", SCRIPT)
check = module_from_spec(spec)
spec.loader.exec_module(check)


class EnvironmentInventoryTests(unittest.TestCase):
    def test_requirements_match_inventory(self):
        for filename, packages in (("requirements.txt", check.RUNTIME),
                                   ("requirements-dev.txt", check.DEVELOPMENT)):
            lines = {line.strip() for line in (ROOT / filename).read_text().splitlines()
                     if line.strip() and not line.startswith("-r ")}
            self.assertEqual(lines, {f"{name}>={'.'.join(map(str, version))}"
                                     for name, version in packages.items()})

    def test_package_versions(self):
        for version, expected in (("10.0", True), ("9.9", False),
                                  ("10.0rc1", False), ("13.0.0+local", True)):
            with self.subTest(version=version), patch.object(check.metadata, "version", return_value=version):
                self.assertEqual(check.package_status("Pillow", (10,))[0], expected)
        with patch.object(check.metadata, "version", side_effect=metadata.PackageNotFoundError("Pillow")):
            self.assertEqual(check.package_status("Pillow", (10,))[0], False)

    def test_names_not_description_or_substrings(self):
        filters = " T.. lut3d V->V Uses ebur128\n ... other V->V blackdetectx\n"
        self.assertEqual(check.capability_names(filters, "-filters"), {"lut3d", "other"})
        self.assertEqual(check.capability_names("Bitstream filters:\nsetts\n", "-bsfs"), {"setts"})

    def test_no_tools_does_not_block_prompts(self):
        with patch.object(check.shutil, "which", return_value=None), redirect_stdout(StringIO()) as out:
            self.assertEqual(check.main([]), 0)
            self.assertEqual(check.main(["--require", "media"]), 1)
        self.assertIn("Prompt-only: AVAILABLE", out.getvalue())
        self.assertIn("NOT CHECKED", out.getvalue())

    def test_tool_version_and_missing_capability(self):
        def listing(path, *args):
            if args == ("-version",):
                return ("version example\n", None)
            names = check.MEDIA.get(args[-1], ())
            if args[-1] == "-filters":
                names = tuple(n for n in names if n != "lut3d") + check.ODD_BT709
            output = "\n".join(name if args[-1] == "-bsfs" else f" ... {name} detail"
                               for name in names)
            return output, None

        with patch.object(check.shutil, "which", side_effect=lambda name: name), \
             patch.object(check, "run_listing", side_effect=listing), redirect_stdout(StringIO()) as out:
            self.assertEqual(check.main(["--require", "media"]), 1)
        self.assertIn("lut3d: MISSING", out.getvalue())
        self.assertIn("libx264: OK", out.getvalue())
        self.assertIn("BT.709 odd-size components: OK", out.getvalue())

    def test_fixture_only_components_do_not_gate_media(self):
        def listing(path, *args):
            if args == ("-version",):
                return "version example", None
            names = check.MEDIA.get(args[-1], ())
            if args[-1] == "-filters":
                names += check.ODD_BT709
            output = "\n".join(name if args[-1] == "-bsfs" else f" ... {name} detail"
                               for name in names)
            return output, None
        with patch.object(check.shutil, "which", side_effect=lambda name: name), \
             patch.object(check, "run_listing", side_effect=listing), redirect_stdout(StringIO()) as out:
            self.assertEqual(check.main(["--require", "media"]), 0)
        self.assertIn("drawbox: MISSING (test fixture component)", out.getvalue())
        self.assertIn("scdet: MISSING (optional enhancement)", out.getvalue())

    def test_probe_independent_of_ffmpeg(self):
        with patch.object(check.shutil, "which", side_effect=lambda name: name if name == "ffprobe" else None), \
             patch.object(check, "run_listing", return_value=("version example", None)), redirect_stdout(StringIO()) as out:
            self.assertEqual(check.main(["--require", "media"]), 1)
        self.assertIn("Probe (roughcut probe only): OK", out.getvalue())
        self.assertIn("Common media components: INCOMPLETE", out.getvalue())

    def test_real_cli_help(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True,
                                text=True, check=True)
        self.assertIn("--require", result.stdout)


if __name__ == "__main__":
    unittest.main()
