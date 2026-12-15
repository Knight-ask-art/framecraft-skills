"""Exercise a release ZIP from a disposable Git checkout without publishing."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]


class RuntimeArchive(unittest.TestCase):
    def test_runtime_is_committed_complete_and_repeatable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "源 码"
            root.mkdir()
            builder = root / "tools/build_runtime.py"
            builder.parent.mkdir()
            shutil.copyfile(ROOT / "tools/build_runtime.py", builder)
            wanted = {
                "skills/one/SKILL.md": b"standalone skill",
                "skills/one/scripts/check.py": b"# shared",
                "skills/one/assets/example.png": b"\x89PNG\r\n\x1a\n",
                "skills/two/SKILL.md": b"second skill",
                "skills/two/LICENSE": b"bundled notice",
                "skills/two/scripts/check.py": b"# shared",
            }
            wanted.update({name: name.encode() for name in (
                "AGENTS.md", "README.md", "CHANGELOG.md", "NOTICES.md", "LICENSE", "requirements.txt"
            )})
            dev = {"shared/check.py": b"# shared", "tests/test.py": b"# tests",
                   ".github/workflows/ci.yml": b"# ci", "requirements-dev.txt": b"PyYAML"}
            for name, data in {**wanted, **dev}.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            for args in (["init", "-q"], ["add", "--", *wanted, *dev, "tools/build_runtime.py"],
                         ["-c", "user.name=Offline", "-c", "user.email=test@example.invalid",
                          "commit", "-q", "--no-gpg-sign", "-m", "fixture"]):
                subprocess.run(["git", "-c", "core.autocrlf=false", *args],
                               cwd=root, check=True)
            (root / "README.md").write_text("not committed", encoding="utf-8")
            (root / "skills/local-note.md").touch()
            command = [sys.executable, "-B", str(builder)]
            for dest in ("a.zip", "b.zip"):
                subprocess.run([*command, dest], check=True, cwd=temp, capture_output=True)
            a = Path(temp) / "a.zip"
            expected = (Path(temp) / "b.zip").read_bytes()
            self.assertEqual(a.read_bytes(), expected)
            with ZipFile(a) as archive:
                actual = {n: archive.read(n) for n in archive.namelist() if not n.endswith("/")}
            self.assertEqual(actual, {"framecraft-skills/" + n: b for n, b in wanted.items()})
            again = subprocess.run([*command, a.name], cwd=temp, capture_output=True)
            self.assertEqual(again.returncode, 2)
            self.assertEqual(a.read_bytes(), expected)
