"""Check real entry documents and commands in an unpacked local build.

These are explicit, hand-selected routes, not a host's skill-selection test.
No model, external program adapter, or media provider is called.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

import yaml


ROOT = Path(__file__).resolve().parents[1]
DIRECTOR = "framecraft"
PIN = "f5d5be7c3b865c60b527f03d02595d871234dd5f"
VIDEO = {"video-prompt-reverse", "tudou-single-h3", "action-choreography",
         "seedance-director", "kling-video", "video-roughcut-qc"}
EXPECTED = VIDEO | {DIRECTOR, "realistic-human-skin", "realistic-photography",
                    "clean-concept-lineart", "image-prompt-reverse", "lighting-design",
                    "visual-style-library", "gpt-image-26-sunburst", "midjourney-v9"}


class DirectorPackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Test the candidate files even in a source snapshot with no local HEAD.
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        base = Path(temp.name)
        checkout = base / "src"
        checkout.mkdir()
        docs = ("README.md", "AGENTS.md", "CHANGELOG.md", "NOTICES.md",
                "LICENSE", "requirements.txt")
        for name in docs:
            shutil.copyfile(ROOT / name, checkout / name)
        shutil.copytree(ROOT / "skills", checkout / "skills",
                        ignore=shutil.ignore_patterns(".*", "__pycache__", "*.pyc"))
        shutil.copytree(ROOT / "shared", checkout / "shared",
                        ignore=shutil.ignore_patterns(".*", "__pycache__", "*.pyc"))
        script = checkout / "tools/build_runtime.py"
        script.parent.mkdir()
        shutil.copyfile(ROOT / "tools/build_runtime.py", script)
        shutil.copyfile(ROOT / "tools/sync_shared.py", script.with_name("sync_shared.py"))
        (checkout / "benchmarks").mkdir()
        (checkout / "benchmarks/private-test.txt").touch()
        # Pin the fixture's config through the builder's later git archive,
        # not just the commands that write the index and commit.
        for args in (["init", "-q"], ["config", "--local", "core.autocrlf", "false"],
                     ["add", "."],
                     ["-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                      "commit", "-q", "--no-gpg-sign", "-m", "fixture"]):
            subprocess.run(["git", *args], cwd=checkout, check=True)
        subprocess.run([sys.executable, "-B", str(script), "runtime.zip"], cwd=base,
                       capture_output=True, check=True)
        with ZipFile(base / "runtime.zip") as package:
            cls.entries = [n for n in package.namelist() if n.endswith("/SKILL.md")]
            package.extractall(base)
        cls.root = base / "framecraft-skills"
        cls.expected = {*docs, "skills"}
        cls.skills = cls.root / "skills"

    def cli(self, module, script, *args, code=0):
        p = subprocess.run([sys.executable, "-B", str(self.skills / module / "scripts" / script), *args],
                           cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p

    def test_readme_and_matrix_reach_every_bundled_skill(self):
        self.assertEqual({p.name for p in self.root.iterdir()}, self.expected)
        modules = {p.parent.name for p in self.skills.glob("*/SKILL.md")}
        self.assertEqual(len(modules), 15)
        self.assertEqual(modules, EXPECTED)
        self.assertCountEqual(self.entries, [f"framecraft-skills/skills/{m}/SKILL.md" for m in modules])
        for filename in ("README.md", "AGENTS.md"):
            doc = (self.root / filename).read_text(encoding="utf-8")
            self.assertEqual(set(re.findall(r"\(skills/([\w-]+)/SKILL\.md\)", doc)), modules, filename)
        table = (self.skills / DIRECTOR / "references/routing-matrix.md").read_text(encoding="utf-8")
        self.assertCountEqual(re.findall(r"`skills/([\w-]+)/SKILL\.md`", table), modules - {DIRECTOR})
        for module in modules:
            folder = self.skills / module
            header = (folder / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
            self.assertEqual(yaml.safe_load(header)["name"], module)
            meta = yaml.safe_load((folder / "agents/openai.yaml").read_bytes())
            self.assertIs(meta["policy"]["allow_implicit_invocation"], True)
            self.assertCountEqual(meta["policy"]["products"], ["CHAT", "CODEX"])
            self.assertIn("$" + module, meta["interface"]["default_prompt"])
            for key in ("icon_small", "icon_large"):
                self.assertTrue((folder / meta["interface"][key]).is_file())

    def test_entry_links_survive_missing_dev_tree(self):
        for doc in [*self.root.glob("*.md"), *(self.skills / DIRECTOR).rglob("*.md")]:
            for url in re.findall(r"\]\(([^)\n]+)\)", doc.read_text(encoding="utf-8")):
                path = url.split("#")[0]
                if path and not path.startswith(("https:", "http:", "mailto:")):
                    target = (doc.parent / path).resolve()
                    self.assertIn(self.root.resolve(), target.parents)
                    self.assertTrue(target.exists(), (doc, url))
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        linked = re.findall(PIN + r"/docs/visual-evidence/([\w.-]+)", readme)
        self.assertCountEqual(linked, ["README.md"] + [
            f"{scene}-{arm}.webp" for scene in ("shop", "ferry", "blue") for arm in ("before", "after")
        ])
        for name in linked:
            self.assertTrue((ROOT / "docs/visual-evidence" / name).is_file())
        for module in (VIDEO - {"tudou-single-h3"}) | {"image-prompt-reverse"}:
            notice = Path("skills", module, "LICENSE")
            self.assertEqual((self.root / notice).read_bytes(), (ROOT / notice).read_bytes())

    def test_video_entry_points_in_runtime(self):
        entry = (self.skills / DIRECTOR / "SKILL.md").read_text(encoding="utf-8")
        reverse = (self.skills / "video-prompt-reverse/SKILL.md").read_text(encoding="utf-8")
        for module in VIDEO:
            self.assertIn("$" + module, entry)
            if module != "video-prompt-reverse":
                self.assertIn(f"(../{module}/SKILL.md)", reverse)
        self.assertNotIn("如另行安装 Seedance", reverse)
        self.assertIn("单独安装", reverse)
        qc = "video-roughcut-qc"
        help_text = self.cli(qc, "roughcut_qc.py", "--help").stdout
        for option in ("probe", "verify", "concat", "--self-test"):
            self.assertIn(option, help_text)
        result = json.loads(self.cli(qc, "roughcut_qc.py", "--self-test").stdout)
        self.assertEqual(result["status"], "pass")
        self.assertGreaterEqual(result["logic_checks"], 10)
        self.assertIn(result["media"].split(":")[0], ("not_run", "unavailable"))

    def test_empty_stage_is_environment_only(self):
        x = self.cli("clean-concept-lineart", "layout_kb.py", "retrieve", "--mode", "environment",
                     "--setting", "architecture", "--case", "stage", "--family", "stage",
                     "--tags", "stairs", "support")
        data = json.loads(x.stdout)
        self.assertEqual(set(data["rules_by_mode"]), {"environment"})
        self.assertIn("E25-04", [rule["id"] for rule in data["rules_by_mode"]["environment"]])
        self.assertEqual(data["generation_inputs"], [])
        self.assertFalse(data["visual_acceptance"])

    def test_long_draft_web_settings_do_not_transfer_to_discord(self):
        # L01 explicit controls only, not an answer to the creative brief.
        prompt = 'Rehearsal notice "排练  07" --ar 3:2 --seed 256 --v 9 --draft'
        for args, code, status in ((["--platform", "web"], 0, "pass"),
                                   (["--platform", "discord"], 1, "blocked"), ([], 2, "review")):
            x = self.cli("midjourney-v9", "lint_prompt.py", *args, prompt, code=code)
            data = json.loads(x.stdout)
            self.assertEqual(data["status"], status)
            self.assertEqual(data["settings"]["resolution"]["effective"], "draft")
            self.assertFalse(data["runtime_verified"])

    def test_unbound_reference_never_becomes_a_generation_draft(self):
        module = "gpt-image-26-sunburst"
        src = self.skills / module / "assets/handoff-v2/examples/handoff.json"
        packet = json.loads(src.read_bytes())
        packet["references"] = [dict(id="base", role="style", asset_id=None,
                                     locator="unbound", use="keep exact pose",
                                     required=True, requires_native_role=False)]
        packet.pop("handoff_id")
        encoded = json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        packet["handoff_id"] = "sha256:" + sha256(encoded.encode()).hexdigest()
        upload = self.root.parent / "unbound.json"
        upload.write_text(json.dumps(packet), encoding="utf-8")
        result = json.loads(self.cli(module, "sunburst_handoff.py", str(upload), code=2).stdout)
        self.assertEqual(result["status"], "blocked")
        self.assertIn("reference binding", result["reason"])
        self.assertFalse({"text", "receipt"}.intersection(result))

    def test_h3_and_generic_outputs_after_unpacking(self):
        # Run only the bundled synthetic handoff checks in the isolated ZIP.
        result = self.cli("video-prompt-reverse", "test_video_prompt_reverse.py", "H3HandoffTests")
        self.assertIn("test_h3_text_exact_ratios_match_native_plan_and_receipt", result.stderr)
        self.assertIn("test_professional_speakers_bound_in_order_without_editing_script", result.stderr)
        self.assertNotIn("skipped", result.stderr)
