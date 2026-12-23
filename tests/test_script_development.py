"""Offline contracts for script development and downstream continuity."""
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree

import yaml


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/script-development"


def read(name):
    return (SKILL / name).read_text(encoding="utf-8")


class ScriptDevelopment(unittest.TestCase):
    def require(self, body, *terms):
        for term in terms:
            with self.subTest(term=term):
                self.assertIn(term, body)

    def test_entry_and_on_demand_resources(self):
        _, header, body = read("SKILL.md").split("---", 2)
        meta = yaml.safe_load(header)
        self.assertEqual(meta["name"], SKILL.name)
        self.require(meta["description"], "小说", "人物小传", "screenplay", "format-only")
        ui = yaml.safe_load(read("agents/openai.yaml"))["interface"]
        self.assertIn("# " + ui["display_name"], body)
        self.assertIn("$" + SKILL.name, ui["default_prompt"])
        for key in ("icon_small", "icon_large"):
            self.assertEqual(ElementTree.parse(SKILL / ui[key]).getroot().tag,
                             "{http://www.w3.org/2000/svg}svg")
        refs = {"character-bios.md", "pacing-and-beats.md", "shootable-script.md"}
        self.assertEqual({p.name for p in (SKILL / "references").glob("*.md")}, refs)
        for name in refs:
            self.assertIn(f"(references/{name})", body)

    def test_edit_permissions_and_handoffs(self):
        page = read("SKILL.md")
        formatting, polishing = page.split("**只排版**")[1].split("**限定润色**")
        self.require(formatting, "逐字", "标点", "场序", "台词归属", "不补戏")
        self.require(polishing, "获准段落", "作者情节", "锁定台词")
        self.require(page, "原文事实", "不冒充原著", "不自动拆镜", "$asset-bible",
                     "$storyboard-director", "开场视听", "切点", "指定平台", "multi-shot-gates.md")
        script = read("references/shootable-script.md")
        self.require(script, "逐段比对", "场头", "地点", "时段", "光线氛围", "潜台词", "集尾")

    def test_playable_bios_and_genre_choices(self):
        bios = read("references/character-bios.md")
        self.require(bios, "习惯动作", "执念", "破例", "触发", "称呼", "关系", "$asset-bible")
        pacing = read("references/pacing-and-beats.md")
        self.require(pacing, "动作", "悬疑", "写实文戏", "喜剧", "短剧", "伏笔", "回收",
                     "无需反转", "可试 3–5 秒", "微动作", "直接省去")
        for page in SKILL.rglob("*.md"):
            self.assertNotRegex(page.read_text(encoding="utf-8"),
                                r"═══|强动态|禁长发|单句≤|口型微中大|30s-60s-30s")

    def test_method_credits_match_pinned_repositories(self):
        notices = (ROOT / "NOTICES.md").read_text(encoding="utf-8").split("## 方法参考")[1]
        for repo in ("zenstory-ai/drama-skills", "jtydhr88/screenwriting-skills"):
            url = "https://github.com/" + repo
            source = read("SOURCES.md")
            pin = re.search(re.escape(url) + r"/tree/([a-f0-9]{40})\)", source).group(1)
            for doc in (source, notices):
                self.require(doc, f"{url}/tree/{pin}", f"[MIT]({url}/blob/{pin}/LICENSE)")

    def test_persistent_visible_state_is_local_to_each_shot(self):
        core = ROOT / "skills/framecraft/references/video-audio-core.md"
        rule = next(row for row in core.read_text(encoding="utf-8").splitlines()
                    if "持续状态逐镜写回" in row)
        self.require(rule, "每个看得见的镜头正文", "不能只写在批首", "抱着", "提着",
                     "伤处", "出框", "不强行扩景", "再入画", "交接")
