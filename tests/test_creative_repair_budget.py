"""Static contracts for bounded prompt repair and budget-sensitive planning.
The examples are manual regression questions, not recorded host or generation tests.
"""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
REL = "skills/framecraft/references/creative-repair-and-budget.md"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class CreativeRepairBudget(unittest.TestCase):
    def test_opt_in_routes(self):
        for filename, link in (
            ("AGENTS.md", REL), ("skills/framecraft/SKILL.md", "references/creative-repair-and-budget.md"),
            ("skills/framecraft/references/short-form-recipes.md", "creative-repair-and-budget.md"),
            ("skills/framecraft/references/multi-shot-gates.md", "creative-repair-and-budget.md"),
            ("skills/framecraft/references/routing-matrix.md", "creative-repair-and-budget.md"),
            ("skills/framecraft/references/film-analysis-and-review.md", "creative-repair-and-budget.md"),
        ):
            self.assertIn(link, read(filename), filename)
        for filename in ("AGENTS.md", "skills/framecraft/SKILL.md"):
            body = read(filename)
            self.assertLess(body.index("局部翻车仅诊断或返修"), body.index("1. **严格流程**"))
            self.assertIn("不追加生成次数", body)

    def test_project_and_generic_routes_reach_real_references(self):
        for path in ("skills/framecraft/references/generic-platform-handoff.md",
                     "skills/asset-bible/references/project-layout.md"):
            self.assertTrue((ROOT / path).is_file())
            self.assertIn(path, read("AGENTS.md"))
            target = Path(path).name
            for entry in ("skills/framecraft/SKILL.md", "skills/framecraft/references/routing-matrix.md"):
                self.assertIn(target, read(entry))
        self.assertIn("用户点名但没有专精技能", read("skills/framecraft/references/multi-shot-gates.md"))
        self.assertIn("不交假可执行词", read("skills/framecraft/references/multi-shot-gates.md"))
        for entry in ("AGENTS.md", "skills/framecraft/SKILL.md",
                      "skills/framecraft/references/multi-shot-gates.md"):
            strict = read(entry).split("选定或更换图像或视频平台、渠道或画风，立即停下", 1)[1]
            for term in ("没有专精技能的目标", "generic-platform-handoff.md",
                         "为本分支必读", "仅在获准范围可交条件文字稿",
                         "实际提交能力或规格待核时不得提交", "已核硬冲突先停",
                         "不放宽必要实图与其他硬条件"):
                self.assertIn(term, strict.split("\n", 1)[0], entry)


    def test_minimal_repair_requires_evidence_and_protects_locks(self):
        repair = read(REL).split("## 翻车快修")[1].split("## 省积分与一次生成预算")[0]
        for term in ("未实看", "截图只证明该帧可见状态", "不证明运动、持续区间、听感或致因",
                     "可能的触发语句／其他原因（假设或待核）", "旧句 → 新句", "保留锁", "最小复验",
                     "只引实际提供的旧句", "不伪造差分", "不凭单张图断言",
                     "只求诊断不改词", "未授权的部分照留", "不自动重抽", "未看到修后证据写待验",
                     "单次失败仅为本案观察", "film-analysis-and-review.md", "feedback-learning.md"):
            self.assertIn(term, repair)

    def test_paper_first_preserves_hard_limits_and_authorization(self):
        budget = read(REL).split("## 省积分与一次生成预算")[1]
        for term in ("默认先零成本纸面审查和已有资产/回片复核", "用户只够一次 45 秒生成",
                     "不能额外要求付费试样", "不把预审称为实际生成质量已验",
                     "指定入口无法单次提交 45 秒", "不偷偷换入口或分段",
                     "未知计费标待核", "先提有针对性的低成本试样计划",
                     "实际降低规格须用户明确同意，生成另获授权",
                     "保留首帧/首尾帧/参考绑定等实际输入模式",
                     "不授权额外测试、重抽或失败自动重试", "仅需文本就停在文本"):
            self.assertIn(term, budget)
        for phrase in ("没有原词", "积分只能一次生成 45 秒", "可以降低分辨率", "非实际宿主/生成测试"):
            self.assertIn(phrase, read(REL))


if __name__ == "__main__":
    unittest.main()
