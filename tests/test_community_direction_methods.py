"""Static route/guard checks, not empirical director-agent or media evaluations."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class CommunityDirectionMethods(unittest.TestCase):
    def test_optional_creative_and_style_routes(self):
        for p in ("AGENTS.md", "skills/framecraft/SKILL.md"):
            text = read(p)
            for item in ("情绪空泛", "观众信息", "惊喜画风"):
                self.assertIn(item, text, (p, item))
        viewer = read("skills/framecraft/references/viewer-information.md")
        for item in ("当前景别下真能分辨的证据", "输入已锁静音", "反事实检查",
                     "有意停顿、重复、空镜", "不能从文字预案声称观众"):
            self.assertIn(item, viewer)
        styles = read("skills/visual-style-library/references/selection.md")
        for item in ("用户明确要开放风格探索", "媒介允许变化才比较媒介",
                     "没见图不能说已提取", "只给一个文字建议", "不自动调用随机脚本或生成接口"):
            self.assertIn(item, styles)
        self.assertIn("references/selection.md#用户要求惊喜画风或几版视觉方向时",
                      read("skills/visual-style-library/SKILL.md"))

    def test_optional_continuous_space_rehearsal(self):
        entry = read("skills/storyboard-director/SKILL.md")
        self.assertIn("按需参考 `skills/composition-and-blocking/references/multishot-rhythm-and-diagnostics.md`", entry)
        self.assertIn("独立安装缺该文档", entry)
        comp = read("skills/composition-and-blocking/references/multishot-rhythm-and-diagnostics.md")
        for item in ("首、中、尾及切点两侧", "纯草图、2D 平移缩放、参数或工程文件均不得称为已执行三维预演",
                     "时长不匹配处明确标记", "不增加付费试生成", "不自行安装工具"):
            self.assertIn(item, comp)

    def test_failure_ownership_not_fabricated_cause(self):
        repair = read("skills/framecraft/references/creative-repair-and-budget.md")
        for item in ("失败不等于未扣费", "实际平台能力", "设计与编译",
                     "素材与回片连续性", "剪辑与声音", "不把分类当因果结论",
                     "只有成片截图时这两种原因都未确认", "不能因分类为执行故障而自动重试"):
            self.assertIn(item, repair)
        self.assertIn("creative-repair-and-budget.md#先定位返修归属",
                      read("skills/framecraft/references/film-analysis-and-review.md"))

    def test_pinned_sources_and_manual_regressions(self):
        notices = read("NOTICES.md")
        for repo, sha in (
            ("smixs/visual-skills", "df65a20f68f46ec36314a0b77fbf446da86b1f23"),
            ("AustinZ21/cinematic-skills", "0e5b3fe575740cd022d9ffdec7b7568684c885a5"),
            ("62656456/ai-film-skills", "5fda5740853969c3dcb690b5b386dd1acc4c5f02"),
            ("sb-dev/video-production-skills", "5e82bb9a188d3cfc83cae0979cc39737011411b9"),
        ):
            self.assertIn(f"https://github.com/{repo}/tree/{sha}", notices)
            self.assertIn(f"https://github.com/{repo}/blob/{sha}/LICENSE", notices)
        self.assertIn("Serge Shima", notices)
        cases = read("docs/development.md").split("### 社区方法吸收：导演决策、空间预演与返修归属复测", 1)[1].split("### ",1)[0]
        for item in ("固定双人远景", "锁真实摄影", "无抽签工具", "一次45秒", "切早了", "只有一张成片截图", "暂无文件", "不代表真实模型行为"):
            self.assertIn(item, cases)


if __name__ == "__main__":
    unittest.main()
