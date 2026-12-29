"""Offline contract checks for camera movement design, routing and boundaries."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
GUIDE = "skills/storyboard-director/references/camera-movement.md"
PLATFORMS = ("kling-video", "seedance-director", "happywan-video", "tudou-single-h3")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class CameraMovementContract(unittest.TestCase):
    def require(self, text, *terms):
        for term in terms:
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_guide_covers_six_elements_routes_and_guardrails(self):
        guide = read(GUIDE)
        self.require(
            guide,
            "固定机位是合法选择",
            "起幅",
            "主运动与方向",
            "速度与起止节奏",
            "可见参照幅度",
            "落幅与保护区",
            "触发动机",
            "主体动与机位动分开写",
            "补偿运动",
            "后拉揭示",
            "越过障碍的升镜",
            "甩镜",
            "急推",
            "希区柯克变焦",
            "变速",
            "推近 + 横摇 + 变焦",
            "环绕 + 猛烈手持",
            "首尾帧可达性",
            "一镜到底",
            "每次只改一个变量",
        )

    def test_camera_movement_reaches_director_storyboarding_and_qc(self):
        for path in (
            "AGENTS.md",
            "README.md",
            "skills/framecraft/SKILL.md",
            "skills/framecraft/references/video-audio-core.md",
            "skills/framecraft/references/routing-matrix.md",
            "skills/framecraft/references/multi-shot-gates.md",
            "skills/video-roughcut-qc/SKILL.md",
        ):
            with self.subTest(path=path):
                self.assertIn(GUIDE, read(path))
        self.assertIn("](references/camera-movement.md)", read("skills/storyboard-director/SKILL.md"))

    def test_video_platforms_enforce_motion_sentence_and_static_lock(self):
        for name in PLATFORMS:
            with self.subTest(platform=name):
                body = read(f"skills/{name}/SKILL.md")
                if name in ("kling-video", "seedance-director"):
                    local_ref = "references/video-shot-essentials.md"
                    self.assertIn(f"]({local_ref}", body)
                    self.assertIn(GUIDE, body)
                    body += read(f"skills/{name}/{local_ref}")
                self.require(
                    body,
                    "起幅",
                    "可见参照幅度",
                    "落幅",
                    "留框补偿运动",
                    "甩镜",
                    "希区柯克变焦",
                    "已锁定的固定机位照留",
                    GUIDE,
                )

    def test_move_layers_disambiguation_and_evidence_boundary(self):
        guide = read(GUIDE)
        self.require(
            guide,
            "视点",
            "空间路径",
            "稳定质感",
            "时间结构",
            "主观镜头（POV）与 FPV 穿行",
            "横滚与固定倾斜构图",
            "长镜头与慢动作",
            "只有静帧不能判断实际轨迹",
        )
        self.assertIn("0e5b3fe575740cd022d9ffdec7b7568684c885a5", read("skills/storyboard-director/SOURCES.md"))

    def test_camera_benchmark_covers_core_and_static_cases(self):
        bench = read("benchmarks/camera-movement.md")
        for code in [f"C{i:02d}" for i in range(1, 13)]:
            self.assertIn(code, bench)
        self.require(bench, "后拉揭示", "机械臂", "希区柯克变焦", "一镜到底", "微推", "只诊断", "固定机位")
        self.assertIn("camera-movement.md", read("benchmarks/README.md"))
