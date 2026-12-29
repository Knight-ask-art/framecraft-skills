"""Offline contract checks for video VFX design, routing and boundaries."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
GUIDE = "skills/framecraft/references/dynamic-look-and-effects.md"
PLATFORMS = ("kling-video", "seedance-director", "happywan-video", "tudou-single-h3")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class VfxDesignContract(unittest.TestCase):
    def require(self, text, *terms):
        for term in terms:
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_vfx_guide_covers_taxonomy_routing_integration_and_qc(self):
        guide = read(GUIDE)
        self.require(
            guide,
            "火焰、火星与热浪",
            "雷电与电弧",
            "水浪、雨雾与寒冰",
            "烟尘、爆破与碎屑",
            "能量场、法术与传送门",
            "科幻全息、机械与流体变形",
            "消散与解离",
            "单段直出较稳",
            "优先首尾帧 + 过渡介质或分段接力",
            "优先拍干净底片留给后期合成",
            "局部照亮与色溢",
            "前后遮挡与景深一致",
            "空气与材质扰动",
            "退去后的场地物理留痕",
            "视频特效回片排障",
            "每次只改一个变量",
            "没有风、粒子、炫光、相机晃动的要求或画面依据，就不增加",
        )

    def test_vfx_guide_reaches_director_matrix_platforms_and_qc(self):
        for path in (
            "AGENTS.md",
            "skills/framecraft/references/routing-matrix.md",
            "skills/video-roughcut-qc/SKILL.md",
        ):
            with self.subTest(path=path):
                self.assertIn(GUIDE, read(path))
        self.assertIn("](references/dynamic-look-and-effects.md)", read("skills/framecraft/SKILL.md"))
        self.assertIn("](dynamic-look-and-effects.md)", read("skills/framecraft/references/video-audio-core.md"))
        for name in PLATFORMS:
            with self.subTest(platform=name):
                body = read(f"skills/{name}/SKILL.md")
                if name in ("kling-video", "seedance-director"):
                    local_ref = "references/video-shot-essentials.md"
                    self.assertIn(f"]({local_ref}", body)
                    self.assertIn(GUIDE, body)
                    body += read(f"skills/{name}/{local_ref}")
                self.require(body, "实景四层联动", "过渡介质", "干净底片交后期合成", "未要求特效不添加", GUIDE)

    def test_vfx_benchmark_covers_media_routing_and_plain_realism(self):
        bench = read("benchmarks/vfx-design.md")
        for code in [f"V{i:02d}" for i in range(1, 11)]:
            self.assertIn(code, bench)
        self.require(bench, "写实电影", "2D 赛璐璐", "定格黏土", "全息", "只诊断", "不要任何发光特效")
        self.assertIn("vfx-design.md", read("benchmarks/README.md"))
