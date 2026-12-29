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
    def prepare(self, root):
        builder = root / "tools/build_runtime.py"
        builder.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / "tools/build_runtime.py", builder)
        sync = builder.with_name("sync_shared.py")
        shutil.copyfile(ROOT / "tools/sync_shared.py", sync)
        shutil.copytree(ROOT / "shared", root / "shared",
                        ignore=shutil.ignore_patterns(".*", "__pycache__", "*.pyc"))
        subprocess.run([sys.executable, "-B", str(sync)], cwd=root, check=True)
        return builder

    def test_runtime_is_committed_complete_and_repeatable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "源 码"
            builder = self.prepare(root)
            wanted = {p.relative_to(root).as_posix(): p.read_bytes()
                      for p in (root / "skills").rglob("*") if p.is_file()}
            wanted.update({
                "skills/one/SKILL.md": b"standalone skill",
                "skills/one/scripts/check.py": b"# shared",
                "skills/one/assets/example.png": b"\x89PNG\r\n\x1a\n",
                "skills/two/SKILL.md": b"second skill",
                "skills/two/LICENSE": b"bundled notice",
                "skills/two/scripts/check.py": b"# shared",
            })
            wanted.update({name: name.encode() for name in (
                "AGENTS.md", "README.md", "CHANGELOG.md", "NOTICES.md", "LICENSE", "requirements.txt"
            )})
            dev = {"shared/check.py": b"# shared", "tests/test.py": b"# tests",
                   ".github/workflows/ci.yml": b"# ci", "requirements-dev.txt": b"PyYAML"}
            for name, data in {**wanted, **dev}.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            for args in (["init", "-q"], ["config", "--local", "core.autocrlf", "false"],
                         ["add", "."],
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

    def test_build_rejects_reencoded_archive_with_unchanged_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "导出 夹具"
            builder = self.prepare(root)
            for name in ("AGENTS.md", "README.md", "CHANGELOG.md", "NOTICES.md", "LICENSE",
                         "requirements.txt"):
                (root / name).write_bytes(name.encode())
            entry = "skills/one/SKILL.md"
            original = "---\nname: one\n---\n中文入口\n".encode("utf-8")
            (root / entry).parent.mkdir()
            (root / entry).write_bytes(original)
            for args in (["init", "-q"], ["config", "--local", "core.autocrlf", "false"],
                         ["add", "."],
                         ["-c", "user.name=Offline", "-c", "user.email=test@example.invalid",
                          "commit", "-q", "--no-gpg-sign", "-m", "fixture"]):
                subprocess.run(["git", *args], cwd=root, check=True)

            # Only this disposable checkout changes how Git exports the committed blob.
            attrs = root / ".git/info/attributes"
            attrs.parent.mkdir(exist_ok=True)
            attrs.write_bytes(f"{entry} working-tree-encoding=UTF-16LE\n".encode("utf-8"))
            output = Path(temp) / "运行包.zip"
            command = [sys.executable, "-B", str(builder), output.name]
            bad = subprocess.run(command, cwd=temp, capture_output=True)
            self.assertEqual(bad.returncode, 2, bad.stdout + bad.stderr)
            self.assertFalse(output.exists())
            self.assertEqual(bad.stdout, b"")
            self.assertIn(entry.encode(), bad.stderr)
            self.assertIn(b"attributes", bad.stderr)
            self.assertNotIn(b"Traceback", bad.stderr)

            attrs.write_bytes(b"")
            subprocess.run(command, cwd=temp, check=True, capture_output=True)
            with ZipFile(output) as archive:
                self.assertEqual(archive.read("framecraft-skills/" + entry), original)

    def test_build_checks_committed_mirrors_not_repaired_worktree(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "作者 副本"
            builder = self.prepare(root)
            for name in ("AGENTS.md", "README.md", "CHANGELOG.md", "NOTICES.md", "LICENSE",
                         "requirements.txt"):
                (root / name).write_bytes(name.encode())

            def git(*args):
                subprocess.run(["git", "-c", "user.name=Offline", "-c", "user.email=test@example.invalid",
                                *args], cwd=root, check=True)

            git("init", "-q")
            git("config", "--local", "core.autocrlf", "false")
            git("add", ".")
            command = [sys.executable, "-B", str(builder)]
            output = Path(temp) / "output.zip"
            script = "skills/realistic-photography/scripts/compose_contract.py"
            schema = "shared/handoff-v2/handoff.schema.json"
            video_rule = "skills/kling-video/references/video-shot-essentials.md"
            for path in (script, video_rule, schema):
                with self.subTest(path=path):
                    if path in (script, video_rule):
                        (root / path).write_bytes(b"# prior version")
                        git("add", path)
                    else:
                        git("rm", "-q", "--cached", schema)
                    git("commit", "-q", "--no-gpg-sign", "-m", "forgot to commit a file")
                    # Restore both worktree and index, but do not commit the repair yet.
                    sync = [sys.executable, "-B", str(builder.with_name("sync_shared.py"))]
                    subprocess.run(sync, cwd=temp, check=True)
                    subprocess.run([*sync, "--check"], cwd=temp, check=True)
                    git("add", path)
                    dest = Path(temp) / (Path(path).name + ".zip")
                    result = subprocess.run([*command, dest.name], cwd=temp, capture_output=True)
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertFalse(dest.exists())
                    self.assertEqual(result.stdout, b"")
                    self.assertIn(b"HEAD", result.stderr)
                    self.assertIn(path.encode(), result.stderr)
                    self.assertNotIn(b"Traceback", result.stderr)

            git("commit", "-q", "--no-gpg-sign", "-m", "commit the real sources")
            expected = (root / script).read_bytes()
            (root / script).write_bytes(b"# staged future version")
            git("add", script)
            (root / script).write_bytes(expected)
            subprocess.run([*command, output.name], cwd=temp, check=True, capture_output=True)
            with ZipFile(output) as archive:
                self.assertEqual(archive.read("framecraft-skills/" + script), expected)
