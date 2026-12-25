"""Offline portability, licence and CLI contracts for standalone video skills."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

import yaml


ROOT = Path(__file__).resolve().parents[1]
# SHA-256 of each upstream MIT licence, including the final LF; lanshu ships twice.
LANSHU = "5ee4e300085ba144aae1ec5b72774ef5408bd933c1f02f429359313a4251bfad"
LICENSES = {
    "action-choreography": [
        "9dfaef64ca93995b028ac3614535816b58aee25fa0c1b4431b8b0532af7b75c8",
        "344d5727c655bd88441d9fd4d5bfa85b089706492c4e9e683a9f691071275570",
    ],
    "seedance-director": [
        "c84a6216f6e006b4e4a65e9d056837a61ee9c4ca79f43f386df2992bc690a7f6",
        LANSHU,
        "1eef1394cbdc77865323cb153d3ffc241af74184246ee253ce5bcfd65b61cc0b",
        "0d42df9f8e8f49debfe0b33187a2f9d6fe78b6c376a299c1dad681c796e9b202",
    ],
    "kling-video": [LANSHU],
    "video-roughcut-qc": ["7522b29e4d6e90f2a8fab15f07d224b1064c70692a872be9996ac1a88cf474e9"],
}


class VideoModules(unittest.TestCase):
    def test_utf8_lf_across_source(self):
        # Read tracked text, not user output, IDE files or caches. Support source ZIPs too.
        if (ROOT / ".git").exists():
            names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode("utf-8")
            files = (ROOT / name for name in names.split("\0") if name)
        else:
            files = (f for f in ROOT.rglob("*") if f.is_file() and "__pycache__" not in f.parts)
        for f in files:
            if f.suffix.lower() in {".png", ".jpg", ".webp", ".zip"}:
                continue
            data = f.read_bytes()
            self.assertFalse(b"\r" in data, str(f))
            data.decode("utf-8", errors="strict")

    def test_license_bytes_and_notices(self):
        notices = (ROOT / "NOTICES.md").read_text(encoding="utf-8")
        for name, expected in LICENSES.items():
            raw = (ROOT / "skills" / name / "LICENSE").read_bytes()
            blocks = re.findall(rb"^MIT License\n.*?^SOFTWARE\.\n", raw, re.M | re.S)
            self.assertCountEqual([sha256(b).hexdigest() for b in blocks], expected, name)
            sections = re.split(r"^#{1,3} ", notices, flags=re.M)
            section = next(s for s in sections if f"(skills/{name}/LICENSE)" in s)
            self.assertIn(f"(skills/{name}/SKILL.md)", section)
            for block in blocks:
                line = next(x for x in block.decode("utf-8").splitlines() if x.startswith("Copyright"))
                self.assertIn(line, section)
            origins = re.findall(r"https://github.com/([\w.-]+/[\w.-]+)/tree/([a-f0-9]{40})\)", section)
            self.assertEqual(len(set(origins)), len(expected))
            for repo, commit in origins:
                filename = "LICENSE.txt" if repo == "ZzzAloong/fight-scene-director" else "LICENSE"
                self.assertIn(f"(https://github.com/{repo}/blob/{commit}/{filename})", section)

    def test_isolated_metadata_icons_and_local_links(self):
        for name in (*LICENSES, "happywan-video"):
            with self.subTest(skill=name), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp).resolve() / name
                shutil.copytree(ROOT / "skills" / name, folder, symlinks=True,
                                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                self.assertFalse(any(f.is_symlink() for f in folder.rglob("*")))
                entry = (folder / "SKILL.md").read_text(encoding="utf-8")
                header = yaml.safe_load(entry.split("---", 2)[1])
                self.assertEqual(header["name"], name)
                self.assertTrue(header["description"].strip())
                if name == "seedance-director":
                    self.assertLessEqual(len(entry.splitlines()), 130)
                meta = yaml.safe_load((folder / "agents/openai.yaml").read_text(encoding="utf-8"))
                self.assertIs(meta["policy"]["allow_implicit_invocation"], True)
                self.assertCountEqual(meta["policy"]["products"], ["CHAT", "CODEX"])
                ui = meta["interface"]
                self.assertRegex(ui["default_prompt"], rf"\${name}(?![\w-])")
                self.assertTrue((folder / "assets/icon.svg").is_file())
                for key in ("icon_small", "icon_large"):
                    icon = (folder / ui[key]).resolve()
                    self.assertIn(folder / "assets", icon.parents)
                    self.assertEqual(ElementTree.parse(icon).getroot().tag, "{http://www.w3.org/2000/svg}svg")
                self.check_links(folder)

    def check_links(self, folder):
        # Check both inline links/images and link reference definitions.
        seen = set()
        for doc in folder.rglob("*.md"):
            body = doc.read_text(encoding="utf-8")
            urls = re.findall(r"\]\(\s*<?([^\s)>]+)", body)
            urls += re.findall(r"^ {0,3}\[[^\]]+\]:\s*<?([^\s>]+)", body, re.M)
            urls += re.findall(r"""(?:href|src)=["']([^"']+)["']""", body)
            for url in urls:
                link = urlsplit(url)
                if link.scheme in ("https", "http", "mailto"):
                    continue
                self.assertFalse(link.scheme or link.netloc, (doc, url))
                path = unquote(link.path).replace("\\", "/")
                target = (doc.parent / path).resolve() if path else doc.resolve()
                self.assertIn(folder, target.parents, (doc, url))
                self.assertTrue(target.is_file(), (doc, url))
                seen.add(target)
                if link.fragment:
                    heads = re.findall(r"^#+\s+(.+)$", target.read_text(encoding="utf-8"), re.M)
                    self.assertIn(unquote(link.fragment), [h.lower().replace(" ", "-") for h in heads])
        if folder.name in LICENSES:
            self.assertIn(folder / "LICENSE", seen)
        else:
            self.assertIn(folder / "SOURCES.md", seen)
        self.assertTrue(set((folder / "references").glob("*.md")) <= seen)

    def test_qc_without_media_tools_or_site_packages(self):
        with tempfile.TemporaryDirectory() as temp:
            script = ROOT / "skills/video-roughcut-qc/scripts/roughcut_qc.py"
            # Empty PATH, absolute Python, -S: neither FFmpeg nor installed dependencies.
            def run(*args, code=0):
                p = subprocess.run([sys.executable, "-B", "-S", str(script), *args], cwd=temp,
                                   env={**os.environ, "PATH": ""}, timeout=30,
                                   capture_output=True, encoding="utf-8")
                self.assertEqual(p.returncode, code, p.stdout + p.stderr)
                return p.stdout

            self.assertIn("--dry-run", run("concat", "--help"))
            result = json.loads(run("--self-test"))
            self.assertEqual(result["status"], "pass")
            self.assertEqual(result["media"], "unavailable")
            self.assertCountEqual(result["missing"], ["ffmpeg", "ffprobe"])
            for args in (["probe", "a.mp4"], ["verify", "a.mp4"],
                         ["concat", "a.mp4", "b.mp4", "-o", "out.mp4", "--execute"]):
                failure = json.loads(run(*args, code=2))
                self.assertEqual(failure["status"], "hold")
                self.assertIn("missing ffprobe", failure["reason"])
            self.assertFalse(list(Path(temp).iterdir()))
