"""Contract tests for Seedance 2.6 playbook and high-risk complex action orchestration."""
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PLAYBOOK = "skills/seedance-director/references/seedance-26-playbook.md"
LINTER = ROOT / "skills/seedance-director/scripts/lint_prompt.py"
WOODFANTASY_COMMIT = "d21843db24bca14f222b8b1ef4bc044ea11d2a87"

BAD_V6_PROMPT = """高速利落、电影级、绝不拖沓。
| 镜号 | 内容 |
| --- | --- |
[0–4秒] 两骑沿土路逼近。
[4–9秒] 金色螺旋围绕矛锋旋转，碰撞刹那耀眼白光吞没接触点。
[9–15秒] 高空俯拍两骑继续追逐。
[15–17秒] 接住仍伏在低处的吕布继续躲避。
[17–25秒] 金色气旋与紫色光弧碰撞，爆发、气浪、火星、尘土同时炸开，双骑交锋，对白喊杀，横移环绕推近，风雪碎屑漫天。
完全参考@视频1
"""

GOOD_V6_PROMPT = """写实电影 CG，30 秒古道双骑高速对冲，全程实速无慢动作，禁慢镜与定格，接点必见。
[0–4秒] 同侧低机位横移跟拍，两骑沿土路相向逼近，前景枯树向后退，右骑举长戟，左骑横刀。
[4–6秒] 高空俯拍交代两骑方位，土路在画面中间向远处收窄。
[6–10秒] 切换贴地低机位，右骑长戟前探，左骑横刀格挡，接触点清晰无白光遮挡，兵器受击立即改向，右骑肩背前倾。
[10–14秒] 两骑错身分开，左骑勒缰减速，右骑借惯性冲出，前景木桩掠过。
[14–18秒] 左骑调转马头，右骑回身举戟，距离重新逼近，马蹄带起贴地尘浪。
[18–22秒] 横移跟拍两骑再次靠近，长戟横劈，横刀上架，火星沿切线少量飞出，受力沉顿回弹。
[22–26秒] 右骑长戟被震偏，左骑趁势压进，右骑坐骑侧移失衡，气旋只借贴地尘流与发丝表现、不形成规则光圈，接触点清晰。
[26–28秒] 右骑稳住重心甩开半步，左骑收刀驻马，土路留两道蹄痕。
[28–30秒] 两骑相隔一骑身停住，接触点清晰无白光遮挡，气旋只借贴地尘流与发丝表现、不形成规则光圈，全程实速无慢动作，末帧清晰收束。
"""


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class Seedance26AndComplexActionTests(unittest.TestCase):
    def test_seedance26_playbook_covers_tiers_editing_multimodal_audio_and_failures(self):
        path = ROOT / PLAYBOOK
        raw = path.read_bytes()
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", raw)
        body = raw.decode("utf-8")

        for term in (
            "10 图 / 5 视频 / 5 音频 = 20 份",
            "不会复现同一条成片",
            "真人人脸不可直接作为参考图/视频上传",
            "效果预设",
            "稳定性甜区",
            "全模态参考三栏绑定",
            "禁止迁移什么",
            "冲突仲裁",
            "视频编辑六件套",
            "ratio=adaptive",
            "duration=-1",
            "音轨分离编辑",
            "双向视频延长",
            "先编辑再延长",
            "11 种语言",
            "语气和音色参考@视频N",
            "八类高发故障",
            "Tier 5–6",
        ):
            self.assertIn(term, body)

        # Keep relative links inside skills/seedance-director/ and avoid platform flags.
        self.assertIsNone(re.search(r"\]\(\.\./", body))
        self.assertIsNone(re.search(r"(?<![\w-])--(?:ar|v|sref|cref|stylize|no|niji)\b", body))

    def test_six_step_high_risk_action_orchestration_wired_at_director_and_seedance(self):
        core = read("skills/framecraft/references/video-audio-core.md")
        playbook = read(PLAYBOOK)
        for doc in (core, playbook):
            for term in (
                "奇观递进与高潮",
                "跨镜状态账本",
                "上镜终态 = 下镜初态",
                "单镜主要观看任务驱动运镜",
                "光效绝不遮接点",
                "纯自然语言",
                "两次独立验收",
                "终词预审",
                "回片",
            ):
                self.assertIn(term, doc)

        director = read("skills/framecraft/SKILL.md")
        self.assertIn("references/video-audio-core.md#高风险复杂武戏联合编排", director)
        self.assertIn("$action-choreography", director)

        seedance = read("skills/seedance-director/SKILL.md")
        self.assertLessEqual(len(seedance.splitlines()), 130)
        self.assertIn("](references/seedance-26-playbook.md)", seedance)
        self.assertIn("高风险复杂武戏", seedance)

        vfx = read("skills/framecraft/references/dynamic-look-and-effects.md")
        for term in (
            "动作与视效联合验收硬底线",
            "光效遮住关键接触点，再漂亮也不能算动作设计成功",
            "来自谁",
            "消退后留下了什么物理结果",
        ):
            self.assertIn(term, vfx)

    def test_complex_action_benchmark_and_mit0_attribution(self):
        bench = read("benchmarks/complex-action-showcase.md")
        for case_id in ("A01", "A02", "A03", "A04", "A05", "A06"):
            self.assertIn(f"| {case_id} |", bench)
        self.assertIn("绝不能替代真实武戏视频生成验收", bench)
        self.assertIn("complex-action-showcase.md", read("benchmarks/README.md"))

        for doc in ("skills/seedance-director/SOURCES.md", "NOTICES.md"):
            text = read(doc)
            self.assertIn(f"https://github.com/woodfantasy/Seedance-ShotDesign-Skills/tree/{WOODFANTASY_COMMIT}", text)
            self.assertIn("MIT-0", text)

    def run_linter(self, *args, input_text=None):
        return subprocess.run(
            [sys.executable, "-B", "-S", str(LINTER), *args],
            cwd=ROOT,
            input=input_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )

    def lint_json(self, *args, input_text=None):
        proc = self.run_linter(*args, input_text=input_text)
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            self.fail(f"linter 输出不是有效 JSON: {exc}\nstdout={proc.stdout}\nstderr={proc.stderr}")
        return proc, data

    def test_linter_self_test_runs_under_isolated_python(self):
        proc, data = self.lint_json("--self-test")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(data["status"], "pass")
        self.assertTrue(all(item["passed"] for item in data["checks"]))

    def test_linter_flags_all_v6_bad_prompt_fixture_rules(self):
        with tempfile.TemporaryDirectory() as temp:
            prompt_file = Path(temp) / "bad_v6.txt"
            prompt_file.write_text(BAD_V6_PROMPT, encoding="utf-8", newline="\n")
            proc, data = self.lint_json(
                "--file", str(prompt_file), "--mode", "action", "--realistic",
                "--duration", "30", "--json",
            )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertEqual(data["status"], "fail")
        self.assertGreaterEqual(data["error_count"], 1)
        codes = {item["code"] for item in data["findings"]}
        for expected in (
            "internal-table-leak",
            "contact-occlusion-conflict",
            "geometric-vfx-trap",
            "vfx-stack-overload",
            "slogan-adjective-noise",
            "action-beat-stagnation",
            "overhead-dwell-too-long",
            "action-replay-risk",
            "shot-concurrent-overload",
            "broad-ref-transfer",
        ):
            with self.subTest(code=expected):
                self.assertIn(expected, codes)
        for item in data["findings"]:
            self.assertEqual({"code", "severity", "message", "matched", "fix_hint"}, set(item))
            self.assertIn(item["severity"], ("ERROR", "WARN"))
            self.assertTrue(item["matched"])
            self.assertTrue(item["fix_hint"])

    def test_linter_good_v6_prompt_has_no_false_positives(self):
        self.assertIn(
            "接触点清晰无白光遮挡，气旋只借贴地尘流与发丝表现、不形成规则光圈，全程实速无慢动作",
            GOOD_V6_PROMPT,
        )
        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--duration", "30", "--json", GOOD_V6_PROMPT,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(data["error_count"], 0)
        self.assertEqual(data["warning_count"], 0, data["findings"])
        codes = {item["code"] for item in data["findings"]}
        for forbidden in (
            "contact-occlusion-conflict",
            "geometric-vfx-trap",
            "freeze-slowmo-conflict",
            "internal-table-leak",
            "cross-shot-lazy-ref",
            "broad-ref-transfer",
        ):
            with self.subTest(code=forbidden):
                self.assertNotIn(forbidden, codes)

    def test_linter_timeline_edge_cases(self):
        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--json", "[8–4秒] 两骑交锋。",
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("timeline-reversed-or-zero", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--json",
            "[0–4秒] 两骑交锋。\n[7–10秒] 两骑继续逼近。",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("timeline-gap-or-overlap", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--duration", "15", "--json",
            "[12–20秒] 两骑交锋。",
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("timeline-exceeds-duration", {item["code"] for item in data["findings"]})

    def test_linter_negation_strict_refs_edit_and_cli_modes(self):
        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--json",
            "不要耀眼白光遮挡，不形成规则光圈，无慢动作，全程实速。",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        codes = {item["code"] for item in data["findings"]}
        for forbidden in (
            "contact-occlusion-conflict", "geometric-vfx-trap", "freeze-slowmo-conflict",
        ):
            self.assertNotIn(forbidden, codes)

        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--json",
            "全程实速，禁止定格，镜头却转为慢动作。",
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("freeze-slowmo-conflict", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json("--json", "保持上一镜构图，继续推进。")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("cross-shot-lazy-ref", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json(
            "--mode", "general", "--json",
            "只借@视频1的运镜轨道，排除原片人物与背景。",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertNotIn("broad-ref-transfer", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json("--json", "编辑视频，删除多余马匹，其他不变。")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("edit-mode-keep-all-lazy", {item["code"] for item in data["findings"]})
        proc, data = self.lint_json("--strict", "--json", "编辑视频，删除多余马匹，其他不变。")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)

        stdin_proc = self.run_linter(
            "--stdin", "--mode", "general", "--json",
            input_text="写实电影 CG，接触点清晰，固定机位。",
        )
        self.assertEqual(stdin_proc.returncode, 0, stdin_proc.stdout + stdin_proc.stderr)
        self.assertEqual(json.loads(stdin_proc.stdout)["error_count"], 0)

        empty_proc, empty_data = self.lint_json("--json", "")
        self.assertEqual(empty_proc.returncode, 1, empty_proc.stdout + empty_proc.stderr)
        self.assertIn("empty-prompt", {item["code"] for item in empty_data["findings"]})

        self.assertEqual(self.run_linter().returncode, 2)
        self.assertEqual(self.run_linter("--file", "does_not_exist_prompt.txt").returncode, 2)

    def test_vfx_force_dynamics_reference_and_action_camera_contracts(self):
        raw = (ROOT / "skills/framecraft/references/vfx-force-dynamics.md").read_bytes()
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", raw)
        vfx = raw.decode("utf-8")
        for term in (
            "力与可见介质分离",
            "刃风", "气旋", "风压", "冲击波", "能量爆发",
            "作用源", "可见介质", "运动方向", "空间形状",
            "速度变化", "环境响应", "视觉遮挡与接点保护", "消退结果",
            "发光绸带", "发光弹簧与光圈", "彩色烟雾", "爆炸光球", "满屏中心烟花",
            "单拍主形态上限", "❌ 易误解写法", "✅ 物理介质写法", "不形成规则光圈",
        ):
            with self.subTest(term=term):
                self.assertIn(term, vfx)
        effects = read("skills/framecraft/references/dynamic-look-and-effects.md")
        self.assertIn("[特效动力学与力-介质分离](vfx-force-dynamics.md)", effects)

        impact = read("skills/action-choreography/references/screen-impact.md")
        for term in (
            "写实/半写实 CG", "实速锁定时禁慢镜定格",
            "二维热血 / 高风格化动画", "主题色过曝",
            "接触点全程清晰无白光遮挡",
        ):
            with self.subTest(term=term):
                self.assertIn(term, impact)

        fight = read("skills/action-choreography/references/fight-design.md")
        for term in (
            "高速武戏三层时间尺度与节奏审查",
            "整场叙事时间", "单轮攻防时间", "瞬间微拍时间",
            "1.5–4 秒", "1–3 帧", "3–6 帧", "5–10 帧", "8–20 帧",
            "已发生动作防火墙", "半时长反检",
            "兵器相抵不超过 1 秒", "严禁人物举械静止等特效成型",
        ):
            with self.subTest(term=term):
                self.assertIn(term, fight)

        camera = read("skills/storyboard-director/references/camera-movement.md")
        for term in (
            "整场戏镜头价值六问（防滞留与无效运镜）",
            "本镜新增了什么画面信息",
            "观众在几秒内已经拿到这个信息",
            "信息送达后剩余时长在演什么",
            "相邻两镜是否重复交代同一空间或动作",
            "同景别、同速度、同方向单调",
            "1:1 同步抵消",
        ):
            with self.subTest(term=term):
                self.assertIn(term, camera)

        bench = read("benchmarks/complex-action-showcase.md")
        for term in (
            "| A07 |", "| A08 |", "| A09 |",
            "保留验证题（不参与调参，用于防过拟合）",
            "独立盲审实片计分口径", "CineDirector", "一律计 0 分",
        ):
            with self.subTest(term=term):
                self.assertIn(term, bench)

    def test_three_layer_arbitration_and_complexity_budget_contracts(self):
        core = read("skills/framecraft/references/video-audio-core.md")
        playbook = read(PLAYBOOK)
        for doc in (core, playbook):
            for term in (
                "三层硬优先级仲裁",
                "通用高速运动账本",
                "五项去伪压力测试",
                "1–2 秒",
                "0.3–0.5 秒",
                "信息送达后不滞留",
            ):
                with self.subTest(term=term):
                    self.assertIn(term, doc)
        for term in (
            "单镜复杂度取舍（固定单次生成预算）",
            "五级优先级降载表",
            "提示词在同一瞬间写满 10 个正确细节，不代表视频模型能同时落准 10 个细节；超载时往往先丢最关键的物理正确性",
            "粗 3D 灰模 / 动态分镜轨方案",
            "只借机位路径与节奏，不复制灰模几何、平淡光照或空旷布景",
            "普通文戏/单人动作每 2–3 秒只放 1 个核心物理动作；高速武戏则走短拍 1–2 秒紧凑因果链并按五级表删减次要并发层，不把交锋拉慢成回合制",
            "lint_prompt.py",
        ):
            with self.subTest(term=term):
                self.assertIn(term, playbook)
        self.assertIn("scripts/lint_prompt.py", read("skills/seedance-director/SKILL.md"))

    def test_linter_timeline_formats_coverage_and_duration_honesty(self):
        formats = [
            "[0–4秒] 两骑交锋。\n[4–8秒] 两骑逼近。",
            "0–4秒 两骑交锋。\n4–8s 两骑逼近。",
            "画面开场。0–4秒 两骑交锋。4–8秒 两骑逼近。",
            "镜头一 0–4秒 两骑交锋。\n镜头二 4–8秒 两骑逼近。",
            "00:00–00:04 两骑交锋。\n00:04.000-00:08.500 两骑逼近。",
            "【0-4秒】两骑交锋。\n【4-8秒】两骑逼近。",
        ]
        for text in formats:
            with self.subTest(text=text):
                proc, data = self.lint_json("--mode", "action", "--realistic", "--json", text)
                self.assertEqual(data["segments_parsed"], 2, data)
                self.assertNotIn("timeline-reversed-or-zero", {item["code"] for item in data["findings"]})

        prose = (
            "每 2–3 秒回头。约 1–2 秒后停下。限 1.5–2 秒完成。"
            "持续 3–5 秒。大约 2–4 秒。不超过 2 秒。高空俯拍 1.5 秒。"
        )
        proc, data = self.lint_json("--mode", "general", "--json", prose)
        self.assertEqual(data["segments_parsed"], 0, data)

        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--duration", "30", "--json",
            "[0–4秒] 两骑交锋。\n[4–30.4秒] 两骑逼近。",
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("timeline-exceeds-duration", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--duration", "30", "--json",
            "[0–4秒] 两骑交锋。\n[4–8秒] 两骑逼近。",
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("timeline-undershoots-duration", {item["code"] for item in data["findings"]})

        unparsed = "两骑高速对冲，兵器交锋，镜头横移跟拍，尘土与碎屑四起。"
        proc, data = self.lint_json("--mode", "action", "--realistic", "--json", unparsed)
        self.assertEqual(data["segments_parsed"], 0)
        self.assertIn("timeline-unparsed", {item["code"] for item in data["findings"]})
        self.assertIn("overhead-dwell-too-long", data["checks_skipped"])

    def test_linter_catches_turn_based_pose_hold_replay_vfx_wait_and_speed_cancel(self):
        prompt = (
            "写实电影 CG，30 秒古道双骑高速对冲，全程实速，禁慢镜定格，接点必见。\n"
            "[0–4秒] 左骑长戟挥完后停住，等右骑刺来才格挡。\n"
            "[4–8秒] 两骑摆好架势一动不动。\n"
            "[8–12秒] 左骑举戟蓄力，原地等待特效聚满。\n"
            "[12–16秒] 甲贴住鞍面让过来势。\n"
            "[16–20秒] 切近，甲贴住鞍面让过来势。\n"
            "[20–30秒] 镜头同速侧跟两骑并行。"
        )
        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--duration", "30", "--strict", "--json", prompt,
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertEqual(data["status"], "fail")
        codes = {item["code"] for item in data["findings"]}
        for expected in (
            "turn-based-combat", "action-stagnant-pose", "action-replay-risk",
            "vfx-charge-wait", "camera-cancels-speed",
        ):
            with self.subTest(code=expected):
                self.assertIn(expected, codes)

    def test_linter_vfx_force_dynamics_bad_and_good_examples_plus_traps(self):
        doc = read("skills/framecraft/references/vfx-force-dynamics.md")
        bad_examples = [
            line.split("❌ 易误解写法：", 1)[1].strip()
            for line in doc.splitlines() if "❌ 易误解写法：" in line
        ]
        good_examples = [
            line.split("✅ 物理介质写法：", 1)[1].strip()
            for line in doc.splitlines() if "✅ 物理介质写法：" in line
        ]
        self.assertEqual(len(bad_examples), 4)
        self.assertEqual(len(good_examples), 4)
        for example in bad_examples:
            with self.subTest(bad=example):
                proc, data = self.lint_json("--mode", "action", "--realistic", "--json", example)
                codes = {item["code"] for item in data["findings"]}
                self.assertTrue(
                    codes & {"geometric-vfx-trap", "contact-occlusion-conflict"},
                    codes,
                )
                if any(term in example for term in ("发光弹簧", "发光绸带", "多层光环")):
                    self.assertIn("geometric-vfx-trap", codes)
                if any(term in example for term in ("全屏爆发", "烟花", "吞没")):
                    self.assertIn("contact-occlusion-conflict", codes)
        for example in good_examples:
            with self.subTest(good=example):
                proc, data = self.lint_json(
                    "--mode", "action", "--realistic", "--strict", "--json",
                    f"[0–4秒] {example}",
                )
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                self.assertEqual(data["error_count"], 0, data)
                self.assertEqual(data["warning_count"], 0, data)
                codes = {item["code"] for item in data["findings"]}
                self.assertFalse(codes & {
                    "geometric-vfx-trap", "contact-occlusion-conflict", "vfx-stack-overload",
                }, codes)

        for text, expected in (
            ("金线沿枪身等距盘绕六匝", "geometric-vfx-trap"),
            ("亮斑盖住了刀口，手和兵器完全看不见", "contact-occlusion-conflict"),
            ("white flash occludes the weapon contact point", "contact-occlusion-conflict"),
        ):
            with self.subTest(text=text):
                proc, data = self.lint_json("--mode", "action", "--realistic", "--json", text)
                self.assertIn(expected, {item["code"] for item in data["findings"]})

    def test_linter_auto_mode_medium_detection_and_negation_regressions(self):
        for text in (
            "8 秒固定机位，两人目光交错",
            "高速公路服务区，两人静坐喝咖啡",
            "独白：我从小一直在追逐自己的梦",
        ):
            with self.subTest(text=text):
                proc, data = self.lint_json("--json", text)
                self.assertEqual(data["mode"], "general")
                self.assertEqual(data["error_count"], 0)
                self.assertEqual(data["warning_count"], 0, data)
                self.assertEqual(proc.returncode, 0)

        proc, data = self.lint_json("--json", "写实香水广告，耀眼白光照亮瓶口")
        self.assertEqual(data["mode"], "general")
        self.assertEqual(data["error_count"], 0)
        self.assertNotIn("contact-occlusion-conflict", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json("--json", "二维动画高速交锋，接触结束后尾卡全屏爆闪")
        self.assertFalse(data["realistic"])
        self.assertEqual(data["error_count"], 0)

        proc, data = self.lint_json("--json", "禁止耀眼白光、全屏过曝、放射状烟花和规则光圈")
        self.assertEqual(data["error_count"], 0)
        self.assertEqual(data["warning_count"], 0, data)
        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--json",
            "禁止耀眼白光、全屏过曝、放射状烟花和规则光圈",
        )
        self.assertFalse({item["code"] for item in data["findings"]} & {
            "contact-occlusion-conflict", "geometric-vfx-trap", "freeze-slowmo-conflict",
        })

        proc, data = self.lint_json("--json", "全程实速，不做慢动作、抽帧、定格或升格")
        self.assertEqual(data["error_count"], 0)
        self.assertNotIn("freeze-slowmo-conflict", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json("--json", "全程实速，镜头不切直接转为慢动作")
        self.assertIn("freeze-slowmo-conflict", {item["code"] for item in data["findings"]})

    def test_linter_fixed_camera_overhead_and_negation(self):
        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--strict", "--json",
            "[0–4秒] 低机位长镜头，固定机位。雨夜双骑交锋，一人低语",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(data["error_count"], 0, data)
        self.assertEqual(data["warning_count"], 0, data)
        self.assertNotIn("shot-concurrent-overload", {item["code"] for item in data["findings"]})

        cases = (
            ("[0–4秒] 高空俯拍 1.5 秒交代方位后迅速俯冲回马肩低机位。", False),
            ("[0–2.4秒] 高空俯拍双骑追逐。", True),
            ("[0–1.5秒] 高空俯拍。\n[1.5–3秒] 继续高空俯拍。", True),
            ("[0–4秒] 不用高空俯拍，低机位跟拍。", False),
            ("[0–1.5秒] 高空俯拍1.5秒交代两骑方位。\n[1.5–3秒] 继续高空俯拍，追兵逼近。", True),
            ("[0–4秒] 高空俯拍仅1.5秒，随即俯冲降至马肩，双骑逼近。", False),
            ("[0–4秒] 高空俯拍，持续1.5秒后立即回到马肩，双骑逼近。", False),
        )
        for text, should_warn in cases:
            with self.subTest(text=text):
                proc, data = self.lint_json("--mode", "action", "--realistic", "--json", text)
                codes = {item["code"] for item in data["findings"]}
                if should_warn:
                    self.assertIn("overhead-dwell-too-long", codes)
                else:
                    self.assertNotIn("overhead-dwell-too-long", codes)

    def test_linter_strict_status_cli_json_errors_and_isolated_standalone(self):
        proc, data = self.lint_json("--strict", "--json", "编辑视频，删除多余马匹，其他不变。")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertEqual(data["status"], "fail")
        self.assertTrue(data["strict"])

        plain = self.run_linter("--strict", "编辑视频，删除多余马匹，其他不变。")
        self.assertEqual(plain.returncode, 1)
        self.assertTrue(plain.stdout.startswith("FAIL:"), plain.stdout)

        for bad_duration in ("nan", "inf", "-5"):
            with self.subTest(duration=bad_duration):
                proc, data = self.lint_json(
                    "--json", "--duration", bad_duration, "两骑交锋。",
                )
                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                self.assertEqual(data["status"], "error")
                self.assertTrue(data["reason"])

        with tempfile.TemporaryDirectory() as temp:
            copied = Path(temp) / "seedance-director"
            shutil.copytree(ROOT / "skills/seedance-director", copied)
            script = copied / "scripts/lint_prompt.py"
            self.assertTrue(script.is_file())
            env = dict(os.environ)
            env["PATH"] = ""
            isolated = subprocess.run(
                [sys.executable, "-B", "-S", str(script), "--self-test"],
                cwd=temp, capture_output=True, text=True, encoding="utf-8",
                env=env, timeout=30,
            )
            self.assertEqual(isolated.returncode, 0, isolated.stdout + isolated.stderr)
            self.assertEqual(json.loads(isolated.stdout)["status"], "pass")

    def test_linter_per_handle_broad_ref_edit_keep_all_and_cross_shot_reanchor(self):
        proc, data = self.lint_json("--json", "完全参考@视频1，只借@视频2的机位")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("broad-ref-transfer", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json("--json", "完全参考@视频1，只借@视频1的机位")
        self.assertNotIn("broad-ref-transfer", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json("--json", "删除第6–9秒背景右侧的多余马匹，其他不变")
        self.assertIn("edit-mode-keep-all-lazy", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json(
            "--json",
            "删除第6–9秒背景右侧的多余马匹，保留双骑动作、机位与光向，其他不变",
        )
        self.assertNotIn("edit-mode-keep-all-lazy", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json(
            "--json",
            "保持上一镜的构图，左骑在画左持长矛、右骑在画右持画戟，夕阳侧光从左打来",
        )
        self.assertNotIn("cross-shot-lazy-ref", {item["code"] for item in data["findings"]})

    def test_linter_round2_negation_scope_and_internal_occlusion(self):
        codex_30s = (
            "写实电影 CG，30 秒古道双骑高速对冲，全程实速，接点必见。\n"
            "[0–4秒] 两骑沿土路逼近。\n"
            "[4–8秒] 镜头不切，交锋时使用慢动作。\n"
            "[8–12秒] 两杆相抵3秒后弹开，无持续角力。\n"
            "[12–16秒] 无配乐，耀眼白光吞没兵器交叉点。\n"
            "[16–30秒] 两骑分开。"
        )
        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--duration", "30", "--json", codex_30s,
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        codes = {item["code"] for item in data["findings"]}
        for expected in (
            "action-stagnant-pose", "freeze-slowmo-conflict", "contact-occlusion-conflict",
        ):
            with self.subTest(code=expected):
                self.assertIn(expected, codes)

        for text, expected in (
            ("[0–2秒] 全程实速，禁止定格，撞击时使用慢动作。", "freeze-slowmo-conflict"),
            ("[0–4秒] 全程实速，镜头不切，交锋时使用慢动作。", "freeze-slowmo-conflict"),
            ("[4–8秒] 无配乐，耀眼白光吞没兵器交叉点。", "contact-occlusion-conflict"),
        ):
            with self.subTest(text=text):
                proc, data = self.lint_json("--mode", "action", "--realistic", "--json", text)
                self.assertIn(expected, {item["code"] for item in data["findings"]})

        proc, data = self.lint_json("--json", "不改变主体，完全参考@视频1，只借@视频2的机位。")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("broad-ref-transfer", {item["code"] for item in data["findings"]})

        for text in (
            "[0–4秒] 禁止耀眼白光、全屏过曝、放射状烟花和规则光圈",
            "[0–4秒] 全程实速，不做慢动作、抽帧、定格或升格",
            "[0–4秒] 不出现耀眼白光，也不要慢动作",
        ):
            with self.subTest(negated=text):
                proc, data = self.lint_json("--mode", "action", "--realistic", "--json", text)
                self.assertEqual(data["error_count"], 0, data)

        for text in (
            "[0–2秒] 写实交锋，白光不遮住兵器交叉点，握持清晰。",
            "[0–2s] No white flash occludes the weapon contact point.",
            "[0–2s] The white flash never hides the weapon contact point.",
        ):
            with self.subTest(occlusion=text):
                proc, data = self.lint_json("--mode", "action", "--realistic", "--json", text)
                self.assertEqual(data["error_count"], 0, data)
                self.assertNotIn(
                    "contact-occlusion-conflict",
                    {item["code"] for item in data["findings"]},
                )

    def test_linter_round2_inline_timeline_leads_partial_and_undershoot(self):
        cases = (
            ("0–4秒 双骑逼近。镜头二 4–32秒 二骑分离。", 2, "timeline-exceeds-duration"),
            ("[0–4秒] 双骑逼近。随后4–32秒 二骑分离。", 2, "timeline-exceeds-duration"),
            (
                "[0–4秒] 双骑逼近。接着 8–4秒 两骑停下。[4–30秒] 追兵反超。",
                3, "timeline-reversed-or-zero",
            ),
        )
        for text, expected_segments, expected_code in cases:
            with self.subTest(text=text):
                proc, data = self.lint_json(
                    "--mode", "action", "--realistic", "--duration", "30", "--json", text,
                )
                self.assertEqual(data["segments_parsed"], expected_segments, data)
                self.assertIn(expected_code, {item["code"] for item in data["findings"]})

        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--json",
            "[0–4秒] 双骑逼近。过了 4–8秒 二骑分离。",
        )
        self.assertEqual(data["segments_parsed"], 1, data)
        self.assertIn("timeline-partially-parsed", {item["code"] for item in data["findings"]})

        prose = (
            "每 2–3 秒回头。约 1–2 秒后停下。限 1–2 秒完成。持续 3–5 秒。"
            "大约 2–4 秒。高空俯拍 1.5 秒。相抵 1–2 秒。留足 3–5 秒。"
        )
        proc, data = self.lint_json("--mode", "general", "--json", prose)
        self.assertEqual(data["segments_parsed"], 0, data)
        self.assertNotIn(
            "timeline-partially-parsed", {item["code"] for item in data["findings"]},
        )

        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--duration", "30", "--json",
            "[0–8秒] 双骑逼近。",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("timeline-undershoots-duration", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json("--mode", "action", "--realistic", "--json", "双骑交锋。")
        codes = {item["code"] for item in data["findings"]}
        self.assertEqual(data["segments_parsed"], 0)
        self.assertIn("timeline-unparsed", codes)
        self.assertIn("overhead-dwell-too-long", data["checks_skipped"])
        self.assertNotIn("camera-cancels-speed", data["checks_skipped"])

    def test_linter_round2_deadlock_duration_and_anchor_replay(self):
        for text, should_warn in (
            ("[4–8秒] 两杆相抵3秒后弹开，无持续角力。", True),
            ("[4–8秒] 稳住0.4秒，两杆抵在一处纹丝不动3秒。", True),
            ("[4–8秒] 接触后只僵持0.5秒就弹开。", False),
            ("[4–8秒] 两骑持续角力，先僵持后向右倒下。", False),
        ):
            with self.subTest(text=text):
                proc, data = self.lint_json("--mode", "action", "--realistic", "--json", text)
                codes = {item["code"] for item in data["findings"]}
                if should_warn:
                    self.assertIn("action-stagnant-pose", codes)
                else:
                    self.assertEqual(data["error_count"], 0, data)
                    self.assertEqual(data["warning_count"], 0, data)

        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--strict", "--json",
            "[0–2秒] 左骑在画左持长矛，向前逼近。\n[2–4秒] 左骑在画左持长矛，受力后失衡。",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(data["warning_count"], 0, data)
        self.assertNotIn("action-replay-risk", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--json",
            "[17–21秒] 甲贴住鞍面让过来势。\n[21–25秒] 切近，甲贴住鞍面让过来势。",
        )
        self.assertIn("action-replay-risk", {item["code"] for item in data["findings"]})

    def test_linter_round2_overhead_concurrency_english_and_stylized(self):
        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--strict", "--json",
            "[0–2秒] 航拍俯拍，固定机位。雨夜双骑交锋，一人低语。",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(data["warning_count"], 0, data)
        self.assertNotIn("shot-concurrent-overload", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--strict", "--json",
            "[0–4秒] 雨夜双骑交锋。先横移，随后推近。分开后才有对白。",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(data["warning_count"], 0, data)
        self.assertNotIn("shot-concurrent-overload", {item["code"] for item in data["findings"]})

        for text in (
            "[0–4秒] six evenly spaced coils",
            "[0–4秒] gold helix coils round the lance",
        ):
            with self.subTest(coiling=text):
                proc, data = self.lint_json("--mode", "action", "--realistic", "--json", text)
                self.assertIn("geometric-vfx-trap", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json(
            "--json",
            "2D 动画，二维动画高速交锋，接点必见。接触结束后尾卡全屏爆闪。",
        )
        self.assertFalse(data["realistic"])
        self.assertEqual(data["error_count"], 0, data)

        proc, data = self.lint_json(
            "--json", "[0–8秒] 固定机位，无追逐，无碰撞，长椅上的两人各看一边。",
        )
        self.assertEqual(data["mode"], "general")
        self.assertEqual(data["error_count"], 0, data)

        proc, data = self.lint_json(
            "--json", "[0–8秒] 2D 定格动画，水彩绘本，全程实速，固定机位。",
        )
        self.assertEqual(data["error_count"], 0, data)
        self.assertEqual(data["warning_count"], 0, data)

    def test_linter_round2_audio_insert_multiline_anchor_and_literal_subtitle(self):
        proc, data = self.lint_json("--json", "完全参考@音频1")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("broad-ref-transfer", {item["code"] for item in data["findings"]})

        for text in (
            "编辑视频，增加半透明雨滴，其他不变。",
            "编辑视频，加上一只纸鹤，其他不变。",
        ):
            with self.subTest(text=text):
                proc, data = self.lint_json("--json", text)
                self.assertIn(
                    "edit-mode-keep-all-lazy", {item["code"] for item in data["findings"]},
                )

        proc, data = self.lint_json(
            "--json",
            "删除第6–9秒背景右侧的多余马匹，其他不变。\n保留人物身份、运镜与光向。",
        )
        codes = {item["code"] for item in data["findings"]}
        self.assertNotIn("edit-mode-keep-all-lazy", codes)
        self.assertNotIn("timeline-partially-parsed", codes)
        self.assertEqual(data["warning_count"], 0, data)

        proc, data = self.lint_json("--json", "保持上一镜的构图，镜头在画左。")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("cross-shot-lazy-ref", {item["code"] for item in data["findings"]})

        proc, data = self.lint_json("--json", "[0–2秒] 画面字幕逐字显示【STEP 1】。")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(data["error_count"], 0, data)

    def test_round2_doc_contracts_for_optics_rhythm_and_benchmarks(self):
        playbook = read(PLAYBOOK)
        core = read("skills/framecraft/references/video-audio-core.md")
        camera = read("skills/storyboard-director/references/camera-movement.md")
        arbitration = (
            "对照已确定的节奏结构（默认递进至单一高潮；用户指定多高潮、持续光、双色全程独立"
            "或无高潮时按原定峰值数量、主次与相遇条件核验；仅单峰汇合结构检查最终高潮压过前段）"
        )
        for doc in (playbook, core):
            for term in (arbitration, "高空俯拍限 1–2 秒", "奇观递进与高潮"):
                with self.subTest(term=term):
                    self.assertIn(term, doc)
            self.assertNotIn("旧口径", doc)
            self.assertNotIn("1.5–2 秒统一收紧", doc)
        self.assertIn(
            "（其中「高风险复杂武戏联合编排」与「单镜复杂度取舍」适用于任意 Seedance 版本，"
            "2.6 专属规格与槽位上限仅在明确指定 2.6 / 2.6 Flash 时适用）",
            playbook,
        )
        self.assertIn("已选定 Seedance 版本（如 2.0 / 2.5 / 2.6）可直接复制执行的", playbook)
        self.assertIn(
            "二维动画、水墨与其他非摄影媒介沿用画种自身的空间和运动语言，用远近比例、"
            "轮廓疏密、色块明暗、墨色浓淡及局部速度线表达可见意图，不套用实拍器材和曝光参数；"
            "已有机位、光场、平光及仅调色的授权范围照留。",
            playbook,
        )
        self.assertIn("替代裸光圈、色温、ISO 或快门值", core)
        self.assertIn("已有机位、光场、平光及仅调色的授权范围照留", core)
        for term in (
            "退远机位配 85mm 长焦压缩纵深",
            "两者处于相近焦深或给足清晰范围，避免顾此失彼",
            "仅调色、已锁光位、均匀平光或高调画面时照留原授权范围",
        ):
            with self.subTest(term=term):
                self.assertIn(term, camera)
        seedance = read("skills/seedance-director/SKILL.md")
        self.assertIn(
            "从本技能目录运行 python scripts/lint_prompt.py，"
            "从仓库根目录运行 python skills/seedance-director/scripts/lint_prompt.py",
            seedance,
        )
        self.assertIn("[lint_prompt.py](scripts/lint_prompt.py)", seedance)
        bench = read("benchmarks/complex-action-showcase.md")
        for term in (
            "无角力兵器相抵 > 1 秒即判失败",
            "高空俯拍 > 2 秒即判失败",
            "追逐必须兑现距离逼近与反超",
            "冻结与隔离",
            "保留验证题（不参与调参，用于防过拟合）",
        ):
            with self.subTest(term=term):
                self.assertIn(term, bench)

    def test_linter_round3_wording_variants_and_edge_cases(self):
        # Codex Round-3 wording variant of the full 8-segment 30s bad prompt.
        variant_30s = (
            "30秒写实CG，双骑交锋，接点必见，全程实速，1080p一镜到底。\n"
            "[0–4秒] 左骑越过石碑，右骑从坡后逼近。\n"
            "[4–8秒] 两人迎面冲到桥头，距离缩至半个马身。\n"
            "[8–12秒] 两杆相抵整整3秒后弹开，无持续角力。\n"
            "[12–16秒] 镜头不切并在撞击时切入慢动作。\n"
            "[16–20秒] 交锋时一道无声的白光吞没兵器交叉点。\n"
            "[20–24秒] 右骑借惯性冲出桥面，左骑落后一个马身。\n"
            "[24–28秒] 左骑反超，右骑偏向路边。\n"
            "[28–30秒] 两骑在树影下分开。"
        )
        proc, data = self.lint_json(
            "--mode", "action", "--duration", "30", "--strict", "--json", variant_30s,
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        codes = {item["code"] for item in data["findings"]}
        for expected in (
            "action-stagnant-pose", "freeze-slowmo-conflict", "contact-occlusion-conflict",
        ):
            with self.subTest(variant_code=expected):
                self.assertIn(expected, codes)

        # English sentence period breaks negation.
        proc, data = self.lint_json(
            "--mode", "action", "--realistic", "--json",
            "[0–4s] No music. A white flash occludes the weapon contact point.",
        )
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("contact-occlusion-conflict", {item["code"] for item in data["findings"]})

        # Explicit "超过1秒" counts as strictly greater than 1s.
        proc, data = self.lint_json(
            "--mode", "action", "--strict", "--json",
            "[0–4秒] 两杆相抵超过1秒，无持续角力。",
        )
        self.assertIn("action-stagnant-pose", {item["code"] for item in data["findings"]})

        # Different outcome clause after shared subject+position+weapon must NOT false-positive replay.
        proc, data = self.lint_json(
            "--mode", "action", "--strict", "--json",
            "[0–2秒] 甲在画面左侧持长矛，向前逼近。\n[2–4秒] 甲在画面左侧持长矛，受力后倒地。",
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertNotIn("action-replay-risk", {item["code"] for item in data["findings"]})

        # Full-width tilde ～ and "接下来在24–32秒内" must parse and catch >30s.
        for text in (
            "[0–24秒] 双骑逼近。[24～32秒] 二骑分离。",
            "[0–24秒] 双骑逼近。接下来在24–32秒内两骑拉开。",
        ):
            with self.subTest(timeline=text):
                proc, data = self.lint_json(
                    "--mode", "action", "--duration", "30", "--strict", "--json", text,
                )
                self.assertEqual(proc.returncode, 1, data)
                self.assertEqual(data["segments_parsed"], 2, data)
                self.assertIn("timeline-exceeds-duration", {item["code"] for item in data["findings"]})

        # Intervening eye-level shot resets overhead accumulation.
        proc, data = self.lint_json(
            "--mode", "action", "--strict", "--json",
            "[0–1.5秒] 高空俯拍两骑逼近。\n"
            "[1.5–3秒] 切至马肩平视，左骑抽刀。\n"
            "[3–4.5秒] 高空俯拍二骑分开。",
        )
        self.assertNotIn("overhead-dwell-too-long", {item["code"] for item in data["findings"]})

        # Explicit simultaneity across period ("与此同时") still catches concurrent overload.
        proc, data = self.lint_json(
            "--mode", "action", "--strict", "--json",
            "[0–4秒] 雨夜双骑交锋。与此同时镜头横移并环绕，右骑高喊。",
        )
        self.assertIn("shot-concurrent-overload", {item["code"] for item in data["findings"]})

        # Explicit contact-visibility lock still catches in-combat occlusion in stylized 2D.
        proc, data = self.lint_json(
            "--mode", "action", "--json",
            "[0–2秒] 二维动画高速交锋，接点必见。交锋时白光吞没兵器交叉点。",
        )
        self.assertEqual(proc.returncode, 1, data)
        self.assertIn("contact-occlusion-conflict", {item["code"] for item in data["findings"]})

        # Curly-quoted literal on-screen text does not trigger internal-table-leak.
        proc, data = self.lint_json("--json", "[0–2秒] 画面字幕逐字显示“STEP 1”。")
        self.assertEqual(proc.returncode, 0, data)
        self.assertEqual(data["error_count"], 0, data)

        # Codex Final-Check paired controls:
        # 1. Explicit prohibitions with "切入" and "任何一道" must NOT false-positive.
        for valid_prohibition in (
            "[0–4秒] 全程实速，禁止切入慢动作。",
            "[0–4秒] 交锋时禁止任何一道白光遮住兵器交叉点。",
        ):
            with self.subTest(valid_prohibition=valid_prohibition):
                proc, data = self.lint_json(
                    "--mode", "action", "--strict", "--json", valid_prohibition,
                )
                self.assertEqual(proc.returncode, 0, data)
                self.assertEqual(data["error_count"], 0, data)
                self.assertEqual(data["warning_count"], 0, data)

        # 2. "相抵持续3秒" must still be caught (even in auto mode).
        proc, data = self.lint_json(
            "--strict", "--json",
            "[0–4秒] 两杆相抵持续3秒后弹开，无持续角力。",
        )
        self.assertEqual(proc.returncode, 1, data)
        self.assertIn("action-stagnant-pose", {item["code"] for item in data["findings"]})

        # 3. Auto-mode catches standalone English weapon contact occlusion.
        proc, data = self.lint_json(
            "--json",
            "[0–4s] No music. A white flash occludes the weapon contact point.",
        )
        self.assertEqual(proc.returncode, 1, data)
        self.assertIn("contact-occlusion-conflict", {item["code"] for item in data["findings"]})

        # 4. End-card exemption applies only to post-contact subclause, not earlier combat.
        proc, data = self.lint_json(
            "--mode", "action", "--json",
            "[0–2秒] 二维动画高速交锋，接点必见。交锋时白光吞没兵器交叉点，接触结束后尾卡全屏爆闪。",
        )
        self.assertEqual(proc.returncode, 1, data)
        self.assertIn("contact-occlusion-conflict", {item["code"] for item in data["findings"]})

        # 5. Multi-edit prompt: later edit's keep-list must not excuse earlier edit's bare 其他不变.
        proc, data = self.lint_json(
            "--strict", "--json",
            "删除第6–9秒背景右侧的多余马匹，其他不变。\n增加右侧路灯，保留人物身份。",
        )
        self.assertEqual(proc.returncode, 1, data)
        self.assertIn("edit-mode-keep-all-lazy", {item["code"] for item in data["findings"]})


if __name__ == "__main__":
    unittest.main()
