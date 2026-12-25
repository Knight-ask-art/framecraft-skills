"""Check real entry documents and commands in an unpacked local build.

These are explicit, hand-selected routes, not a host's skill-selection test.
No model, external program adapter, or media provider is called.
"""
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
from zipfile import ZipFile

import yaml


ROOT = Path(__file__).resolve().parents[1]
DIRECTOR = "framecraft"
PIN = "f5d5be7c3b865c60b527f03d02595d871234dd5f"
VIDEO = {"video-prompt-reverse", "tudou-single-h3", "action-choreography",
         "seedance-director", "kling-video", "happywan-video", "video-roughcut-qc"}
EXPECTED = VIDEO | {DIRECTOR, "realistic-human-skin", "realistic-photography",
                    "clean-concept-lineart", "image-prompt-reverse", "lighting-design",
                    "visual-style-library", "gpt-image-26-sunburst", "midjourney-v9", "nano-banana-3",
                    "asset-bible", "cinematic-sound", "script-development", "storyboard-director",
                    "stylized-art-direction", "graphic-poster-and-typography",
                    "character-and-commercial-sheets", "character-reference-gallery", "costume-design",
                    "set-and-environment-design", "composition-and-blocking",
                    "performance-and-acting"}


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
        self.assertEqual(len(modules), 29)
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

    def test_creator_labels_match_host_and_project_entry(self):
        docs = [(self.root / name).read_text(encoding="utf-8") for name in ("README.md", "AGENTS.md")]
        for module in ("tudou-single-h3", "asset-bible", "script-development", "character-reference-gallery", "nano-banana-3",
                       "character-and-commercial-sheets", "gpt-image-26-sunburst", "video-prompt-reverse"):
            meta = yaml.safe_load((self.skills / module / "agents/openai.yaml").read_bytes())
            entry = (self.skills / module / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("# " + meta["interface"]["display_name"], entry.splitlines())
            for doc in docs:
                self.assertIn(f"[{meta['interface']['display_name']}](skills/{module}/SKILL.md)", doc)

    def test_nb3_standalone_links_and_explicit_routing(self):
        name = "nano-banana-3"
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp).resolve() / name
            shutil.copytree(self.skills / name, folder, symlinks=True)
            self.assertFalse(any(p.is_symlink() for p in folder.rglob("*")))
            entry = (folder / "SKILL.md").read_text(encoding="utf-8")
            description = yaml.safe_load(entry.split("---", 2)[1])["description"]
            for term in ("仅在用户明确指定", "Nano Banana 3", "NB3", "gemini-nano-banana-3",
                         "未指定平台", "不自动切换"):
                self.assertIn(term, description)
            self.assertIn("不替代 Sunburst 或 Midjourney", entry)
            self.assertIn("无需总导演", entry)
            for rel in ("references/prompt-compiler.md", "references/capabilities-and-modes.md", "SOURCES.md"):
                self.assertIn(f"]({rel})", entry)
            for page in folder.rglob("*.md"):
                content = page.read_text(encoding="utf-8")
                for url in re.findall(r"\]\(([^)\n]+)\)", content):
                    if url.startswith("https://"):
                        continue
                    path, _, anchor = url.partition("#")
                    target = (page.parent / path).resolve() if path else page
                    self.assertIn(folder, target.parents, url)
                    self.assertTrue(target.is_file(), url)
                    if anchor:
                        self.assertRegex(target.read_text(encoding="utf-8"),
                                         rf"(?m)^## {re.escape(anchor)}$", url)
        for route in ("SKILL.md", "references/routing-matrix.md"):
            text = (self.skills / DIRECTOR / route).read_text(encoding="utf-8")
            self.assertIn("$nano-banana-3", text)
            self.assertIn("skills/nano-banana-3/SKILL.md", text)

    def test_nb3_modes_and_returned_files(self):
        refs = self.skills / "nano-banana-3/references"
        modes = (refs / "capabilities-and-modes.md").read_text(encoding="utf-8")
        rows, checks = modes.split("## 原文件验收")
        for model, required in {
            "gemini-nano-banana-3": ("1K/2K/4K", "8K 超分", "蒙版", "点选"),
            "gemini-nano-banana-3-transparent": ("完全孤立", "真 Alpha 透明", "假棋盘格", "白底矩形", "边缘碎粒"),
            "gemini-nano-banana-3-layers": ("3–6 层", "背景、主体、文字", "补全", "原点"),
            "可编辑分层 SVG": ("<g>", "<text>", "活文字", "无栅格纹理"),
        }.items():
            key = f"`{model}`" if model.startswith("gemini") else model
            row = next(line for line in rows.splitlines() if key in line)
            for term in required:
                self.assertIn(term, row, model)
        for term in ("JPEG", "无 Alpha PNG", "全不透明", "未达标", "不支持拆层", "不能宣称", "待核"):
            self.assertIn(term, checks)
        for term in ("background=transparent", "不要把单张透明设置套给所有层", "svg_layering", "image/svg+xml"):
            self.assertIn(term, rows)
        compiler = (refs / "prompt-compiler.md").read_text(encoding="utf-8")
        edit, brand = compiler.split("## 色号与字体")
        self.assertEqual(re.findall(r"^(\d)\. ", edit, re.M), list("1234"))
        self.assertIn("局部合成", edit)
        for term in ("#RRGGBB", "指定字体名", "载体", "写实摄影与未锁色"):
            self.assertIn(term, brand)

    def test_seedance_26_is_opt_in_and_flash_has_its_own_limits(self):
        folder = self.skills / "seedance-director"
        entry = (folder / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("只说 Seedance、指定 2.0 或 2.5 时不套用 2.6 规格", entry)
        self.assertIn("references/acting-and-dialogue.md", entry)
        heading = "旗舰与 Flash 版本核对"
        anchor = heading.lower().replace(" ", "-")
        self.assertIn(f"references/model-directing-laws.md#{anchor}", entry)
        laws = (folder / "references/model-directing-laws.md").read_text(encoding="utf-8")
        section = laws.split("## " + heading, 1)[1].split("\n## ", 1)[0]
        for suffix, expected in (("", "720p / 1080p / 4K"), ("-flash", "720p / 1080p")):
            row = next(line for line in section.splitlines() if f"dreamina-seedance-2-6{suffix}-261215" in line)
            self.assertEqual(row.split("|")[-2].strip(), expected)
        for term in ("4–30 秒", "24fps", "50 份", "30 图 / 10 视频 / 10 音频", "取消 480p 与样片模式",
                     "720p 短时长", "时间顺序", "主体全程保持在画面内", "@ImageN", "@VideoN", "@AudioN",
                     "一号一职", "编辑视频", "增加、删除、修改、替换", "向前延长", "向后延长", "延续、续写"):
            self.assertIn(term, section)

    def test_flare_and_sunburst_control_comparison(self):
        for path in ("SKILL.md", "references/capability-profile.md"):
            doc = (self.skills / "gpt-image-26-sunburst" / path).read_text(encoding="utf-8")
            for term in ("gpt-image-2.6-flare", "gpt-image-2.6-sunburst", "complexity=low",
                         "medium", "high", "同提示", "同参考", "同尺寸", "quality"):
                self.assertIn(term, doc, path)
        self.assertIn("不擅自切换", (self.skills / "gpt-image-26-sunburst/SKILL.md").read_text(encoding="utf-8"))

    def test_h3_omni_limits_and_six_sections(self):
        entry = (self.skills / "tudou-single-h3/SKILL.md").read_text(encoding="utf-8")
        for term in ("Omni Reference", "2560×1440", "24fps", "9 图 + 3 视频 + 3 音频", "合计最多 12 份",
                     "不自动上传", "不与首尾帧模式混用", "一个核心动作", "声音、光色与排除项"):
            self.assertIn(term, entry)
        contract = entry.split("## Output contract", 1)[1].split("```text", 1)[1].split("```", 1)[0]
        self.assertEqual(contract.strip().splitlines(), [
            "subject_definitions:", "summary:", "retention_analysis:", "detailed_description:",
            "overall_soundscape:", "non_diegetic_music:",
        ])

    def test_platform_index_attribution_in_runtime(self):
        notices = (self.root / "NOTICES.md").read_text(encoding="utf-8").split("## 方法参考", 1)[1]
        for module, index in (
            ("nano-banana-3", "awesome-nano-banana-3-prompts"),
            ("gpt-image-26-sunburst", "awesome-gpt-images-2.6"),
            ("tudou-single-h3", "awesome-minimax-h3-prompts"),
            ("seedance-director", "awesome-seedance-2.5-prompts"),
            ("seedance-director", "awesome-seedance-2.6-prompts"),
        ):
            sources = (self.skills / module / "SOURCES.md").read_text(encoding="utf-8")
            for page in (notices, sources):
                self.assertIn(f"https://github.com/xianyu110/{index})", page)
                self.assertIn("未复制第三方提示词", page)

    def test_only_developer_tests_removed_from_skills(self):
        source = ROOT / "skills"

        def files(root):
            return {p.relative_to(root) for p in root.rglob("*")
                    if p.is_file() and p.suffix != ".pyc"
                    and not any(part.startswith(".") or part == "__pycache__"
                                for part in p.relative_to(root).parts)}

        drivers = {p.relative_to(source) for p in source.glob("*/scripts/test_*.py")}
        self.assertTrue(drivers)
        self.assertEqual(files(self.skills), files(source) - drivers)
        for page in self.skills.rglob("*.md"):
            self.assertNotRegex(page.read_text(encoding="utf-8"), r"scripts/test_\w+\.py", page)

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
        for module in (VIDEO - {"tudou-single-h3", "happywan-video"}) | {"image-prompt-reverse", "asset-bible", "cinematic-sound"}:
            notice = Path("skills", module, "LICENSE")
            self.assertEqual((self.root / notice).read_bytes(), (ROOT / notice).read_bytes())

    def test_project_routes_reach_specific_guidance_without_a_platform(self):
        rows = (self.root / "AGENTS.md").read_text(encoding="utf-8").splitlines()
        for request, targets in (
            (("带底图局改", "去反光"), (
                "framecraft/references/director-core.md#带底图局改",
                "lighting-design/SKILL.md")),
            (("合照", "选人换场", "多图"), (
                "realistic-human-skin/references/casting.md#从不同合照分别选人",
                "realistic-human-skin/references/scene-transfer.md#操作顺序")),
            (("无参考图", "借画法", "边缘虚实"), (
                "stylized-art-direction/SKILL.md",
                "stylized-art-direction/references/2d-anime-and-illustration.md#奇幻叙事插画")),
        ):
            with self.subTest(request=request):
                row = next((line for line in rows if line.startswith("| ")
                            and all(term in line.split("|")[1] for term in request)), "")
                for target in targets:
                    self.assertIn(f"](skills/{target})", row)
                    path, _, section = target.partition("#")
                    if section:
                        page = (self.skills / path).read_text(encoding="utf-8")
                        self.assertRegex(page, rf"(?m)^#{{2,3}} {re.escape(section)}$")
                self.assertNotIn("image-prompt-reverse", row)

    def test_borrowed_edge_treatment_stays_local(self):
        art = self.skills / "stylized-art-direction/references/2d-anime-and-illustration.md"
        fantasy = art.read_text(encoding="utf-8").split("### 奇幻叙事插画", 1)[1].split("\n## ", 1)[0]
        self.assertRegex(fantasy, r"边缘虚实.*硬边.*五官.*远景.*大色块.*不.*暗黑奇幻饰品")

    def test_edit_recovery_covers_the_same_protected_details_in_each_route(self):
        for route in (
            "framecraft/references/director-core.md",
            "gpt-image-26-sunburst/SKILL.md",
            "gpt-image-26-sunburst/references/editing-and-recovery.md",
            "nano-banana-3/references/prompt-compiler.md",
            "realistic-human-skin/references/prompt-contract.md",
            "lighting-design/SKILL.md",
        ):
            with self.subTest(route=route):
                page = (self.skills / route).read_text(encoding="utf-8")
                # The stop condition and its consequences must be together.
                rollback = [line for line in page.splitlines() if "退回认可原件" in line]
                self.assertTrue(any(all(term in line for term in ("身份", "原字", "左右关系", "裁边"))
                                    for line in rollback), route)

    def test_short_brief_and_long_draft_checks_survive_compilation(self):
        core = (self.skills / "framecraft/references/director-core.md").read_text(encoding="utf-8")
        compiler = (self.skills / "gpt-image-26-sunburst/references/prompt-compiler.md").read_text(
            encoding="utf-8")
        for page in (core, compiler):
            self.assertRegex(page, r"短句.*主状态.*互动")
            self.assertRegex(page, r"长稿.*只动一个变量")
        self.assertIn("有效部分原样保留", core)
        draft, edit = core.split("## 带底图局改", 1)
        self.assertRegex(draft, r"全身.*裁脚.*只改机位句.*保持原机位角度.*退到头顶上方留空.*近脚脚尖外.*地面")
        self.assertRegex(edit.split("\n## ", 1)[0], r"文字提示不能保证区域外逐像素一致.*局部合成")
        self.assertIn("不扩写禁裁词", compiler)
        self.assertRegex(compiler, r"拍摄距离.*头顶.*脚尖.*地面")

    def test_transfer_guidance_is_reachable_and_scoped_in_standalone_skills(self):
        source = (ROOT / "shared/scene-transfer.md").read_text(encoding="utf-8")
        self.assertRegex(source, r"日景参考转夜景.*压暗户外天光与远景.*黄昏")
        for module in ("realistic-human-skin", "realistic-photography"):
            copy = self.skills / module / "references/scene-transfer.md"
            self.assertEqual(copy.read_text(encoding="utf-8"), source, module)

        for route, target in (
            ("realistic-human-skin/references/casting.md", "scene-transfer.md"),
            ("gpt-image-26-sunburst/SKILL.md", "references/text-and-references.md"),
        ):
            with self.subTest(route=route):
                page = self.skills / route
                link = re.search(r"\]\(" + re.escape(target) + r"#([^)]+)\)", page.read_text(encoding="utf-8"))
                self.assertIsNotNone(link)
                doc = (page.parent / target).read_text(encoding="utf-8")
                sections = re.split(r"(?m)^## ", doc)[1:]
                matches = [s for s in sections if s.splitlines()[0].replace("，", "") == link[1]]
                self.assertEqual(len(matches), 1, link[0])
                for term in ("单人照", "目标位", "未选同伴", "不能承诺精准隔离",
                             "旧光源", "暖边光", "原背景", "头颈朝向", "静态摆拍姿态",
                             "地标", "受光面", "视线"):
                    self.assertIn(term, matches[0], route)

    def test_new_production_skills_keep_reference_links_local(self):
        for module in ("asset-bible", "cinematic-sound", "script-development", "storyboard-director",
                       "stylized-art-direction", "graphic-poster-and-typography",
                       "character-and-commercial-sheets", "character-reference-gallery", "costume-design",
                       "set-and-environment-design", "composition-and-blocking",
                       "performance-and-acting"):
            folder = self.skills / module
            home = folder.resolve()
            for doc in folder.rglob("*.md"):
                raw = doc.read_bytes()
                self.assertNotIn(b"\r", raw, doc)
                text = raw.decode("utf-8")
                for url in re.findall(r"\]\(([^)\n]+)\)", text):
                    rel = url.strip().split("#", 1)[0]
                    if not rel or rel.startswith(("https:", "http:", "mailto:")):
                        continue
                    target = (doc.parent / rel).resolve()
                    self.assertTrue(target.is_relative_to(home), (doc, rel))
                    self.assertTrue(target.exists(), (doc, rel))
            if module in ("asset-bible", "cinematic-sound"):
                self.assertTrue((folder / "LICENSE").is_file(), module)
            else:
                self.assertTrue((folder / "SOURCES.md").is_file(), module)
            self.assertTrue((folder / "assets/icon.svg").is_file(), module)
        asset = (self.skills / "asset-bible/SKILL.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(asset.splitlines()), 140)

    def test_creative_direction_trio_wired_and_platform_neutral(self):
        trio = ("set-and-environment-design", "composition-and-blocking",
                "performance-and-acting")
        notices = (self.root / "NOTICES.md").read_text(encoding="utf-8")
        method_refs = notices.split("## 方法参考", 1)[1].split("\n## ", 1)[0]
        flag = re.compile(r"(?<![\w-])--(?:ar|v|sref|cref|stylize|chaos|seed|iw|sw|no|q|tile|turbo|niji|raw|video)\b")
        placeholders = re.compile(r"@(?:图|图片|视频|图像|Image|Video)\s*\d+", re.IGNORECASE)
        template_fields = re.compile(
            r"(?m)^\s*(?:subject_definitions|retention_analysis|detailed_description|"
            r"overall_soundscape|non_diegetic_music)\s*:"
            r"|\[\s*Shot\s+\d+\s*\]"
            r"|<(?:Subject|Image|Video|Audio)\s+\d+>"
            r"|\"?(?:handoff_id|protocol|design_revision|aspect_ratio|negative_prompt|"
            r"reference_images|first_frame|last_frame|multi_shot|base_video)\"?\s*:"
            r"|light-color-handoff/2\.0"
            r"|\b(?:duration|audio|multi_shot)\s*:\s*(?:\"?\d|true|false|\"off\"|\"on\")"
        )
        key_references = {
            "set-and-environment-design": (
                "spatial-layering-and-dressing.md",
                "era-architecture-and-props.md",
                "multiview-and-continuity.md",
            ),
            "composition-and-blocking": (
                "blocking-and-proxemics.md",
                "composition-selection-and-reframe.md",
                "multishot-rhythm-and-diagnostics.md",
            ),
            "performance-and-acting": (
                "acting-causal-chain.md",
                "dialogue-and-i2v-continuity.md",
                "facial-and-body-language.md",
            ),
        }
        copyrights = {
            "set-and-environment-design": (
                "Copyright (c) 2026 Apekshik Panigrahi",
                "Copyright (c) 2026 AI Visual Director Contributors",
            ),
            "composition-and-blocking": (
                "Copyright (c) 2026 wangzhang-wu",
                "Copyright (c) 2026 TimTsung",
            ),
            "performance-and-acting": (
                "Copyright (c) 2026 zhouwei713",
                "Copyright (c) 2026 AI Visual Director Contributors",
            ),
        }
        sources_repos = {
            "set-and-environment-design": (
                "https://github.com/62656456/ai-film-skills/tree/5fda5740853969c3dcb690b5b386dd1acc4c5f02",
                "https://github.com/apekshik/anyscene/tree/88c1daf0b47b122359c357eb502cfc1b960609a5",
                "https://github.com/jijiutong/ai-visual-director/tree/b47f664ca00c50539c5365109e9360f82170972d",
            ),
            "composition-and-blocking": (
                "https://github.com/wuwangzhang1216/DirectorSKILL/tree/c65ae0d14457053efb1e354c7e7f7e120d97fad1",
                "https://github.com/TimTsung/cinematic-composition-skill/tree/b80f6e25f8ea32f153a10981ca782045137122df",
            ),
            "performance-and-acting": (
                "https://github.com/zhouwei713/facial-expression-prompting/tree/a3236cc9b8972ce3dab998c438bfbb51542a411b",
                "https://github.com/jijiutong/ai-visual-director/tree/b47f664ca00c50539c5365109e9360f82170972d",
            ),
        }
        routing = (self.skills / DIRECTOR / "references/routing-matrix.md").read_text(encoding="utf-8")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        # Development snapshots can include skills absent from the last release.
        changelog = (self.root / "CHANGELOG.md").read_text(encoding="utf-8")
        pending, latest, released = re.split(r"(?m)^# (v\d+\.\d+\.\d+)$", changelog, maxsplit=1)
        release_notes = released.split("\n# ", 1)[0]
        count = int(re.search(r"共 (\d+) 个技能", release_notes).group(1))
        self.assertIn(f"{latest} 包含 {count} 个技能", readme)
        self.assertIn(f"releases/download/{latest}/framecraft-skills-{latest}.zip", readme)
        if pending.strip():
            self.assertTrue(pending.startswith("# 未发布\n"))
            self.assertIn(f"开发树共 {len(EXPECTED)} 个技能", pending)
            self.assertIn(f"当前开发树包含 {len(EXPECTED)} 个技能", readme)
        else:
            self.assertEqual(count, len(EXPECTED))
        for module in trio:
            folder = self.skills / module
            for rel in ("SKILL.md", "SOURCES.md", "agents/openai.yaml", "assets/icon.svg"):
                self.assertTrue((folder / rel).is_file(), (module, rel))
            self.assertGreaterEqual(len(list((folder / "references").glob("*.md"))), 3, module)
            sources = (folder / "SOURCES.md").read_text(encoding="utf-8")
            entry = (folder / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("不绑定任何生成平台语法与参数", sources)
            for ref in key_references[module]:
                self.assertTrue((folder / "references" / ref).is_file(), (module, ref))
                self.assertIn(f"references/{ref}", entry, (module, ref))
            for copyright_line in copyrights[module]:
                self.assertIn(copyright_line, sources, (module, copyright_line))
                self.assertIn(copyright_line, method_refs, (module, copyright_line))
            for url in sources_repos[module]:
                self.assertIn(url, sources, module)
                self.assertIn(url, method_refs, module)
            for key in ("SKILL.md", "SOURCES.md"):
                self.assertIn(f"(skills/{module}/{key})", method_refs, (module, key))
            self.assertIn(f"`skills/{module}/SKILL.md`", routing)
            self.assertIn(f"](skills/{module}/SKILL.md)", readme)
            self.assertIn(f"](skills/{module}/SKILL.md)", agents)
            for doc in folder.rglob("*"):
                if not doc.is_file():
                    continue
                raw = doc.read_bytes()
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), doc)
                self.assertNotIn(b"\r", raw, doc)
                if doc.suffix in (".md", ".yaml", ".svg"):
                    text = raw.decode("utf-8")
                    self.assertIsNone(flag.search(text), doc)
                    self.assertIsNone(placeholders.search(text), doc)
                    self.assertIsNone(template_fields.search(text), doc)
        # Collaboration notes may name platform modules normally; only syntax is banned.
        self.assertIn("$gpt-image-26-sunburst", (self.skills / "composition-and-blocking/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("$tudou-single-h3", (self.skills / "performance-and-acting/SKILL.md").read_text(encoding="utf-8"))
        blocking = (self.skills / "composition-and-blocking/references/blocking-and-proxemics.md").read_text(encoding="utf-8")
        for banned in ("必须改为 90° 侧拍", "一场戏至多一次", "必然都很小，这是几何事实",
                       "没有中性版本，靠视线与节奏决定是哪种", "正面双人必遮",
                       "想看清表情需靠单人反打", "靠近一个区域＝升级",
                       "仍然面向对方后退是拒绝，转身后退是逃离", "同时选与移动方向成直角的机位"):
            self.assertNotIn(banned, blocking)
        self.assertIn("用户锁定的机位、首帧、走位、反常意图与风格高于本文件一切经验参考", blocking)
        self.assertIn("可随文化、关系、环境（如拥挤电梯／地铁）与媒介调整的经验参考", blocking)
        self.assertIn("若用户要求肩并肩正面贴近并保留双人正脸，必须保留正面构图", blocking)
        self.assertIn("一步跨过两个区域", blocking)
        self.assertIn("顺轴机位同样成立", blocking)
        multishot = (self.skills / "composition-and-blocking/references/multishot-rhythm-and-diagnostics.md").read_text(encoding="utf-8")
        self.assertGreaterEqual(multishot.count("跳切、固定重复机位、监控视角与实验性剪辑"), 2)
        self.assertNotIn("单镜技法上限仍然有效（≤3）", multishot)
        composition = (self.skills / "composition-and-blocking/SKILL.md").read_text(encoding="utf-8")
        selection = (self.skills / "composition-and-blocking/references/composition-selection-and-reframe.md").read_text(encoding="utf-8")
        for text in (composition, selection):
            self.assertIn("从零设计", text)
            self.assertIn("不因超过 3 种就机械删减", text)
            self.assertNotIn("单镜技法总数 ≤3", text)
            self.assertNotIn("单镜 ≤3", text)
        acting = (self.skills / "performance-and-acting/SKILL.md").read_text(encoding="utf-8")
        director = (self.skills / DIRECTOR / "SKILL.md").read_text(encoding="utf-8")
        # Round 9: micro-expression framing, single-shot module slimming, and
        # anti-flat-light/depth rules are wired without platform syntax or color templates.
        expected_rules = (
            (acting, "景别服从核心叙事"),
            (acting, "清晰可读的距离"),
            (acting, "以用户意图为准"),
            (acting, "避免多模块合并成平淡均质画面"),
            (acting, "不预设任何固定色温或色调"),
            (composition, "景别服从核心叙事"),
            (composition, "清晰可读的距离"),
            (composition, "避免多模块合并成平淡均质画面"),
            (selection, "微表情与手部细节的可读距离"),
            (selection, "按实际动作灵活调整"),
            (director, "单镜按缺口瘦身"),
            (director, "不受模块数量限制"),
            (routing, "单镜按缺口瘦身"),
            (routing, "不受数量限制"),
        )
        for text, phrase in expected_rules:
            self.assertIn(phrase, text)
        for doc in (acting, composition, selection, director, routing):
            self.assertIsNone(flag.search(doc))
            self.assertIsNone(placeholders.search(doc))
            self.assertIsNone(template_fields.search(doc))
            for banned_tone in ("暖橙冷蓝", "青橙色调", "必须暖橙", "固定暖橙"):
                self.assertNotIn(banned_tone, doc)

    def test_original_framing_links_to_a_unique_bundled_section(self):
        # Check navigation only, not the quality of a composition or host routing.
        lead = self.skills / DIRECTOR
        entry = (lead / "SKILL.md").read_text(encoding="utf-8")
        matrix = lead / "references/routing-matrix.md"
        route = "原创单镜构图"
        self.assertIn(f"]({matrix.relative_to(lead).as_posix()}#{route})", entry)
        guide = matrix.read_text(encoding="utf-8")
        self.assertEqual(guide.splitlines().count(f"## {route}"), 1)
        section = guide.partition(f"## {route}\n")[2].partition("\n## ")[0]
        self.assertTrue(section.strip())
        self.assertIn("$storyboard-director", entry)

    def test_same_scene_view_reference_is_reachable_in_runtime(self):
        name = "same-scene-views.md"
        lead = self.skills / DIRECTOR
        guide = lead / "references" / name
        for doc, local in ((lead / "SKILL.md", "references/" + name),
                           (lead / "references/routing-matrix.md", name)):
            self.assertIn(f"]({local})", doc.read_text(encoding="utf-8"))
            self.assertEqual((doc.parent / local).resolve(), guide.resolve())
        self.assertTrue(guide.is_file())
        self.assertEqual(guide.read_bytes(), (ROOT / guide.relative_to(self.root)).read_bytes())

    def test_seedance_acting_reference_is_reachable_in_runtime(self):
        module = self.skills / "seedance-director"
        entry = (module / "SKILL.md").read_text(encoding="utf-8")
        links = re.findall(r"\]\((references/acting-and-dialogue\.md)\)", entry)
        self.assertEqual(links, ["references/acting-and-dialogue.md"])
        guide = module / links[0]
        self.assertTrue(guide.is_file())
        self.assertEqual(guide.read_bytes(), (ROOT / guide.relative_to(self.root)).read_bytes())
        for doc in (guide, module / "SOURCES.md"):
            for url in re.findall(r"\]\(([^)\n]+)\)", doc.read_text(encoding="utf-8")):
                rel = url.split("#", 1)[0]
                if rel and not rel.startswith(("https:", "http:", "mailto:")):
                    target = (doc.parent / rel).resolve()
                    self.assertTrue(target.is_relative_to(module.resolve()), (doc, rel))
                    self.assertTrue(target.is_file(), (doc, rel))
        self.assertIn("https://www.bilibili.com/video/BV1jLug6LEgp/",
                      (module / "SOURCES.md").read_text(encoding="utf-8"))
        self.assertFalse((self.skills / "seedance-acting-direction").exists())

    def test_single_skill_copy_keeps_root_license_and_notices(self):
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        notices = (self.root / "NOTICES.md").read_text(encoding="utf-8")
        for text in (readme, notices):
            self.assertIn("单独复制", text)
            self.assertIn("LICENSE", text)
            self.assertIn("NOTICES.md", text)
            self.assertIn("GPLv3", text)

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

    def test_roughcut_preview_and_silence_check_are_distinct(self):
        qc = (self.skills / "video-roughcut-qc/SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(qc, r"包根目录.*python skills/video-roughcut-qc/scripts/roughcut_qc\.py")
        self.assertRegex(qc, r"技能目录.*python scripts/roughcut_qc\.py")
        self.assertRegex(qc, r"`concat --dry-run`.*预演.*不解码音轨.*静音")
        self.assertRegex(qc, r"片尾静音.*逐镜.*`verify`.*只读解码")

    def test_color_lut_export_from_unpacked_runtime(self):
        with tempfile.TemporaryDirectory(prefix="look-") as path:
            work = Path(path)
            cube = work / "my look.cube"
            receipt = json.loads(self.cli("visual-style-library", "export_lut.py",
                                          "--card", "sequence", "--size", "17",
                                          "--strength", "0.6", "-o", str(cube)).stdout)
            self.assertEqual(receipt["sha256"], sha256(cube.read_bytes()).hexdigest())
            self.assertEqual(receipt["domain"], "BT709 RGB full")
            self.assertEqual(receipt["samples"], 17 ** 3)

    def test_color_lut_round_trip_from_unpacked_runtime(self):
        with tempfile.TemporaryDirectory(prefix="look-") as path:
            work = Path(path)
            cube = work / "my look.cube"
            receipt = json.loads(self.cli("visual-style-library", "export_lut.py",
                                          "--card", "sequence", "--size", "17",
                                          "--strength", "0.6", "-o", str(cube)).stdout)
            self.assertEqual(receipt["sha256"], sha256(cube.read_bytes()).hexdigest())
            self.assertEqual(receipt["domain"], "BT709 RGB full")
            self.assertEqual(receipt["samples"], 17 ** 3)
            message = "ffmpeg and ffprobe are required for the LUT render round trip"
            if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
                if os.environ.get("FRAMECRAFT_REQUIRE_MEDIA") == "1":
                    self.fail(message)
                self.skipTest(message)
            filters = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], check=True,
                                     capture_output=True, text=True, encoding="utf-8").stdout
            encoders = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], check=True,
                                      capture_output=True, text=True, encoding="utf-8").stdout
            if not all(name in filters for name in ("colorspace", "lut3d", "blackdetect",
                                                     "silencedetect", "ebur128")) or "libx264" not in encoders:
                message = "FFmpeg lacks required filters or libx264 for the LUT render round trip"
                if os.environ.get("FRAMECRAFT_REQUIRE_MEDIA") == "1":
                    self.fail(message)
                self.skipTest(message)
            files = []
            for index, profile in enumerate(("bt709", "smpte170m")):
                clip = work / f"clip {index}.mp4"
                subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
                                "-f", "lavfi", "-i", "color=c=0x907060:s=48x32:r=25:d=0.48",
                                "-vf", f"setsar=1,setparams=colorspace={profile}:color_primaries={profile}:color_trc={profile}:range=limited",
                                "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                                "-color_range", "tv", "-colorspace", profile,
                                "-color_primaries", profile, "-color_trc", profile, str(clip)],
                               capture_output=True, check=True)
                files.append(str(clip))
            output = work / "approved look.mp4"
            args = ("concat", *files, "-o", str(output), "--normalize", "--canvas", "48x32",
                    "--fps", "25", "--bt709", "--lut", str(cube), "--lut-sha256", receipt["sha256"])
            preview = json.loads(self.cli("video-roughcut-qc", "roughcut_qc.py", *args).stdout)
            self.assertEqual(preview["status"], "dry_run")
            self.assertFalse(output.exists())
            result = json.loads(self.cli("video-roughcut-qc", "roughcut_qc.py", *args, "--execute").stdout)
            self.assertEqual(result["status"], "written")
            self.assertTrue(output.is_file())
            self.assertEqual(result["color"]["lut"]["sha256"], receipt["sha256"])
            self.assertEqual(result["postcheck"]["color"], {
                "pix_fmt": "yuv420p", "color_range": "tv", "color_space": "bt709",
                "color_primaries": "bt709", "color_transfer": "bt709",
            })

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
        scripts = self.skills / "video-prompt-reverse/scripts"
        driver = ROOT / "skills/video-prompt-reverse/scripts/test_video_prompt_reverse.py"
        self.assertFalse((scripts / driver.name).exists())
        result = subprocess.run(
            [sys.executable, "-B", str(driver), "H3HandoffTests"],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8",
            env={**os.environ, "FRAMECRAFT_TEST_REVERSE_DIR": str(scripts)},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("test_h3_text_exact_ratios_match_native_plan_and_receipt", result.stderr)
        self.assertIn("test_professional_speakers_bound_in_order_without_editing_script", result.stderr)
        self.assertNotIn("skipped", result.stderr)
