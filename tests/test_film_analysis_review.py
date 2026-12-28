"""Text contract for the opt-in creative film review workflow, not a media benchmark."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
REL = "skills/framecraft/references/film-analysis-and-review.md"


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class FilmAnalysisReviewTests(unittest.TestCase):
    def test_distinct_routes(self):
        for entry, link in (
            ("AGENTS.md", REL),
            ("skills/framecraft/SKILL.md", "references/film-analysis-and-review.md"),
        ):
            with self.subTest(entry=entry):
                body = read(entry)
                rule = next(line for line in body.splitlines() if link in line)
                for term in ("参考拉片", "成片创作评价", "只分析不启动制作流程",
                             "反推提示词、技术质检、摘要或转录仍走原入口"):
                    self.assertIn(term, rule)
                self.assertLess(body.index(link), body.index("1. **严格流程**"))
        metadata = read("skills/framecraft/SKILL.md").split("---", 2)[1]
        for trigger in ("参考拉片", "全片视听分析", "成片审片"):
            self.assertIn(trigger, metadata)
        self.assertIn("成片审片", read("skills/framecraft/agents/openai.yaml"))
        matrix = read("skills/framecraft/references/routing-matrix.md")
        self.assertIn(REL, matrix)
        self.assertIn("skills/video-prompt-reverse/SKILL.md", matrix)
        self.assertIn("skills/video-roughcut-qc/SKILL.md", matrix)

    def test_evidence_review_and_limits(self):
        body = read(REL)
        for term in ("参考拉片", "自片审片", "可核事实、功能解释与未确认项",
                     "稀疏取样不等于连续观看", "没有实听不能判",
                     "逐镜", "观看进程", "重复与变化", "画声关系",
                     "最小候选操作", "锁定保留项", "复验判据",
                     "通过 / 未通过 / 待验", "技术检测通过与导演验收通过分别报告",
                     "不自动写词、生成、上传、剪辑或导出"):
            self.assertIn(term, body)
        for ref in ("../../video-prompt-reverse/SKILL.md",
                    "../../video-roughcut-qc/SKILL.md",
                    "../../storyboard-director/references/camera-movement.md"):
            self.assertIn(ref, body)
            self.assertTrue(((ROOT / REL).parent / ref).is_file())

    def test_original_regression_cases(self):
        body = read("docs/development.md").split("### 拉片与审片：全片视听叙事回归题")[1].split("### ")[0]
        for term in ("固定机位", "只有四张静帧", "声音待核", "已认可前段", "只提修改",
                     "只查片尾黑场和响度", "仅从已给原片反推", "只借原片", "并非真实回片"):
            self.assertIn(term, body)


if __name__ == "__main__":
    unittest.main()
