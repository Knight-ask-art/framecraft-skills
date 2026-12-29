"""Contract for generic, explicitly requested non-specialized targets."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "skills/framecraft/references/generic-platform-handoff.md"


class GenericPlatformHandoff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = REF.read_text(encoding="utf-8")

    def test_fallback_is_explicit_and_preserves_existing_gate(self):
        for phrase in ("仅用户明确点名", "未点名用中立自然语言", "不主动推荐或切换平台",
                       "具备专精技能", "继承原任务", "仅在用户要核心词时才编译",
                       "正式多镜不越级", "各目标独立草拟", "实际选定或换平台"):
            self.assertIn(phrase, self.doc)

    def test_named_targets_and_capabilities_are_conditional(self):
        for target in ("Veo", "Runway", "Sora", "FLUX", "ComfyUI"):
            self.assertIn("| " + target, self.doc)
        for phrase in ("当前工具说明", "厂商官方版本文档", "已核 / 待核 / 不支持",
                       "不冒称可直接提交", "是工作流宿主而不是单一模型",
                       "不伪造可导入 JSON", "不虚构 Runway、FLUX 或 ComfyUI CLI 目标",
                       "有独立负面词输入且确有风险才另给"):
            self.assertIn(phrase, self.doc)

    def test_minimal_schema_separates_text_and_actual_controls(self):
        for field in ("目标与任务", "输入", "正文", "输出与限制", "验收"):
            self.assertIn("| " + field + " |", self.doc)
        for phrase in ("非 API / workflow JSON", "无图不虚构附件或绑定",
                       "区分片内设计时间和实际单次提交", "未见只交待验观察点",
                       "禁止自动上传、生成、执行节点", "不写时长参数",
                       "不另附负面词、采样参数"):
            self.assertIn(phrase, self.doc)
        self.assertNotIn("```json", self.doc)


if __name__ == "__main__":
    unittest.main()
