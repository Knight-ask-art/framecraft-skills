"""Local, text-only handoff skeletons and fallback contracts."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "skills"

def read(relative):
    return (ROOT / relative).read_text(encoding="utf-8")


class CreativeTemplateHandoffs(unittest.TestCase):
    def test_storyboard_local_three_tables_and_layers(self):
        entry = read("storyboard-director/SKILL.md")
        guide = read("storyboard-director/references/shot-cards.md")
        self.assertIn("references/shot-cards.md#交付骨架", entry)
        local = guide.split("## 交付骨架", 1)[1].split("## 从现场定关键帧", 1)[0]
        for term in ("L1 身份", "L2 场内状态", "L3 本镜变化", "L4 参考依据",
                     "**人物与主体清单**", "**逐镜画面与声音安排",
                     "**声音时间表", "提交时长", "片内保留区间", "各图取用及禁止迁移",
                     "静音恢复首声", "素材余量", "获准汇总时三表交齐",
                     "不强制三表", "不等于获准写提示词、制帧或提交"):
            self.assertIn(term, local)
        self.assertEqual(sum(line.startswith("| ---") for line in local.splitlines()), 3)

    def test_gallery_can_fallback_without_invented_reference(self):
        entry = read("character-reference-gallery/SKILL.md")
        fallback = entry.split("## 没有图库时直接转接", 1)[1].split("## 看图后再交付", 1)[0]
        for term in ("脚本不可用", "不能联网", "商用限制", "$composition-and-blocking",
                     "$costume-design", "单独安装", "重心", "支撑", "接触点",
                     "商用只使用用户获准素材或独立原创", "不访问非商用图库",
                     "相关绑定留待补齐", "不调用未安装的技能", "不自动联网取图"):
            self.assertIn(term, fallback)

    def test_platform_local_handoff_references_and_native_scope(self):
        for name in ("kling-video", "seedance-director"):
            with self.subTest(name=name):
                entry = read(f"{name}/SKILL.md")
                guide = read(f"{name}/references/video-shot-essentials.md")
                for section in ("运镜与重特效", "短镜压缩", "严格流程批末四项自检", "后期交接小清单"):
                    self.assertIn(f"references/video-shot-essentials.md#{section}", entry)
                    self.assertIn(f"## {section}", guide)
                for term in ("轻量多镜草案（仅文字）", "本平台的独立候选", "不代选、混写或提交其他平台",
                             "整包参考不存在时", "提示词外的", "只要提示词时仍只交词"):
                    self.assertIn(term, entry)
        kling = read("kling-video/SKILL.md")
        for term in ("主体 → 动作起止 → 环境与可见后果 → 拍法",
                     "场景｜角色｜动作时序｜镜头｜声音与风格", "3.0 发布说明最长 15 秒",
                     "25–45 秒是长单条多镜的创作示例，并非统一上限", "不继承 3.0 的字段"):
            self.assertIn(term, kling)


if __name__ == "__main__":
    unittest.main()
