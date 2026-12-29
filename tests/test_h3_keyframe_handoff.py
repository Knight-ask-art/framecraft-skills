"""Offline contracts for the revised H3 entry and image/video handoffs."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def entry(name):
    return (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")


class H3KeyframeHandoff(unittest.TestCase):
    def test_h3_single_source_for_timing_and_format(self):
        page = entry("tudou-single-h3")
        self.assertNotIn("using 6 seconds only as a fallback", page)
        self.assertNotIn("## Scope and defaults", page)
        self.assertIn("4–15 整秒", page)
        self.assertIn("动作与对白自然需要选合规整秒", page)
        heads = page.split("## Output contract", 1)[1].split("```text", 1)[1].split("```", 1)[0]
        self.assertEqual(heads.strip().splitlines(), ["subject_definitions:", "summary:", "retention_analysis:",
                         "detailed_description:", "overall_soundscape:", "non_diegetic_music:"])

    def test_h3_retains_reference_and_audio_contracts(self):
        page = entry("tudou-single-h3")
        for term in ("extraction_only", "attribute_transfer", "fully_preserved",
                     "唯一指定身份", "不改锁定主体编号", "LoRA", "<d>...</d>",
                     "声音标签", "不承诺分批声线相同", "未指定默认不添加配乐"):
            with self.subTest(term=term):
                self.assertIn(term, page)

    def test_happywan_local_batch_check_and_handoff(self):
        page = entry("happywan-video")
        for term in ("提交时长与片内保留区间", "H3 六段主体编号检查本平台不适用",
                     "实际模式及槽位零混用", "声音与静音落点进时间线",
                     "首次错位及持续区间", "预期与实际对白时间窗", "$video-roughcut-qc",
                     "不能声称 QC 可转录、自动修口型、克隆音色或混音",
                     "单独安装只出文字交接清单"):
            with self.subTest(term=term):
                self.assertIn(term, page)

    def test_nb3_keyframes_and_layer_handoff(self):
        page = entry("nano-banana-3")
        for term in ("$asset-bible", "已批准关键帧", "画幅/实际像素",
                     "主体朝向", "动作方向及余量", "尾帧可达性", "透明边缘",
                     "整张核对拼图仅供人工核对", "没有实图或原文件",
                     "不能宣称素材通过", "不混首尾帧与互斥参考模式"):
            with self.subTest(term=term):
                self.assertIn(term, page)

    def test_draft_and_platform_boundaries(self):
        for name in ("tudou-single-h3", "happywan-video", "nano-banana-3"):
            page = entry(name)
            self.assertIn("轻量多镜草案（文字范围）", page)
            self.assertIn("多平台对照", page)


if __name__ == "__main__":
    unittest.main()
