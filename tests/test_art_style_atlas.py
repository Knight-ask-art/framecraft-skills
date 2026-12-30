"""Contract tests for the stylized art-style atlas and I2V medium-preservation guide."""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
ATLAS = "skills/stylized-art-direction/references/art-style-atlas.md"
COMMIT = "b3ed78f9c374c21ea9cd277eaf7b1bdb99a5c6fa"


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class ArtStyleAtlasTests(unittest.TestCase):
    def test_atlas_covers_six_lineages_32_directions_and_i2v_rules(self):
        path = ROOT / ATLAS
        raw = path.read_bytes()
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", raw)
        body = raw.decode("utf-8")

        for heading in (
            "### 一、独立与传统二维动画（10）",
            "### 二、绘画与装饰插画（9）",
            "### 三、风格化三维 CG（5）",
            "### 四、手工定格与纸艺（4）",
            "### 五、奇幻实拍与生物光影像（3）",
            "### 六、混合媒介（1）",
            "## 非写实画风转视频（I2V）六条动态保媒介法则",
        ):
            self.assertIn(heading, body)

        rows = [
            line for line in body.splitlines()
            if line.startswith("| ") and not line.startswith("| 方向 |") and not line.startswith("| ---")
        ]
        self.assertEqual(len(rows), 32)

        for term in (
            "先定一对材质反差",
            "配色与题材解耦",
            "不从单图断定制作工艺",
            "分层视差",
            "附着在形体与绘画表面",
            "轻微定格顿帧节奏",
            "纸片滑入、翻折",
            "次级细节",
            "组织内部透光",
        ):
            self.assertIn(term, body)

        # No platform syntax or external relative links escaping stylized-art-direction.
        self.assertIsNone(re.search(r"(?<![\w-])--(?:ar|v|sref|cref|stylize|no|niji)\b", body))
        self.assertIsNone(re.search(r"\]\(\.\./", body))

    def test_wired_and_attributed_with_exclusions(self):
        entry = read("skills/stylized-art-direction/SKILL.md")
        self.assertIn("](references/art-style-atlas.md)", entry)

        matrix = read("skills/framecraft/references/routing-matrix.md")
        self.assertIn("艺术画风谱系与转视频保媒介规则", matrix)

        for doc in ("skills/stylized-art-direction/SOURCES.md", "NOTICES.md"):
            text = read(doc)
            self.assertIn(f"https://github.com/lukaizj/prompt-gallery/tree/{COMMIT}", text)
            self.assertIn("Copyright (c) 2026 lukaizj", text)
            self.assertIn("MIT", text)
            self.assertIn("27,036", text)


if __name__ == "__main__":
    unittest.main()
