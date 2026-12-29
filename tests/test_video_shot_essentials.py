"""Shared video execution rules are local to each installed skill."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("framecraft", "kling-video", "seedance-director")
REFERENCE = "references/video-shot-essentials.md"


class VideoShotEssentials(unittest.TestCase):
    def test_mirrors_are_exact_and_reachable_from_local_entry(self):
        canonical = (ROOT / "shared/video-shot-essentials.md").read_bytes()
        for name in MODULES:
            with self.subTest(name=name):
                folder = ROOT / "skills" / name
                self.assertEqual((folder / REFERENCE).read_bytes(), canonical)
                entry = (folder / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(REFERENCE, entry)

    def test_common_reference_is_self_contained_and_gated(self):
        source = (ROOT / "shared/video-shot-essentials.md").read_text(encoding="utf-8")
        self.assertNotIn("skills/", source)
        self.assertNotRegex(source, r"\]\(\.\./")
        checks = source.split("## 严格流程批末四项自检", 1)[1].split("## 后期交接小清单", 1)[0]
        self.assertEqual(len(re.findall(r"(?m)^- \[ \]", checks)), 4)
        for term in ("仅已进入严格流程", "快速草稿不冒称验收", "未核写待核",
                     "不适用注明", "不套 H3 格式", "回读最终", "须改变锁定项则停问"):
            self.assertIn(term, checks)
        post = source.split("## 后期交接小清单", 1)[1]
        for term in ("实际将某项分流后期", "建议剪辑点", "变速倍率",
                     "精确文字/UI", "图层位置", "未定写待核", "必须复验"):
            self.assertIn(term, post)
        self.assertIn("不增加备忘", post)


if __name__ == "__main__":
    unittest.main()
