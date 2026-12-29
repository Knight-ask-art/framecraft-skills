"""Offline contract checks. Actual reading and turn-taking require live tests."""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
GATES = "skills/framecraft/references/multi-shot-gates.md"
PLATFORMS = {
    "H3": "tudou-single-h3",
    "Seedance": "seedance-director",
    "Kling": "kling-video",
    "HappyWan": "happywan-video",
    "Sunburst": "gpt-image-26-sunburst",
    "NB3": "nano-banana-3",
    "MJ": "midjourney-v9",
}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def entry(name):
    return read(f"skills/{name}/SKILL.md")


class MultiShotGates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guide = read(GATES)
        cls.phases = re.split(r"(?m)^## ", cls.guide)[1:]
        cls.video_core = read("skills/framecraft/references/video-audio-core.md")
        cls.h3 = entry("tudou-single-h3")

    def require(self, section, *terms):
        for term in terms:
            with self.subTest(term=term):
                self.assertIn(term, section)

    def test_new_cast_and_existing_identity_have_distinct_reference_paths(self):
        rules = read("skills/asset-bible/references/asset-isolation-rules.md")
        self.require(rules, "同人换装", "双胞胎", "不带人脸", "正面、侧面、背面和放大头像",
                     "目标景别", "同稿多抽")
        sheets = read("skills/character-and-commercial-sheets/references/character-sheets.md")
        self.require(sheets, "放大头像独立取景", "相近尺度", "保留指定相似度")
        self.assertNotIn("仅以同片已定稿角色图作画风与版式参考", sheets)
        self.require(entry("gpt-image-26-sunburst"), "同片另造新角", "同一人换装")
        self.require(entry("asset-bible"), "人物与持物", "实图和硬设定")
        self.require(self.guide, "逐镜查缺件")

    def test_edit_boundaries_are_not_automatically_action_evidence(self):
        self.require(entry("video-prompt-reverse"), "等距中帧只作抽样", "保留原剪辑帧界",
                     "原片所见与改编目标", "段内清晰锚点")

    def test_single_frame_fast_path_and_staged_budget(self):
        self.assertEqual([section[:4] for section in self.phases[:4]],
                         [f"阶段 {i}" for i in range(4)])
        self.require(self.guide, "≥2 镜", "跨阶段", "普通单帧", "不发问卷",
                     "单条视频自带的声音段不算另交声音设计")
        self.require(read("AGENTS.md"), "普通单帧快速直达", "不发问卷")
        director = entry("framecraft")
        self.require(director, "](references/multi-shot-gates.md)", "普通单帧",
                     "不读多镜流程", "4–6 份", "静音范围", "纯色背景边界")
        matrix = read("skills/framecraft/references/routing-matrix.md")
        self.require(matrix.split("## 连续镜头")[1], "](multi-shot-gates.md)",
                     "跨镜跨批复用", "阶段 0", "版本规格")
        self.assertIn("4–6 份", matrix)
        for doc in (director, matrix, self.phases[4]):
            self.assertIn("每阶段重置阅读预算", doc)
            self.assertNotRegex(doc, "整场共享总入口预算|常规整场最多八份")
        self.require(self.phases[4], "shot-cards.md", "asset-bible", "cinematic-sound",
                     "stitch.md", "prompt-compiler.md", "tudou-single-h3")

    def test_preflight_reads_each_named_platform_before_questions(self):
        for doc in (read("AGENTS.md"), entry("framecraft"), self.phases[0]):
            self.require(doc, "发问前", "`SKILL.md`", "对应版本规格段", "严禁凭记忆",
                         "数值", "一次性全出")
        self.require(read("AGENTS.md"), "不能越级", f"]({GATES})")
        for doc in (entry("framecraft"), self.phases[0]):
            self.require(doc, "镜卡、生图词、视频词、声音概述或说明卡")
        self.require(read("AGENTS.md"), f"]({GATES})", *PLATFORMS)
        preflight = self.phases[0].split("**未获用户答复前")[0]
        self.require(preflight, "发问前必须先读取", "每个图像或视频平台", "渠道", "待核",
                     "时长", "画幅与分辨率", "输入组合", "参考上限", "输出格式")
        for label, module in PLATFORMS.items():
            with self.subTest(platform=label):
                self.assertIn(f"{label} → `skills/{module}/SKILL.md`", preflight)
                self.assertIn(f"`{GATES}`", entry(module))

    def assert_plain(self, fragment):
        self.assertNotRegex(fragment, r"(?i)I2V|Omni Reference|t\s*=\s*0|Cue Sheet|L[1-4]|"
                                      r"handles?|state_(?:in|out)|硬裁决|锁表|镜卡|J-cut|L-cut")

    def test_plain_language_and_adaptive_depth(self):
        # Keep open creation, frame review and voice choice separately scannable.
        self.assertLessEqual(len(self.guide.splitlines()), 134)
        agents = read("AGENTS.md")
        self.require(agents, "大白话", "一次只问一件事", "隐藏内部术语", "主动用专业术语就沿用",
                     "明确要求一次列全技术确认项", "才展开全表", f"]({GATES})", "逐项核对按分阶段确认")
        for doc in (entry("framecraft"), self.guide):
            self.require(doc, "大白话", "一次只问一件事", "隐藏内部术语", "主动用专业术语就沿用",
                         "明确要求一次列全技术确认项", "才展开全表", "逐项核对", "参考职责",
                         "全静音边界", "逐字一致", "模式互斥", "Sunburst 五槽")
            self.assertNotRegex(doc, "3–5 题|不受题数限制|硬裁决项·必答")
        for phase in self.phases[:3]:
            for quote in re.findall("“([^”]+)”", phase):
                self.assert_plain(quote)

    def test_default_first_turn_has_only_immediate_decisions(self):
        start, pro = self.phases[0].split("**仅应用户明确要求一次列全技术确认项**")
        before, stop = start.split("**发问即停。**")
        self.require(before, "只问不写", "每轮只问一个尚未解决的问题", "无冲突跳过第一题",
                     "第一轮严禁输出任何", "每次只问最先影响当前段落的一处")
        questions = re.findall(r"(?m)^\d+\. (.+)$", before)
        self.assertEqual(len(questions), 2)
        self.assert_plain("\n".join(questions))
        self.assertNotRegex(before, "画哪一刻|高潮|传图方式|停声|静音|每批|分批")
        hard, tone = questions
        self.assertNotRegex(hard, "默认|推荐")
        self.require(hard, "镜号", "原要求", "实核数值", "代价", "最少", "A ", "B ", "C ",
                     "相邻镜", "剪回去", "已核可用平台", "超长", "参考超限", "已指定互斥输入")
        self.require(tone, "分场明暗", "色调", "实拍或画风", "纯色背景边界", "纯黑或纯白",
                     "可以吗", "硬锁各案不变", "指定载体", "边界互斥并入第 1 题")
        self.require(stop, "必须由用户决定的歧义都要明确答复", "严禁标“默认”或“推荐”", "‘全按默认’不能替你选", "逐项指定 A/B/C",
                     "漏答只追问未决项", "组合仍冲突", "只进阶段 1", "已明确的选择不重复问",
                     "首轮不问画哪一刻、怎么传图、停声范围或每批几镜", "尾批按余数")
        hard, defaults = pro.split("- 可设默认项")
        self.require(hard, "不免除各阶段停等", "平台规格冲突", "模式互斥", "首帧 I2V",
                     "Omni Reference", "纯文本", "关键帧口径", "t=0", "戏剧高潮", "首尾双帧",
                     "静音范围", "只停环境声", "全静音", "起止与恢复首声")
        self.assertNotRegex(hard.split("- 必答取舍")[1], "默认|推荐")
        self.require(defaults, "色调与媒介转译", "分批数量（1 镜）", "默认答复只适用于这两项")

    def test_open_creation_requires_story_approval_before_full_plan(self):
        start = self.phases[0].split("**发问即停。**")[0]
        scripted, open_start = start.split("**无剧本", 1)
        self.require(scripted, "已有剧本或分镜", "无冲突跳过第一题")
        branch = open_start.split("1. **")[0]
        self.require(branch, "只有参考图或题材", "硬冲突仍排第一", "创作意图", "已有答案就跳过",
                     "首轮答复后", "本段故事梗概", "大致时长", "节奏与对白",
                     "未确认这段发生什么前", "不自定镜数", "不铺写台词")
        questions = re.findall("“([^”]+？)”", branch)
        self.assertEqual(len(questions), 1)
        for question in questions:
            self.assertIn("记住什么", question)
            self.assert_plain(question)
        self.require(read("AGENTS.md"), "不能越级", f"]({GATES})")
        self.require(entry("framecraft"), "无剧本先确认故事方向", "大致时长与节奏", "是否需要对白")

    def test_confirm_the_event_before_the_camera_and_pause_on_corrections(self):
        for doc in (read("AGENTS.md"), entry("framecraft")):
            self.require(doc, "助手建议不当用户决定", "用户改口就停在当前步")
        self.require(read("AGENTS.md"), "严格流程先定本段事件", f"]({GATES})")
        self.require(entry("framecraft"), "只试一镜")
        self.require(entry("script-development"), "只写当前一小段", "不顺手排镜头")
        self.require(entry("storyboard-director"), "已有定稿就跳过", "认可前不写下一镜")
        prelude, plan = self.phases[1].split("**本段动作**")
        event, plan = plan.split("**本镜拍法**")
        shot, summary = plan.split("**汇总**")
        self.require(prelude, "最新明确要求优先", "喊停时不推进", "退回待确认", "只回答问题时不改稿")
        self.require(event, "先不排机位", "指定某镜返工直接回该镜")
        self.require(shot, "动作获准后", "只试一镜", "认可动作不等于认可拍法", "不代表全片通过",
                     "未同意不写下一镜")
        self.require(summary, "只汇总已确认范围", "逐镜讨论时内部维护")
        self.require(self.video_core, "只记当前镜的声音", "不预排未确认的后文", "只交已确认范围")
        for doc in (self.guide, read("AGENTS.md"), entry("framecraft"), *map(entry, PLATFORMS.values())):
            self.assertNotRegex(doc, "默认每批 3 [镜帧]|1–2 件事|默认最多 2 个问题")

    def test_mid_flow_platform_and_medium_reads_precede_work(self):
        for doc in (read("AGENTS.md"), entry("framecraft"), self.guide.split("## 阶段 0")[0]):
            gate = next(line for line in doc.splitlines() if "阶段 3 中途" in line)
            self.require(gate, "阶段 2", "选定或更换图像或视频平台、渠道或画风", "立即停下",
                         "写词、改词、生成或编辑前必读", "平台 `SKILL.md`", "编译与参考文档",
                         "风格化、2D 或绘画", "必读 `skills/stylized-art-direction/SKILL.md`")
        self.require(self.guide, "缺必读文档不继续")
        for doc in (entry("framecraft").split("## 多镜分阶段阅读")[1], self.phases[4]):
            rule = next(line for line in doc.splitlines() if "prompt-compiler.md" in line)
            self.require(rule, "Sunburst", "入口", "references/text-and-references.md")
            self.assertNotIn("跨镜参考", rule)

    def test_review_blocks_visible_defects_before_handoff(self):
        review = self.phases[2].split("**进入阶段 3 前**")[0]
        self.require(review, "请用户批准前逐张看实图", "锁定原件", "左右朝向", "看不清标待核")
        core = read("skills/framecraft/references/director-core.md").split("## 开放创作取舍")[0]
        self.require(core, "手指", "握点", "持物", "遮挡层次", "停止交接", "退回认可原件")
        for doc in (review, self.video_core, self.h3.split("## 影视包接入")[0]):
            self.require(doc, "前镜", "手指", "握持", "道具数量与位置", "服装头饰", "不对称",
                         "脸", "年龄", "画风", "锁定项偏差或结构畸形", "直报", "阻断", "称一致")
        for doc in (read("AGENTS.md"), entry("framecraft"), review):
            self.require(doc, "身份、服装或头饰", "禁止沿错图续改", "退回认可原件", "修复该项并复核")

    def test_opening_is_optional_and_routed_during_storyboarding(self):
        route = "references/opening-hooks.md"
        for page in (entry("storyboard-director"), self.phases[1]):
            pointer = next(line for line in page.splitlines() if route in line)
            self.require(pointer, "按需", "首镜", "$action-choreography")
        self.assertNotIn(route, self.phases[0])
        hooks = read(f"skills/storyboard-director/{route}")
        self.require(hooks, "前三秒", "不设统一爆点", "慢开场", "首帧", "0–5 秒", "落点",
                     "高冲突", "尺度反差", "悬疑", "异常", "生活流", "中断", "史诗", "轮廓",
                     "获准", "J-cut", "没有前镜", "全静音", "仅画所选瞬间")

    def test_opening_reaches_writing_directing_and_review(self):
        guide = "skills/storyboard-director/references/opening-hooks.md"
        for path in ("AGENTS.md", "skills/framecraft/SKILL.md",
                     "skills/framecraft/references/routing-matrix.md",
                     "skills/video-roughcut-qc/SKILL.md"):
            with self.subTest(path=path):
                route = next(line for line in read(path).splitlines() if guide in line)
                self.assertIn("前三秒", route)
        hooks = read(guide)
        self.require(hooks, "原稿可胜", "信息顺序", "下一拍", "首帧", "原速",
                     "声先行", "第一个必须保留", "不能推断实际留存率")
        self.assertLess(hooks.index("发起者、受体与时机"), hooks.index("有设计权才比开法"))
        self.require(read("skills/script-development/references/pacing-and-beats.md"),
                     "前三秒", "保密点", "不加镜头表")
        self.require(read("skills/framecraft/references/short-form-recipes.md"),
                     "前三秒", "不另起片头")
        self.require(read("skills/framecraft/references/guided-beginner-mode.md"),
                     "第一句", "第二句接住")

    def test_single_clip_work_does_not_always_need_a_hook(self):
        self.require(self.video_core, "固定首帧", "慢开场", "推迟揭示", "保真测试")
        for platform in ("H3", "Seedance", "Kling", "HappyWan"):
            with self.subTest(platform=platform):
                opening = next(line for line in entry(PLATFORMS[platform]).splitlines()
                               if "前三秒" in line)
                self.require(opening, "片头", "中段", "保真测试", "指定动作")

    def test_direct_video_entries_keep_the_director_default(self):
        # Standalone installs may never see the director or the shared reference.
        start = "已定但没写明的细节"
        end = "不预设首帧或原视频。"
        director = entry("framecraft")
        rule = director[director.index(start):director.index(end) + len(end)]
        self.require(rule, "保留原话", "其他不变")
        for platform in ("H3", "Seedance", "Kling", "HappyWan"):
            with self.subTest(platform=platform):
                body = entry(PLATFORMS[platform])
                self.assertIn(rule, body[:body.index("短镜同义限制只说一次")])
                self.assertEqual(body.count(rule), 1)
        self.require(self.video_core, "指定起点", "从当前进度直接到目标", "不另换地点", "可见承接面", "俯仰方向")

    def test_short_shot_reach_and_output_constraints(self):
        for platform in ("H3", "Seedance", "Kling", "HappyWan"):
            with self.subTest(platform=platform):
                body = entry(PLATFORMS[platform])
                if "references/video-shot-essentials.md" in body:
                    body += read(f"skills/{PLATFORMS[platform]}/references/video-shot-essentials.md")
                self.require(body, "画外的手", "间隙变化",
                             "不列声源", "平台必填格式", "显式禁项", "具体受光表面", "唯一动作顺序")
        self.require(self.video_core, "固定边", "移动边", "画外手", "只调整允许变动",
                     "显式禁项", "具体表面", "唯一路径")
        self.require(entry("stylized-art-direction"), "同一位置词", "不附多余自检清单")
        self.require(entry("action-choreography"), "到接点的路径", "共同站位",
                     "摄影机视角", "不塞长台词", "刀鞘")
        self.require(entry("composition-and-blocking"), "支撑面", "画外肢体",
                     "位移先于特写", "手部大特写", "同类核心家具")
        self.require(entry("lighting-design"), "唯一主光源", "平光资产参考图")

    def test_happywan_and_h3_field_guardrails_and_provenance(self):
        hw = entry("happywan-video")
        self.require(hw, "位移先于特写", "双人同侧避过肩", "手部特写", "同类核心家具",
                     "references/specs-and-modes.md#多模态参考、原生符号与多镜防穿帮",
                     "叠写成一串")
        hw_spec = read("skills/happywan-video/references/specs-and-modes.md")
        self.require(hw_spec, "单一方位权威", "待按实际", "不强加固定机位占比上限", "三连堆叠")
        self.require(self.video_core, "同句不连写")
        h3 = entry("tudou-single-h3")
        self.require(h3, "references/h3-field-guardrails.md", "partially_preserved",
                     "门外敲门", "全蹲", "落地放置式", "不省图",
                     "同步清出 `summary`", "不得残留前情表述")
        h3_ref = read("skills/tudou-single-h3/references/h3-field-guardrails.md")
        self.require(h3_ref, "H3-Base-FL2VA", "H3-Base-Ref2VA", "<scenetrans>", "<cutoff>",
                     "四维排查树", "三层分工", "不强加烟雾", "前情从句残留")
        notices = read("NOTICES.md")
        for repo, commit in (
            ("lixiaoxiao9888-create/happywan-director", "52536a460d412cfd29f7d8f5f08a5503603f0dd7"),
            ("lixiaoxiao9888-create/forest-laoli-h3", "b7618696e8fa699585842a0aeead87c64207fdaa"),
        ):
            url = f"https://github.com/{repo}"
            self.require(notices, f"{url}/tree/{commit}", f"{url}/blob/{commit}/LICENSE", "MIT")

    def test_event_order_is_reachable_from_short_video_entries(self):
        self.require(self.video_core, "原状 → 触发 → 结果", "(dynamic-look-and-effects.md)")
        for skill in ("seedance-director", "kling-video", "happywan-video"):
            with self.subTest(skill=skill):
                intro = entry(skill).split("## 交付前", 1)[0]
                self.require(intro, "触发", "固定机位")
        laws = read("skills/seedance-director/references/model-directing-laws.md")
        self.require(laws, "固定或只准画内运动", "获准运镜", "已有或明确要落叶")

    def test_action_examples_keep_scope_and_visible_contact(self):
        base = "skills/action-choreography/references/"
        design = read(base + "fight-design.md")
        crowd = next(line for line in design.splitlines() if line.startswith("| 一对多 |"))
        self.assertLess(crowd.index("不补人"), crowd.index("1–3 人"))
        self.require(crowd, "指定同步", "固定镜头")
        self.require(read(base + "camera-guide.md"), "接点全程避开遮挡", "不能用空镜跳过")
        self.require(read(base + "screen-impact.md"), "首次露出", "首帧已半开")
        self.require(read("skills/stylized-art-direction/references/2d-anime-and-illustration.md"),
                     "静帧只选一个瞬间", "接触帧")

    def test_fictional_action_routes_and_impact_order(self):
        action = entry("action-choreography")
        self.require(action, "虚构银幕", "不给现实器械用法", "袭击复现")
        for file in ("fight-design", "screen-impact", "camera-guide"):
            self.assertIn(f"(references/{file}.md)", action)
        base = "skills/action-choreography/references/"
        design = read(base + "fight-design.md")
        self.require(design, "一拍完成", "起手 → 拆招 → 结果", "不按六段凑镜数", "没有通用默认档",
                     "写实搏击档", "爽感强化档", "奇幻武侠超能档", "重型长兵器", "骑战", "轻刃",
                     "徒手近身", "一对多", "蓄力顶点", "运动中段", "撞击回弹", "起幅不挪到高潮")
        impact = read(base + "screen-impact.md")
        chain = re.findall(r"(?m)^\d+\. \*\*([^*]+)", impact)
        self.assertEqual(len(chain), 7)
        for label, beat in zip(chain, ("预备", "蓄力", "接触", "位移", "距离", "环境", "回弹")):
            self.assertIn(beat, label)
        self.require(impact, "不要求逐项切", "镜首构图与运镜", "受力方向与接触部位",
                     "材质与环境反馈", "静音", "没有破坏依据")
        camera = read(base + "camera-guide.md")
        self.require(camera, "同侧过肩", "接点必须看见", "剪影过渡", "画外入招", "格挡或相持",
                     "归属", "轴线", "纵深", "16:9", "9:16", "刻意平面", "固定镜头")

    def test_opening_and_fight_method_provenance(self):
        notices = read("NOTICES.md")
        self.assertNotIn("改编为非接触银幕表演", notices)
        sources = notices.split("## 方法参考", 1)[1]
        for repo, license_id, proof in (
            ("zenstory-ai/drama-skills", "MIT", "LICENSE"),
            ("CY-CHENYUE/martial-arts-director-cy", "Apache-2.0", "LICENSE"),
            ("aicontentskills/ai-video-storyboard-skill", "MIT", "README.md#license"),
        ):
            url = f"https://github.com/{repo}"
            line = next(row for row in sources.splitlines() if url in row)
            commit = re.search(r"/tree/([0-9a-f]{40})\)", line).group(1)
            self.require(line, license_id, f"{url}/blob/{commit}/{proof}")

    def test_keyframe_design_precedes_attachment_selection(self):
        cards = read("skills/storyboard-director/references/shot-cards.md")
        staging = cards.split("## 从现场定关键帧")[1].split("## ")[0]
        self.require(staging, "轴侧", "视点", "纵深", "前景", "中景", "远景", "透视缩短",
                     "遮挡", "等距", "重心", "扭转", "余势", "尚未", "剧本", "正侧", "对称")
        plan = self.phases[2].split("```text")[0]
        self.require(plan, "镜卡", "景别", "可辨", "必传", "仅分析", "光向", "明暗", "远近")
        assets = entry("asset-bible").split("## 跨镜交接")[1].split("## ")[0]
        self.require(assets, "候选", "必传", "画中人物依赖")

    def test_sheet_bindings_and_slot_ownership(self):
        refs = read("skills/gpt-image-26-sunburst/references/text-and-references.md")
        sheets = refs.split("## 设定图用于场景关键帧")[1].split("## ")[0]
        self.require(sheets, "实发图号", "结构", "固有色", "线条", "白底", "正侧", "平光",
                     "全件展示", "透视缩短", "遮挡", "裁切", "阴影", "必见", "明确指定")
        compiler = read("skills/gpt-image-26-sunburst/references/prompt-compiler.md")
        rule = next(line for line in compiler.splitlines() if "装备清单" in line)
        self.require(rule, "主体与动作", "关键细节与光影成像", "约束", "禁止", "跨槽", "禁裁")
        style = entry("stylized-art-direction").split("## 人物与环境")[1].split("## ")[0]
        self.require(style, "设定图", "纸白", "暗部", "远近", "明亮水彩", "平涂")

    def test_whole_frame_failures_block_even_with_correct_parts(self):
        review = self.phases[2].split("请用户批准前逐张看实图")[1].split("**进入阶段 3 前**")[0]
        whole, details = review.split("放大查")
        self.require(whole, "交付尺寸", "设定图", "姿势", "同一平面", "平光", "明暗",
                     "受力", "余势", "指定", "静止", "极简")
        self.require(details, "整图失效", "锁定项偏差或结构畸形", "任一", "阻断交接",
                     "部件齐全", "复核")
        core = read("skills/framecraft/references/director-core.md")
        self.assertIn("multi-shot-gates.md", core.split("多镜关键帧送审前")[1].split("放大查")[0])

    def test_handover_edit_loop_and_blank_bg_staging_guards(self):
        actions = read("skills/framecraft/references/action-relations.md")
        self.require(actions, "长柄物交接", "握点", "承重", "朝向", "阶段三选一", "连续可追")
        spatial = read("skills/gpt-image-26-sunburst/references/spatial-and-physical.md")
        self.require(spatial, "长柄物交接", "两次画不对就换输入", "只借姿势的参考")
        editing = read("skills/gpt-image-26-sunburst/references/editing-and-recovery.md")
        self.require(editing, "多轮修图会越修越坏", "只从认可原件出发", "最多两轮",
                     "返图不作画风参考", "最高质量", "形状必须对上的道具改用合成",
                     "合成后不再整图送回编辑", "同一处连续两次没改对")
        sunburst = entry("gpt-image-26-sunburst")
        self.require(sunburst, "多轮修图会越修越坏", "最多两轮", "返图作新镜画风参考")
        review = self.phases[2].split("请用户批准前逐张看实图")[1].split("**进入阶段 3 前**")[0]
        self.require(review, "实际像素和比例", "补白边或黑边", "去掉背景时",
                     "谁在承重", "刃尖朝向", "连续两次修改仍未改善")
        cards = read("skills/storyboard-director/references/shot-cards.md")
        staging = cards.split("## 从现场定关键帧")[1].split("## ")[0]
        self.require(staging, "去掉环境背景", "浮空立绘", "前景肩背", "纵深斜切", "大块补白")

    def test_approved_frame_overrides_assumptions_and_limits_reveals(self):
        video = self.phases[3].split("**批末")[0]
        self.require(video, "写词前重看", "覆盖阶段 1", "与硬锁冲突先停")
        for doc in (video, self.video_core.split("## 动作和运镜")[0], self.h3.split("## 影视包接入")[0]):
            self.require(doc, "重看获准实图", "光向", "朝向与可见侧", "画面左右", "景别",
                         "可见道具覆盖", "冲突推断", "纯首帧无角色参考", "禁止从空镜", "锁定人物",
                         "近景或中近景", "大幅拉远", "起幅", "尾帧")

    def test_voice_risk_precedes_mode_lock_even_across_batches(self):
        handoff = self.phases[2].split("**进入阶段 3 前**")[1].split("选定后")[0]
        self.require(handoff, "先前只选过传图方式也要确认风险取舍")
        for doc in (handoff, self.video_core, self.h3.split("## 影视包接入")[0]):
            warning = next(line for line in doc.splitlines() if "同一说话人" in line)
            self.require(warning, "跨批", "至少两条", "对白或旁白", "锁定输入方式前",
                         "只传", "声音", "不能保证", "明确选", "接受差异", "后期统一配音",
                         "支持", "减少说话片段")
            for quote in re.findall("“([^”]+)”", warning):
                self.assert_plain(quote)

    def test_delivery_budget_accounts_for_pauses_and_serial_actions(self):
        self.require(self.phases[1], "按指定语速", "净发声秒数", "停顿、换气", "不能并行的动作",
                     "先减可选动作", "拆镜或改锁定台词须获准")
        for doc in (self.video_core, self.h3.split("## Output contract")[0]):
            budget = next(line for line in doc.splitlines() if "试读" in line)
            self.require(budget, "发音字数", "除以", "慢速、克制或虚弱", "停顿、换气",
                         "不能并行的动作", "逐句核时间窗", "可选动作", "拆镜或精简台词")

    def test_final_text_recheck_invalidates_stale_checks(self):
        batch = self.phases[3].split("**批末必附")[1]
        for doc in (batch, self.video_core.split("## 一次交付")[1],
                    self.h3.split("## Quality pass before output")[1]):
            self.require(doc, "任何改动后", "最终保存稿", "逐条重跑全部", "未核不得勾选",
                         "六段含 `summary`", "<Subject N> (SN)", "对实图复核光向、朝向与景别",
                         "detailed_description", "起点小于终点", "前窗终点等于后窗起点",
                         "无重叠、无空档")
        self.require(batch, "旧勾选作废", "从零到提交末", "不得只写人名", "复算台词、停顿与动作")

    def test_credentials_and_excluded_files_apply_throughout(self):
        for doc in (read("AGENTS.md"), self.guide.split("## 阶段 0")[0]):
            self.require(doc, "API 密钥", "严禁明文写入命令行、脚本、日志或交付物",
                         "排除的旧文件或目录一律禁读", "包括其中的脚本和配置", "用户明确确认例外")

    def test_questions_wait_for_the_relevant_handoff(self):
        plan, images = self.phases[1:3]
        body, handoff = plan.split("**交完必须停，等用户确认。**")
        self.assertNotIn("？", body)
        self.require(body, "未决的瞬间、传图方式和停声范围标待确认")
        self.assertEqual(handoff.count("？"), 2)
        self.require(handoff, "有歧义", "范围不清才问", "风声、底噪和尾响", "留一点余音",
                     "确认后把起止与恢复首声写回表中", "要进阶段 2 且瞬间未定才问", "动作开始前", "另外多画一张",
                     "高潮图不能冒充起幅", "只做分镜或声音到此结束", "仍执行下方进阶段 3 前的确认")
        self.assertNotIn("传图方式未定时问", plan)
        batches, mode = images.split("**进入阶段 3 前**")
        self.assertNotIn("？", batches)
        self.assertEqual(mode.count("？"), 1)
        self.require(mode, "全部关键帧获准后", "跳过制帧", "需要视频且传图方式未定时问一句",
                     "每镜只传一张图", "不传开头图", "角色设定图", "不能混用", "确实互斥", "逐镜回填输入方式", "首尾帧",
                     "缺必需帧", "纯文本镜头单列，不传图", "未确认不写视频词")

    def test_reusable_examples_leave_platform_limits_in_platform_docs(self):
        modules = ("framecraft", "asset-bible", "cinematic-sound", "storyboard-director", *PLATFORMS.values())
        for doc in (self.guide, read("AGENTS.md"), *map(entry, modules)):
            self.assertNotRegex(doc, r"刘备|华盖|回头立志|百官|群臣|钟磬|\d{2}(?:/\d{2}/|→)\d{2}")
        self.assertNotRegex(self.phases[0], r"\d+\s*[–-]\s*\d+\s*整?秒|\d+\s*秒")

    def test_standalone_handoffs(self):
        contracts = {
            "asset-bible": ("阶段 1", "全局资产与主体锁表", "<Subject N> (SN)", "L1–L4", "跨批"),
            "storyboard-director": ("优先解决平台硬冲突", "色调", "平台时长冲突", "静音范围",
                                    "严禁用说明卡代替", "t=0", "戏剧高潮", "停等用户确认"),
            "cinematic-sound": ("阶段 0", "只停环境声", "恢复首声", "不提前问停声", "交完才问", "阶段 1", "cue sheet"),
            "seedance-director": ("2.6 Flash", "仅旗舰支持 4K", "超过 30 秒", "480p",
                                  "样片模式", "ModelArk", "原生首尾帧与额外参考互斥"),
            "kling-video": ("I2V", "纯文本", "多参考", "色调", "时长", "切点"),
            "happywan-video": ("I2V", "首尾帧", "纯文本", "多模态参考", "色调", "时长"),
            "nano-banana-3": ("默认每批 1 帧", "RGBA", "拆层", "SVG", "规格", "色调", "瞬间", "纯色背景"),
            "midjourney-v9": ("系列", "默认每批 1 帧", "--sref", "Edit", "Generation", "色调", "瞬间", "纯色背景"),
        }
        for module in ("lighting-design", "visual-style-library"):
            contracts[module] = ("阶段 0", "全局色调", "调色范围", "纯色背景边界", "获准后逐镜")
        for module, terms in contracts.items():
            with self.subTest(module=module):
                doc = entry(module)
                self.assertIn(f"`{GATES}`", doc)
                self.require(doc, *terms)
        for module in (*PLATFORMS.values(), "storyboard-director", "asset-bible", "cinematic-sound"):
            with self.subTest(module=module):
                rule = next(line for line in entry(module).splitlines() if GATES in line)
                self.require(rule, "阶段 0", "大白话", "一次只问一件事")
                self.assertNotRegex(rule, "3–5 题|阶段 0 遇停声|锁定色调、关键帧瞬间")
                if module in PLATFORMS.values():
                    self.require(rule, "发问前", "优先解决平台硬冲突", "硬冲突", "色调", "默认每批 1 镜",
                                 "用户指定多镜同看才合批", "批间停等确认")
                    if module in ("tudou-single-h3", "seedance-director", "kling-video", "happywan-video"):
                        self.require(rule, "阶段 3 前再问未定的传图方式", "四项")
                    else:
                        self.require(rule, "阶段 1 交完逐镜安排再问未定的关键帧瞬间", "阶段 2")

    def check_table(self, section, header):
        rows = [line.strip("|").split("|") for line in section.splitlines() if line.startswith("|")]
        self.assertEqual([cell.strip() for cell in rows[0]], header.split(" | "))
        self.assertTrue(all(re.fullmatch(r" *-{3,} *", cell) for cell in rows[1]))
        self.assertGreaterEqual(len(rows), 3)
        self.assertTrue(all(len(row) == len(rows[0]) for row in rows))

    def test_approval_requires_shot_cards_and_sound_sheet(self):
        plan = self.phases[1]
        _, assets, cards, sound = plan.split("### ")
        self.require(assets, "人物与主体清单", "<Subject N> (SN)", "规范名", "不按附件重编号")
        self.check_table(assets, "固定编号 | 统一名称 | 哪段用哪个版本 | 长相或外观依据 | 参考图核对情况")
        self.assertIn("逐镜画面与声音安排", cards)
        template = cards.split("```text")[1].split("```")[0]
        self.assert_plain(template)
        self.assertEqual([row.split("｜")[0] for row in template.strip().splitlines()],
                         ["镜号和时间", "交给工具做多久", "哪些不能改", "画哪一刻",
                          "画面怎么拍", "前后怎么接", "每张图怎么用", "能听见什么"])
        self.require(template, "全片", "成片", "提交时长", "用什么输入", "片内保留", "纯色背景",
                     "年龄比例", "原字", "锁定瞬间", "机位", "上一镜结束", "这一镜开头",
                     "核实情况", "授权", "只取什么", "不抄什么", "逐字台词", "静默起止")
        self.require(cards, "state_out → state_in", "轴侧", "屏位", "L1–L4", "场内状态", "参考依据")
        self.assertTrue(sound.startswith("声音时间表"))
        self.check_table(sound, "镜号和切换时刻 | 跟谁听 | 哪一声或哪段无声 | 全片从几秒到几秒 | 提前或多留几秒 | 让谁先听清、恢复时第一声 | 还要核对什么")
        self.assert_plain("\n".join(re.findall(r"(?m)^\|.*$", plan)))
        self.require(plan, "说明卡", "交完必须停", "未批准不写", "每声或静音窗一行", "末段",
                     "切点减起音", "末音减切点", "不得保留任何环境声", "恢复首声")
        for doc in (plan, entry("cinematic-sound")):
            self.require(doc, "听点", "声源", "全片起止秒数", "事件", "J-cut", "L-cut",
                         "handles", "全静音", "底声", "尾响", "待核", "概述")
        self.assertNotIn("要声音表才", read("skills/framecraft/references/video-audio-core.md"))

    def test_sunburst_first_line_and_five_slots(self):
        images = self.phases[2]
        sunburst = entry("gpt-image-26-sunburst")
        compiler = read("skills/gpt-image-26-sunburst/references/prompt-compiler.md")
        for doc in (images, sunburst, compiler):
            self.require(doc, "首行必须写一句视觉总定调", "对话开场白", "禁止直接以 `场景：` 或 `Scene:` 开头")
        self.require(images, "禁止出现 H3 的 `<Subject N> (SN)` 编号标签", "非纯色外景镜头")
        for doc in (sunburst, compiler):
            self.require(doc, "复杂单帧与多镜关键帧", "五槽")
        slots = ["场景", "主体与动作", "关键细节与光影成像", "用途与基调", "约束"]
        lines = images.split("```text\n")[1].split("```")[0].splitlines()
        self.assertIn("一句视觉总定调", lines[0])
        self.assertEqual([line.split("：")[0] for line in lines[1:]], slots)
        for doc in (images, sunburst):
            self.require(doc, "说明卡", "无槽整段", "逐图", "锁定瞬间", "纯黑", "跨批", "参考职责核对")
            english = ("Scene:", "Subject:", "Important Details:", "Use Case:", "Constraints:")
            positions = [doc.rindex(f"`{slot}`") for slot in english]
            self.assertEqual(positions, sorted(positions))
        self.require(images, "每批附", "仅分析", "正文外", "是否看过", "用在哪一镜", "只取什么", "不抄什么")

    def test_video_batch_checklist(self):
        images, video = self.phases[2:4]
        for doc in (images, video):
            self.require(doc, "默认每批 1 镜", "用户指定多镜同看才合批", "停等确认", "跨批")
        self.require(video, "输出前逐条自检", "批末必附硬自检清单", "提示词外", "中文需求写中文正文",
                     "合并镜不跨批拆开", "Seedance、Kling", "H3 保留英文六段头")
        checks = re.findall(r"(?m)^- \[ \] (.+)$", video)
        self.assertEqual(len(checks), 4)
        self.require(checks[0], "提交时长", "保留区间", "全片切点", "总长")
        self.require(checks[1], "逐字一致", "subject_definitions", "<Subject N> (SN)", "画外声源")
        self.require(checks[2], "模式零混用", "实际输入")
        self.require(checks[3], "声音与静音落点已进时间线", "<d>", "detailed_description", "声桥余量", "全静音窗口", "恢复首声", "无配乐段不混写配乐氛围")

    def test_h3_preflight_controls_the_six_section_contract(self):
        h3 = entry("tudou-single-h3")
        before_output = h3.split("## Output contract")[0]
        self.require(before_output, "时长不合立即停问", "4–15 整秒", "短镜低于平台下限", "非整秒",
                     "合并镜", "合规整秒后裁回", "换模型", "禁止先交越界提示词再加脚注",
                     "模式互斥", "summary", "retention_analysis", "subject_definitions",
                     "首帧 I2V 只用首帧或首尾帧", "Omni Reference", "不上传首帧或尾帧",
                     "纯文本不上传", "全局主体锁表", "每次引用实体都照抄完整",
                     "<Subject N> (SN)", "detailed_description", "overall_soundscape",
                     "禁止简写", "群体 (S2)", "画外声源 (S2)", "批末自检另附在六段之外")
        self.assertNotIn("排除纯分析图以后重新编号", h3)

    def test_production_blockout_kling45_and_choreography_guards(self):
        # P0: 3D blockout positioning, two-step anatomy/style recovery, Kling 4.5 long multi-shot.
        env = read("skills/set-and-environment-design/references/multiview-and-continuity.md")
        self.require(env, "三维白模定位重绘", "纯白或浅灰", "连续光滑网格", "木偶关节缝",
                     "写实中间稿仅限该镜转绘", "严禁顺手沿用为后续镜头的画风基准")
        sunburst_refs = read("skills/gpt-image-26-sunburst/references/text-and-references.md")
        self.require(sunburst_refs, "图序即权重", "提升为图 1", "白模定位图作参考",
                     "input_fidelity: low", "input_fidelity: high", "单人参考扩群像防克隆",
                     "核对拼图禁直接传模型")
        stylized = entry("stylized-art-direction")
        self.require(stylized, "解剖与画风两步法防串味", "写实中间稿")
        kling = entry("kling-video")
        self.require(kling, "4.5", "长单条多镜", "跨幕续接", "多资产汇总核对拼图")
        kling_motion = read("skills/kling-video/references/18-motion-and-continuity.md")
        self.require(kling_motion, "长单条多镜与跨幕续接", "实核当前线路能力与计费",
                     "末尾建议留 1–1.5 秒", "弦乐铺底", "露嘴的可见动作窗", "画外对白", "徒手接刃", "上下分屏",
                     "上一幕净尾实片末帧", "禁止重说上一幕末句")
        self.require(self.video_core, "末尾建议留 1–1.5 秒", "弦乐铺底", "正面露嘴", "净尾版再取末帧",
                     "多资产汇总核对拼图")
        self.require(entry("cinematic-sound"), "弦乐铺底", "末尾建议留 1–1.5 秒")

        # P1: live-frame selection, shot/reverse-shot, original-art turnaround reset, non-turn-based fight & impact frames.
        cards = read("skills/storyboard-director/references/shot-cards.md")
        self.require(cards, "供视频起幅优先选活帧", "脱手定格", "正反打", "正面居中", "回头／不回头")
        sheets = read("skills/character-and-commercial-sheets/references/character-sheets.md")
        self.require(sheets, "原画转目标画风三视图的止损", "整体单步重绘")
        fight = read("skills/action-choreography/references/fight-design.md")
        self.require(fight, "抢拍叠进", "轮流过招", "发力链与速度曲线", "撞实瞬间立刻收清",
                     "全片慢镜配额与零站桩", "1–2 处升格", "视觉母题复用与反转",
                     "人物性格化打法、持续战损与地标收账", "留出一处缺口", "高、中、低三层")
        impact = read("skills/action-choreography/references/screen-impact.md")
        self.require(impact, "碰撞分级与分画风冲击规则", "轻碰撞", "重碰撞", "大招爆发",
                     "分画风冲击色彩规则", "主题色过曝", "贴身重击四要素", "Hitstop",
                     "速度残影只跟兵刃、拳路与飞沙", "人物与坐骑始终保持单一实形",
                     "4–8 帧", "严禁拖成数秒动态漫画", "兵器交叉接点", "上下分屏")
        camera = read("skills/action-choreography/references/camera-guide.md")
        self.require(camera, "1.0–1.8 秒", "高能动作运镜与速度控制", "俯拍限短", "追错对象",
                     "撞前稳住、撞开再跟", "180°–270°", "高潮帧避开前景遮脸", "转场遮镜链")
        diag = read("skills/action-choreography/references/diagnostics.md")
        self.require(diag, "像绕圈散步", "裂出多个分身", "冲锋追击方向读反", "动态漫画", "高潮挡脸")
        kling_play = read("skills/kling-video/references/24-kling45-playbook.md")
        self.require(kling, "references/24-kling45-playbook.md")
        self.require(kling_play, "状态时间表与隐藏特征", "必写锁定态表现", "首尾帧三窗口",
                     "同色系换装", "混介质帧率分层", "审美类否定正向转译", "完全由使用者",
                     "不作为默认或强制流程", "draftId")
        self.require(read("skills/performance-and-acting/references/dialogue-and-i2v-continuity.md"),
                     "物理受限状态说话", "不作通用默认")
        self.require(read("skills/performance-and-acting/references/facial-and-body-language.md"),
                     "多阶段递进与喜剧急停", "多层微表情逐级放大", "喜剧急停与延迟反应")
        self.require(read("skills/cinematic-sound/references/cues.md"),
                     "声场抽空与连续拟音递进", "0.05–0.15 秒", "音高逐记略升")
        self.require(read("NOTICES.md"), "liangdabiao/kling-extreme-performance",
                     "4679720ea26178937171f54cf13eacb01e1b9e30", "Copyright (c) 2026 FS Design")

        # P2: platform-neutral core rules, channel/state guardrails, single-frame breathing room.
        core = read("skills/framecraft/references/director-core.md")
        self.require(core, "空间卡壳与多图纠偏", "白模定位图", "升回第一参考位",
                     "单人参考扩群像", "呼吸感与偶然性")
        for doc in (read("AGENTS.md"), self.guide.split("## 阶段 0")[0]):
            self.require(doc, "新渠道", "路由计费", "参考", "不自动换线或重试", "分目录留档")

        # v0.6.0 full-film retrospective guards: 1+N+1 anchor strategy, clean-tail check,
        # solo frontal portraits for video, frontal dialogue shots, post-production & dual covers.
        self.require(self.phases[2], "长单条多镜工艺", "独立单人正面定妆")
        self.require(entry("asset-bible"), "多视角三视图用于生图锁造型", "独立单人正面定妆图")
        self.require(read("skills/asset-bible/references/asset-isolation-rules.md"),
                     "独立单人正面定妆图", "角色分身")
        self.require(kling_motion, "1 张衔接帧", "独立单人正面定妆", "最后 12–24 帧",
                     "净尾版", "独立单人正面居中", "空鞍无骑手且出画", "不直接塞多视角三视图")
        self.require(read("skills/kling-video/references/09-shot-and-sound.md"),
                     "独立单人正面居中腰上镜头", "说完闭口再切回动作方位")
        self.require(self.video_core, "最后 12–24 帧", "净尾版", "独立单人正面定妆图",
                     "空鞍无骑手且出画")
        qc_doc = read("skills/video-roughcut-qc/references/qc-standards.md")
        self.require(entry("video-roughcut-qc"), "references/qc-standards.md#多幕成片收尾与净尾核对")
        self.require(qc_doc, "多幕成片收尾与净尾核对", "最后 12–24 帧", "净尾版",
                     "线条修复与超分", "黑白水墨与低彩度冲击段", "无字幕母版")
        score = read("skills/cinematic-sound/references/score.md")
        self.require(score, "多幕合剪后期补乐与尾声错峰淡出", "不硬叠第二首配乐",
                     "配乐淡出起点设在原声淡出之前", "发布署名")
        poster_entry = entry("graphic-poster-and-typography")
        poster_ref = read("skills/graphic-poster-and-typography/references/poster-and-key-art.md")
        self.require(poster_entry, "references/poster-and-key-art.md#成片抽帧重绘发布封面")
        self.require(poster_ref, "成片抽帧重绘发布封面", "双帧分职", "跳过原帧的肢体穿帮",
                     "去除血痕", "关键笔画结构", "横竖双版分别重构构图")

    def test_optional_examples_preserve_locked_choices(self):
        fight = read("skills/action-choreography/references/fight-design.md")
        camera = read("skills/action-choreography/references/camera-guide.md")
        play = read("skills/kling-video/references/24-kling45-playbook.md")
        self.require(fight, "不设统一时限", "仅在配色可调时", "保留单色", "不新增护送目标")
        self.assertNotRegex(fight, "须先锁三层|所有攻击在|蓄力不超过")
        self.require(camera, "仅当作品允许漫画分屏", "禁止切镜时", "固定机位和刻意静置照留")
        self.require(play, "指定原字逐字保留", "示例最短需 9 秒", "静音")
        self.require(self.video_core, "画外对白、旁白和跨切延续", "按锁定节奏调整")
        self.require(read("skills/video-roughcut-qc/references/qc-standards.md"),
                     "费用不明标待核", "采用为零时不计算单价")

    def test_routes_have_one_order_and_downstream_exceptions(self):
        routes = []
        for doc in (read("AGENTS.md"), entry("framecraft")):
            section = doc.split("首个命中即停", 1)[1].split("非严格流程", 1)[0]
            rows = re.findall(r"(?m)^\d+\. \*\*(.+?)\*\*。(.+)$", section)
            self.assertEqual([key for key, _ in rows],
                             ["严格流程", "带我做", "轻量多镜草案", "多镜试样", "单镜试样"])
            for (_, row), guide in zip(rows, ("multi-shot-gates", "guided-beginner-mode",
                                              "short-form-recipes", "short-form-recipes", "short-form-recipes")):
                self.assertIn(guide + ".md", row)
            routes.append(section.replace("skills/framecraft/", ""))
        self.assertEqual(*routes)
        recipes = read("skills/framecraft/references/short-form-recipes.md")
        draft = recipes.split("## 轻量多镜草案", 1)[1].split("## 多平台文字对照", 1)[0]
        self.require(draft, "3–6 镜", "没有命中严格流程或带我做", "排除项禁读", "至多三个阻塞缺项",
                     "建议（可改）", "不把建议当确认", "不生成、不上传、不付费、不重抽", "草案不算确认",
                     "不自动启用本模式", "不硬切", "片内镜长不是平台单次生成时长", "用户只要分镜时不附其他稿")
        comparison = recipes.split("## 多平台文字对照", 1)[1].split("## 多镜短片", 1)[0]
        self.require(comparison, "用户明确要求", "不改变已命中的流程审批或批次", "分别读取各自入口",
                     "不混写接口", "不代选版本", "停该分支", "另一独立合规分支可交", "未核平台能力标待核",
                     "不擅自替换用户锁定项", "不自动切换/上传/调用生成/付费",
                     "不等于选定或更换制作平台", "实际提交另核权限")
        for doc in (read("AGENTS.md"), entry("framecraft"), read("skills/framecraft/references/multi-shot-gates.md")):
            self.require(doc, "仅文字对照不等于选定或更换制作平台", "实际提交另核权限")
        for module in ("storyboard-director", "kling-video", "seedance-director", "tudou-single-h3",
                       "happywan-video", "nano-banana-3", "gpt-image-26-sunburst", "midjourney-v9"):
            self.require(entry(module), "轻量多镜草案", "仅在用户要求核心词时")
        for module in ("storyboard-director", "asset-bible", "cinematic-sound", "lighting-design",
                       "visual-style-library", "script-development", "seedance-director", "kling-video"):
            self.assertIn("轻量多镜草案", entry(module))
        for module in (*PLATFORMS.values(), "storyboard-director", "asset-bible",
                       "cinematic-sound", "lighting-design", "visual-style-library"):
            with self.subTest(module=module):
                before = entry(module).split(GATES, 1)[0]
                self.require(before, "多镜试样", "带我做", "不退回阶段 0", "仅严格流程")
                self.assertNotRegex(before, "多镜或跨阶段创作按整包|≥2 镜或跨阶段")
        recipes = read("skills/framecraft/references/short-form-recipes.md")
        self.require(recipes, "两者都不叠加", "已获准的步骤直接沿用", "排除项禁读",
                     "不能为凑数硬切", "未获准不执行")
        self.assertNotIn("凡目标为", recipes)
        guided = read("skills/framecraft/references/guided-beginner-mode.md")
        self.require(guided, "本模式不叠加", "未委托合批时逐镜确认", "故事待确认")

    def test_happywan_handoff_does_not_relabel_wan(self):
        for doc in (entry("costume-design"), entry("performance-and-acting"),
                    entry("action-choreography"), self.phases[3],
                    read("skills/costume-design/references/narrative-arc-and-motion.md")):
            self.assertIn("happywan", doc.lower())
        self.require(entry("video-prompt-reverse"), "不使用 `--target wan`", "HappyWan 跳过本节 CLI")
        self.require(read("skills/happywan-video/references/specs-and-modes.md"),
                     "以下数值均待核", "15 秒起建议", "末尾建议留 1–1.5 秒")
        self.require(read("NOTICES.md"), "skills/happywan-video/SOURCES.md")

    def test_director_mode_precedes_downstream_stage_zero(self):
        scope = self.guide.split("## 阶段 0")[0]
        matrix = read("skills/framecraft/references/routing-matrix.md").split("## 连续镜头")[1]
        director = entry("framecraft")
        for doc in (scope, read("AGENTS.md"), director, matrix):
            self.require(doc, "正式多镜制作", "明确要求逐镜精修", "必须逐级锁定的复杂连续性项目",
                         "平台规格硬冲突", "附件真实性", "用户锁定硬要求", "实际付费生成授权")
            self.assertNotRegex(doc, r"多镜或跨阶段(?:创作)?先|独立交付两项以上，从阶段 0 开始")
        mj = entry("midjourney-v9").split(GATES)[0]
        for doc in (scope, read("AGENTS.md"), director, matrix, mj):
            rule = next(line for line in doc.splitlines() if "短片首帧试样" in line)
            self.require(rule, "继承", "可附一条下游动作草稿", "独立首帧探索", "直接交付",
                         "不退回阶段 0", "不因跨阶段自动触发严格审批")
        self.require(mj, "下段仅限严格流程")
        self.require(director, "本节仅限严格流程", "仅严格流程按[阶段 0", "试样的下游动作草稿")

    def test_mixed_media_reference_and_repair_routes(self):
        routing = read("skills/midjourney-v9/references/reference-routing.md")
        mixed = routing.split("## Cross-dimensional frames")[1].split("\n## ")[0]
        craft = read("skills/midjourney-v9/references/visual-craft.md")
        for doc in (mixed, craft):
            self.assertRegex(doc, r"Never (?:upload|use) a pure 2D or anime character image as global Styles / `--sref`")
            self.assertNotRegex(doc, r"\d+\s*%|Edit Model only when")
        guard, one, two, mask = mixed.split("- **")
        self.require(guard, "approved frame", "both media")
        self.require(one, "identity is flexible", "zones are distinct", "contact is simple")
        self.require(two, "both sides turn photographic or both turn illustrated", "photographic plate",
                     "empty seat", "sun patches", "Web V8.2 Edit Model", "Select", "tabletop or page",
                     "Omit `--v 9`", "2.5D", "same direction", "seams", "Do not redraw approved faces")
        self.require(mask, "pixel-identical", "separate character layer", "real mask", "outside the mask")
        self.require(craft, "local insertion", "protection of an approved background")

    def test_i2v_light_motion_grain_and_qc(self):
        section = self.video_core.split("### I2V 高质感首帧交接")[1].split("\n## ")[0]
        self.require(section, "必须保持", "窗位", "两侧媒介", "主明暗层次", "可以变化", "发尾轻动",
                     "变化后必须联动", "受光面自然过渡", "发丝与衣料投影", "纹身光斑", "光源和树叶",
                     "桌面和书页的光斑大体留在原处", "脸经过明暗边界", "禁止光斑贴在脸上跟着转动",
                     "物理光向", "漫反射", "高光形状必须在首帧建立", "保留并提示动态闪烁风险")
        self.check_table(section, "风险 | 看得见的变化 | 先怎么试")
        risks = re.findall(r"(?m)^\| (低|中|高|极高) \| (.+)$", section)
        self.assertEqual([level for level, _ in risks], ["低", "中", "高", "极高"])
        for (_, row), cue in zip(risks, ("停笔", "仍可见原双眼", "交叉遮挡", "拆开验证")):
            self.assertIn(cue, row)
        self.assertNotRegex(section, r"\d+\s*(?:%|°|度)")
        steps = ["保纹理超分", "极微柔化", "最上层叠加物理胶片颗粒", "颗粒上不做模糊", "调电影反差曲线"]
        offsets = [section.index(step) for step in steps]
        self.assertEqual(offsets, sorted(offsets))
        qc = read("skills/video-roughcut-qc/references/qc-standards.md").split("回片缺陷三层分级")[1]
        self.require(qc, "光斑随脸漂移", "插画角色真人化", "暗部整体抬亮变平光", "发丝与衣料纹理闪烁涂抹")

    def test_short_form_first_turn_and_feedback(self):
        recipes = read("skills/framecraft/references/short-form-recipes.md")
        first, feedback = recipes.split("## 第二轮故障分流")
        self.assertNotRegex(first, r"\d+\s*%|--style raw")
        self.require(first, "先验首帧加最小运动", "优先验高风险段", "第一轮带样稿出场",
                     "题材明确或已点名氛围标杆", "反差很大的方向", "待实测的试验起点", "非官方定值",
                     "想换地点或人物", "未经本次实测渲染", "I2V 动作稿", "声音试段")
        items = re.findall(r"(?m)^\d+\. (.+)$", first)
        self.assertEqual(len(items), 6)
        self.require(items[-1], "参数大白话", "回复结尾", "只要词时省略")
        self.require(first, "指定 4 秒就写 4 秒", "画内中文原字", "局部编辑", "不加 `--v 9`")
        self.require(items[0], "一句画面方向")
        self.require(items[1], "一条可直接复制的原创 MJ V9 首帧提示词")
        self.require(items[2], "一句操作说明")
        self.require(items[3], "三条审美选片淘汰标准", "①", "②", "③")
        self.require(items[4], "5–10 秒最小动作或声音试段")
        prompts = re.findall(r"```text\n(.*?)\n```", first, re.S)
        self.assertEqual(len(prompts), 2)
        for prompt in prompts:
            self.assertRegex(prompt, r"--ar \d+:\d+ --v 9 --raw --s \d+$")
        self.check_table(feedback, "用户反馈 | 这轮只做什么")
        rows = dict(re.findall(r"(?m)^\| (.+?) \| (.+?) \|$", feedback))
        for symptom, remedy in (("光对了", "认可原图"), ("全变真或全变动漫", "两步法"),
                                ("像网游塑料", "铁刃"), ("暗得看不清", "物证"),
                                ("动起来不如原图", "首次漂移"), ("只要首帧", "停在图像环节"),
                                ("要逐镜控制", "严格流程")):
            self.assertIn(remedy, rows[symptom])

    def test_mj_parameter_notes_stay_outside_copyable_prompt(self):
        recipes = read("skills/framecraft/references/short-form-recipes.md")

        def parameter_note(doc):
            prose = re.sub(r"```.*?```", "", doc, flags=re.S)
            note = next(line for line in prose.splitlines() if "提示词带 `--` 参数时" in line)
            self.require(note, "回复结尾", "可复制代码块之外", "一两句大白话",
                         "逐个解释本次实际出现的参数", "不贴参数大全", "“只给提示词”时省略解释")
            return note

        self.require(parameter_note(entry("midjourney-v9")), "--sref", "--sw")
        note = parameter_note(recipes)
        example = recipes.split("```text\n", 1)[1].split("```", 1)[0]
        flags = r"--[a-z]+(?: [0-9:]+)?"
        self.assertEqual(re.findall(flags, example), re.findall(flags, note))
        self.assertNotRegex(example, r"[\u4e00-\u9fff]")

    def test_portrait_timing_and_composition(self):
        recipes = read("skills/framecraft/references/short-form-recipes.md")
        bio = recipes.split("### 声音先行人物志")[1].split("### 音乐驱动")[0]
        self.require(bio, "声音时间线反算", "故事节拍数", "视觉设计数", "实际首帧数", "视频提交任务数",
                     "成片剪辑镜数", "最短 4 秒", "2 秒成片镜", "合并或裁切")
        cuts = re.findall(r"([AB]) [前后] (\d+) 秒", bio)
        self.assertEqual(len(cuts), 4)
        self.assertEqual([sum(int(t) for key, t in cuts if key == source) for source in "AB"], [6, 6])
        self.assertEqual(sum(int(t) for _, t in cuts), 12)
        cards = read("skills/storyboard-director/references/shot-cards.md")
        frames = cards.split("## 人物志的五种叙事构图")[1].split("\n## ")[0]
        self.check_table(frames, "构图 | 这一拍要看清什么")
        self.require(frames, "缩略图第一眼能找见叙事核心", "前景暗框露亮区", "贴地仰拍双腿托物证",
                     "高位俯视孤立主体", "逆光背影开大空间", "极近景局部接反应")
        self.require(read("skills/framecraft/references/director-core.md"),
                     "前景暗框", "明确叙事用途", "辨认窗口", "保留这一有意构图")

    def test_medium_and_surface_specific_light(self):
        self.require(entry("stylized-art-direction"), "视觉完成度", "日常不完美", "软塑形 2.5D",
                     "flat cel shading", "硬边平涂赛璐璐")
        self.require(read("skills/lighting-design/references/style-modes.md"), "粗麻纤维凸起吃侧光",
                     "褶皱深处仍暗", "积水反出窗光", "干石保持哑光", "铁刃", "断续窄亮线",
                     "局部反射", "漫反射", "多尺度树影光斑", "避开眼口", "微溢散只限最亮受光边缘")

    def test_short_form_recipes_mj_lighting_and_defect_triage(self):
        recipes = read("skills/framecraft/references/short-form-recipes.md")
        self.require(entry("framecraft"), "references/short-form-recipes.md", "先看样片", "直接交付")
        self.require(read("AGENTS.md"), "skills/framecraft/references/short-form-recipes.md", "先看样片")
        self.require(recipes, "情绪留白单镜", "声音先行人物志", "音乐驱动高燃动作片",
                     "先看样片", "直接交付", "逐镜精修", "融光不融画风",
                     "防游戏塑料光", "Style Reference", "--sref", "21:9")
        self.require(entry("stylized-art-direction"), "跨次元同框：融光不融画风", "共同物理证据", "塑料人偶")
        self.require(entry("lighting-design"), "跨媒介同场共光", "references/style-modes.md")
        self.require(read("skills/lighting-design/references/style-modes.md"),
                     "高对比空气光束与防游戏塑料光", "跨媒介同场共光", "审美疲劳")
        self.require(entry("midjourney-v9"), "visual-craft.md", "动作余量", "防塑料光")
        self.require(read("skills/midjourney-v9/references/visual-craft.md"),
                     "Video keyframe craft", "Framing headroom for motion",
                     "without plastic CG sheen", "Cross-dimensional mixed-media fusion",
                     "Series consistency without visual fatigue")
        self.require(read("skills/performance-and-acting/references/behavioral-timing.md"),
                     "情绪单镜动作停止规则", "到位即止", "叫醒沉睡同伴")
        self.require(read("skills/storyboard-director/references/shot-cards.md"),
                     "声音先行人物志与蒙太奇选画四问", "因果核查", "音乐高燃动作片的节奏呼吸", "全景阵型停顿")
        self.require(entry("cinematic-sound"), "Audio-First", "物证或远景承载")
        self.require(read("skills/action-choreography/references/fight-design.md"),
                     "去色可辨的运动区分与特效分级", "看清站位 → 看清出手 → 看清结果")
        self.require(read("skills/video-roughcut-qc/references/qc-standards.md"),
                     "回片缺陷三层分级与有效秒数记录", "必须修", "优先修", "可容忍", "最终采用有效秒数")

    def test_happywan_video_module_contracts(self):
        hw = entry("happywan-video")
        specs = read("skills/happywan-video/references/specs-and-modes.md")
        sources = read("skills/happywan-video/SOURCES.md")
        self.require(hw, "HappyWan", "HappyWan-Prime", "直接继承该模式", "不退回阶段 0",
                     "references/specs-and-modes.md", "单首帧图生视频", "首尾帧",
                     "长单条分段", "末尾建议留 1–1.5 秒", "无配乐", "不作为默认或强制要求")
        self.require(specs, "2–45 整秒", "480P / 720P / 1080P", "24 fps", "21:9",
                     "高质感首帧进 I2V 防退化", "纹身光斑", "双媒介",
                     "低分辨率试拍", "常见回片排障", "原生音擅自加了廉价背景音乐")
        self.require(sources, "阿里云百炼", "HappyWan", "以当前实际界面和接口回执为准")
        self.require(entry("framecraft"), "$happywan-video")
        self.require(self.video_core, "HappyWan")
        self.require(read("AGENTS.md"), "skills/happywan-video/SKILL.md", "HappyWan")
        self.require(read("README.md"), "29 个技能", "skills/happywan-video/SKILL.md")

    def test_guided_beginner_mode_issue11_contracts(self):
        guided = read("skills/framecraft/references/guided-beginner-mode.md")
        self.require(entry("framecraft"), "references/guided-beginner-mode.md", "一页非执行路线", "双代表镜")
        self.require(read("AGENTS.md"), "skills/framecraft/references/guided-beginner-mode.md", "大白话操作卡")
        self.require(self.guide.split("## 阶段 0")[0], "guided-beginner-mode.md", "带我做模式")
        self.require(read("skills/framecraft/references/short-form-recipes.md"), "guided-beginner-mode.md")
        self.require(guided, "非执行制作路线", "20–30 秒", "一次只问一个实质选择",
                     "代表镜 1（近景人物与材质定调）", "代表镜 2（空间尺度镜）",
                     "沿用什么 / 本镜变什么 / 上传哪张已获准图",
                     "1 条最易上手路线 + 1 条可选替代", "严禁编造实时价格",
                     "大白话操作卡", "用什么工具", "传哪几张图", "输出文件名", "怎么验成功",
                     "不自动扩张审批范围", "不懂模型", "无法上传参考", "只有文字宿主", "临时中断再恢复",
                     "文字独立于随机生图", "连续两次单变量返工仍无改善", "同条件常规 LLM 提示词盲测对照",
                     "第一轮固定填空骨架", "严禁列出 29 个技能名")
        self.require(read("AGENTS.md"), "硬分流出口", "不要打开", "multi-shot-gates.md")
        self.require(entry("framecraft"), "阅读隔离", "不要打开")
        self.require(read("skills/framecraft/references/short-form-recipes.md"),
                     "第一轮固定回复骨架与防错小抄", "5 条硬红线", "别直译进 MJ 的抽象指令",
                     "换成具体可见画面词", "clear headroom above both heads")

    def test_multi_shot_short_form_gate_and_kling_density_guard(self):
        recipes = read("skills/framecraft/references/short-form-recipes.md")
        kling_motion = read("skills/kling-video/references/18-motion-and-continuity.md")
        for doc in (read("AGENTS.md"), entry("framecraft")):
            self.require(doc, "先盘点并交剧情骨架", "获准后交试段简分镜", "再获准才写词", "不跳批、不提前生成",
                         "references/short-form-recipes.md")
        self.require(recipes, "20–90 秒", "多镜短片开工硬顺序", "开工先盘点已有素材",
                     "只交 1 页剧情与节拍骨架", "严禁跳过剧情直接要生图/生视频授权",
                     "一口气倒出二三十镜全片分镜", "只拆选定试段的 3–5 镜简分镜",
                     "才写试段生图与视频词", "仅要词到此停止", "付费授权", "6–15 秒节奏块")
        self.require(kling_motion, "单条长镜头密度控制", "15 镜平均 2 秒", "15 镜平均 3 秒",
                     "6–10 个清晰叙事拍", "6–15 秒高爆节奏块")

    def test_multi_combat_anchor_comic_bridge_and_climax_three_beat(self):
        fight = read("skills/action-choreography/references/fight-design.md")
        camera = read("skills/action-choreography/references/camera-guide.md")
        diag = read("skills/action-choreography/references/diagnostics.md")
        cues = read("skills/cinematic-sound/references/cues.md")
        self.require(fight, "高潮三拍", "失败 → 代价特写 → 破局", "切镜后自动完好复原",
                     "阵营色码与移动空间锚点", "实体中心坐标", "动作喜剧停顿")
        self.require(camera, "极短漫画分屏过渡桥与锚点回正", "0.4–0.8 秒",
                     "高反差多格漫画分屏", "核心载体或护送目标反应镜")
        self.require(diag, "战损特写切镜后突然复原", "漂浮小黑点")
        self.require(cues, "阵营音色与语言分工", "单凭听觉即可分清敌我")

    def test_anime_spectacle_short_clip_and_backdrop_lessons(self):
        fight = read("skills/action-choreography/references/fight-design.md")
        recipes = read("skills/framecraft/references/short-form-recipes.md")
        kling_motion = read("skills/kling-video/references/18-motion-and-continuity.md")
        self.require(fight, "区分廉价光污染与动漫视觉奇观", "一刀切禁止大尺度视觉奇观",
                     "严格保留用户要求", "打斗思维：如何把动作拍出", "招牌大招构图",
                     "极端尺度与景别跳切", "动作签名", "大动势", "标志性短台词")
        self.require(recipes, "长单条与短片碎剪分工", "0.8–1.5 秒",
                     "4–10 秒高清短片段分段生成", "极简纯色底与实景纵深各自怎么打",
                     "极端景别跳切", "分幕气象与色温切换")
        self.require(kling_motion, "通道能力严重缩水", "严禁带病硬跑剩余预算",
                     "0.8–1.5 秒的动漫高燃踩点混剪")
