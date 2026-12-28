---
name: tudou-single-h3
description: Use when a creator needs one ready-to-paste MiniMax H3 prompt for a single video clip, with or without reference images. 适用于单片段 H3 提示词、对白语气、声音标签、微表情与多情绪表演编排，支持纯文字需求、参考图和逐镜返工。
---

# MiniMax H3 单片段提示词

## 写六段前先核对

已定但没写明的细节，保留原话，如“各自沿用原色和原形”。不擅填颜色、造型或服装。“其他不变”只限定改动范围。既没给素材也没指定模式时，直接写画面，不预设首帧或原视频。指定终点就停，发光逐件交代受光处。六段间的机位、时序和声音要一致，短镜同义限制只说一次，保留必填段。

写片头时让前三秒的动作或话音落在实际镜行和对应时间内，不能只在摘要里说有悬念。只做中段、保真测试或指定动作时不另加钩子。

设计运镜时把机位运动写在 `<d>` 之外、与人物动作分句，补齐起幅、主运动与方向、速度起止、可见参照幅度、落幅与触发动机；单镜只留一种主运动意图，至多配一个留框补偿运动，禁叠多意图冲突组合。后拉揭示、越障、穿窗等大跨度运镜先核首尾帧或参考模式边界，甩镜、急推、希区柯克变焦与变速优先拍清晰原片交后期剪辑。已锁定的固定机位照留，整包按需查 `skills/storyboard-director/references/camera-movement.md`。涉及重特效时按媒介写物理结构与实景四层联动（局部受光、遮挡景深、空气扰动、退去留痕），大跨度变身消散优先首尾帧加过渡介质，精确文字全息 UI 拍干净底片交后期合成，未要求特效不添加，整包按需查 `skills/framecraft/references/dynamic-look-and-effects.md`。

画面只写能看见的动作，不给画外的手另编动作。核对移动边、固定边与间隙变化。六段各写本段所需，不重复全套限制。固定机位只写一次。全静音只写“全程静音”，不列声源。仅禁配乐写“无配乐”及要听见的声音。压缩时必须保留用户原话里的每项显式禁项（如无粒子、不升格），写清具体受光表面与唯一动作顺序，不写成泛称或二选一。保留用户原句、必见细节和平台必填格式。

继承总导演的单镜试样、多镜试样和带我做模式，按当前获准范围交付，不退回阶段 0。未分流时整包先按 `skills/framecraft/SKILL.md` 判断，单独安装只做已委托的部分。

仅严格流程按整包 `skills/framecraft/references/multi-shot-gates.md` 执行。阶段 0 发问前核下方版本与模式。用大白话，一次只问一件事。优先解决平台硬冲突，有剧本再问色调、纯色背景边界，无剧本先确认故事、时长节奏与对白。硬冲突严禁标“默认”或“推荐”。逐镜安排与声音时间表获准后，阶段 3 前再问未定的传图方式。默认每批 1 镜，用户指定多镜同看才合批，批间停等确认，四项批末自检另附在六段之外。单条也必须过以下检查。

1. **时长不合立即停问**。H3 基础版 V2 每条提交只收 4–15 整秒。短镜低于平台下限、超长或非整秒时，先列冲突，等用户明确选择合并镜、补至合规整秒后裁回、换模型等可行方案（超长可拆段）。禁止先交越界提示词再加脚注。「全按默认」不能替代裁决。获准裁切后六段覆盖完整提交时长，另记成片保留区间。
2. **模式互斥**。逐镜选一种，`summary`、`retention_analysis`、`subject_definitions` 三处必须一致。混用、缺必需帧或参考超限就停问，禁止带冲突写稿。
   - 首帧 I2V 只用首帧或首尾帧，写起止画面与片内实体。禁止称「参考图 1」或分配额外上传参考、保留等级。
   - Omni Reference 只按所选参考素材逐项绑定，不上传首帧或尾帧。下文参考图分工和保留等级仅适用此模式。
   - 纯文本不上传素材，只定义文字实体，在 `retention_analysis` 明示无上传参考。
   - **锁定输入方式前跨批查声线**。同一说话人在至少两条有对白或旁白，先告诉用户“只传开头图，没有声音样本，分开做不能保证每条都像同一个人的声音。”让用户明确选择接受差异、后期统一配音、改用支持音频的 Omni Reference（放弃首尾帧）或减少说话片段。未确认不继续。
3. **逐字绑定**。多镜沿用全局主体锁表，单镜先在 `subject_definitions` 定义。六段中每次引用实体都照抄完整 `<Subject N> (SN)`，包括 `summary`，禁止只写人名。逐条查 `detailed_description` 和 `overall_soundscape`。例如 `<Subject 2> (S2)` 的规范名为群体，画外仅描述声源位置，禁止简写为 `群体 (S2)` 或改名为 `画外声源 (S2)`。不改台词或画内原字。
4. **有关键帧才核图**。多镜关键帧送审前对照原件与前镜查手指握持、道具数量与位置、服装头饰和不对称细节、脸与年龄、画风、左右朝向。锁定项偏差或结构畸形逐镜直报并阻断，不能称一致。编译前重看获准实图，用光向、朝向与可见侧、画面左右、景别、可见道具覆盖旧案的冲突推断，六段同步改。分清朝哪边与露哪侧脸，看不清不猜。
5. **检查起幅能否支撑动作**。纯首帧无角色参考，禁止从空镜补出锁定人物，禁止从近景或中近景大幅拉远补全未见空间和人群。换含人物或更宽的起幅，或获准后补合适尾帧、改用独立参考模式，不能混传。

## 影视包接入 · 短需求、长提示与返工

短需求先抓一个可拍的变化。例如“她笑着说狠话”可让礼貌笑容维持，目光先停住，语气转冷。只在用户给出台词或允许创作对白时安排具体话语。近景靠眼口与声音，远景靠可见姿态，别为展示细节擅自切镜。

长提示先在内部对齐时长、切点、说话人、逐字台词、禁音项和每张素材的职责。构图图若同时是指定人物来源，保留其身份职责。排除纯分析图后只重排附件序号，主体编号不变。接收光色或表演建议时融入同一时间线。返工只改指定节拍，核对前后的视线、声音与动作接续，交付仍用下方六段。

**反推交接**。只接收选定片段和授权编辑要求。把起幅、动作轨迹、机位、落幅与时间窗核对到同镜证据，听不清的原声不补词。反推模块的 `--target h3` 只编译已核对的中文连续单镜，六段见 `prompt_native.txt`。通用 `--target minimax` 不是 H3。不要把双语分析稿、素材路径或证据图集当成最终输入。多切点、跨语言或多参考由本技能另行编排，未经确认不合并片段。

**先算能否演完**。按要求逐句试读，或用发音字数除以预计每秒字数估算净发声时间。慢速、克制或虚弱时按实际气口保守估算。加上停顿、换气、反应和不能并行的动作，逐句核时间窗，再核成片保留区间。超时先减可选动作，仍超就报缺几秒，请用户决定拆镜或精简台词，禁偷加速或改锁定原句。

**动作预算**：每镜默认至多一个主体核心动作、一个镜头运动、一个环境附属运动，允许留空。逐条交代“从哪儿 → 怎么动 → 最后在哪里或沿何方向继续”。细节从属同一原因；指定的复杂调度分拍复核而不强删。两人分别绑定身份依据、位置、动作与声音；视线和节拍按剧情分开，明确要求同步的表演照办。回片重点查遮挡前后、交接物和尾段，不宣称超过某秒必然衰减。

**紧凑单动作**。先讲清一个核心动作，交代运镜（可固定）、声音、光色与排除项，再放回原有六段。比如「固定近景，暖黄灯下，手指把旧票根沿折痕撕开。只听纸裂声，手停在画内，不切镜、无配乐。」这只是动作写法，正式交付仍保留文戏节拍和完整六段。

**版本核对**：[MiniMax-H3 基础版 V2](https://platform.minimax.io/docs/api-reference/video-generation-v2-create) 为 4–15 整秒；纯文本指定画幅，首尾帧模式按图自适应且不能混用参考模式。不要默认上传；版本未知或创作时长不合时，区分创作要求和可提交范围，先确认，不自动改时长。未指定时长时按动作与对白自然所需在支持范围内选合理值（六段和标签是写作约定）。

**Omni Reference 协作**。基础版横幅可参考原生 2560×1440 / 24fps 同步音画，按实际 API 版本、画幅与模式核实。分类上限为 9 图 + 3 视频 + 3 音频，当前 V2 混合参考合计最多 12 份，不能把三类上限相加当作可用总量。逐项说明身份、运动或声音用途；多段项目全片图槽顺序一次钉死不省图，防 `Picture N` 前移错位。超限先指出冲突，保留必需项，不自动上传，不与首尾帧模式混用。参考音频不改写已锁台词或静音要求。

**真机防崩与双模式参考**。涉及穿门/开窗、画外敲门、低姿态窄缝、跨人递物、同性别多说话人、跨切点对白（`<scenetrans>`/`<cutoff>`）、FL2VA 三字段接口、平光参考图补氛围或生成卡死排障时，按需读[实测防崩与格式排障](references/h3-field-guardrails.md)。核心五条防线：人绝不直接穿过门窗帘洞（防半透明融化，改停在门内扶门或拍门合上）；段内发生门窗或抽屉开闭时，场景在 `retention_analysis` 标 `partially_preserved` 且变化前各镜维持闭合态（防单扇门分裂双扇门）；门外敲门/脚步等画外声源动作不写入画面正文，正文只写门内可见受迫反馈（防屋里主角代演敲门）；避开全蹲低机位与薄物穿极窄缝过程（改弯腰与地面静置结果态防冻帧）；段内无走位不换依托物与左右屏位，双人同框第二人只写静止锚定不写旁观动词（防左右双分身），跨人递物改落地放置式（防穿模）。门外全程不入画角色不挂 `<Subject N>` 标签。已改写删掉的高危过程（穿门跨槛、门底缝塞物、全蹲、画外人物敲门动作、手对手直递）同步清出 `summary` 与正文全文，不在 `summary` 里以前情从句回写原过程。[方法参考与许可](SOURCES.md)

After confirmation, deliver one ready-to-paste prompt per approved clip. Only Omni Reference uses the image-role workflow below. Infer roles within the selected mode and preserve the intended identity, wardrobe, location, and visual style.

## Scope and defaults

- Deliver one clip prompt per request, not a full-film production package or multiple alternative clips unless requested. This skill writes prompts; it does not upload assets or spend generation credits.
- A single clip may contain cuts when the user requests them. Otherwise prefer one continuous shot with a clear action progression; do not impose a three-shot structure.
- Follow the requested genre, visual style, performance, and audio. Do not default to Japanese settings, winter, romance, prayer, photorealism, or music-video treatment.
- If timing is unspecified, pick a natural planning duration within the supported range (for example 4–15 seconds) that fits the requested action and dialogue pace, using 6 seconds only as a fallback when there are no other timing cues, and identify it as the assumed duration in `summary` rather than a claimed H3 platform limit. Do not invent supported resolutions, durations, or API parameters. Leave aspect ratio unspecified unless supplied or reasonably inferable.
- For a standalone single shot, ask only when essential missing input prevents a faithful result. If an explicitly required image is unavailable, request it rather than inventing its contents.

## Output contract

For each approved clip, output one complete prompt using these six headings in this exact order:

```text
subject_definitions:
summary:
retention_analysis:
detailed_description:
overall_soundscape:
non_diegetic_music:
```

Copy each complete token such as `<Subject 2> (S2)` from the definitions on every mention. Write the prompt in the user's requested language; for a Chinese-language request without a stated preference, write Chinese. Keep dialogue and visible text in the user's original language. Do not add a preface, explanation, prompt fragments, or a second alternative unless requested.

Use a compact production-prompt structure: subject definitions first, then a one-paragraph summary stating duration, format, story beat, and reference-role separation; then a per-subject retention analysis; then a global visual lock followed by timed `[Shot 1]`, `[Shot 2]`, and onward blocks.

## Reference-role inference

Classify every supplied image before writing:

- A character portrait, turnaround sheet, or outfit sheet becomes a fully preserved character subject.
- An environment, building, or location image becomes a fully preserved scene subject.
- A cinematic screenshot becomes an attribute-transfer-only style subject when separate images already establish the target characters or setting, or when the screenshot primarily communicates lighting, grading, lens quality, or atmosphere rather than a reusable subject.
- A composition, staging, pose, or action screenshot becomes an **extraction-only analysis source** when separate images already establish the target characters and setting. Inspect it, extract its camera angle, framing, spatial proportions, left/right placement, depth layers, and action geometry, then **exclude it from the final H3 reference-image upload set**.

Honor the user's approved roles. Stop for conflicting modes or required bindings. For minor ambiguity within Omni Reference, state the least disruptive assumption in `retention_analysis`. When character cards and scene assets coexist with a cinematic frame, favor treating that frame as a pure visual-style reference so it cannot overwrite the supplied identities, wardrobe, setting, or blocking.

## Composition-reference extraction rule

When the user provides a separate image only to communicate composition, person placement, pose, interaction, camera height, or action rhythm, do not let that image compete with the target identity references. A visually strong composition screenshot can otherwise cause H3 to copy its faces, wardrobe, and setting even when the prompt says otherwise.

1. Classify it internally as `extraction_only`; do not create a `<Subject N>` for it and do not mention it as a H3 reference image in the final prompt.
2. Translate its useful visual information into direct text constraints: camera angle and height; shot size and crop; frame percentages; screen-left/screen-right placement; foreground, middle-ground, and background layers; scale relationships; gaze lines; pose; hand placement; and action timing.
3. Bind identity, wardrobe, and environment to the designated character and scene references. Keep the full tokens, e.g. `<Subject 2> (S2)` and `<Subject 3> (S3)`.
4. Exclude every recognizable element from the composition source: faces, hair, wardrobe, accessories, scene, architecture, lighting, grading, captions, and visible text. Preserve only the abstract spatial/action rule in words.
5. Exception: if the same image is the user's only source for a character, location, or required first frame, it is not extraction-only; classify it using the ordinary character, environment, or first-frame rules instead.

For a reference set containing scene + target character cards + a composition screenshot, the final H3 upload set normally contains only the scene and character cards. The composition screenshot stays outside H3; its extracted constraints appear only in `detailed_description`.

Map final upload positions to the locked subject tokens explicitly. Excluding analysis sources changes attachment positions only. Never renumber subjects to match upload order.

With an actual first frame, keep only the subject bindings and essential visible locks in the six sections. Continue the supplied pose, grip, layout and light from the first instant. Describe timed changes and how they reach any supplied end frame. In a director handoff, preserve the agreed beats, listening position, contact cues and silence windows. Without a first frame, establish the visible opening state, including distinguishing traits, wardrobe, placement and relevant surroundings.

## Style-reference control

When an image is a style-only reference, define it strictly as an attribute transfer matching the reference's actual medium, never as source content. List only attributes that genuinely belong to that medium (for live-action: cinematography, lens character, lighting, grading, bokeh/grain when present; for 2D animation, ink wash, or stylized art: linework, brushwork, shading method, palette, texture — never inject `bokeh`, `grain`, or `skin tone` into non-photographic or people-free media). The block below is a live-action example — adapt or drop photographic terms for other media:

```text
<Subject N> (SN) uses reference image K solely for visual style. Transfer only its medium-appropriate visual language (for example, artistic direction, color palette, color-temperature relationship, contrast, lighting logic, material rendering, and — if live-action — lens character, depth of field, grain, and highlight roll-off). Do not transfer any recognizable people, faces, hairstyle, wardrobe, objects, architecture, text, composition, camera angle, pose, or action from <Subject N> (SN).
```

In `retention_analysis`, label that subject `attribute_transfer`; label characters and locations `fully_preserved`.

In `detailed_description`, begin with a direct separation between content and style. State that the style reference controls **how the video is rendered/photographed and graded**, while character, wardrobe, scene, blocking, and action come only from the fully preserved subjects. Then use an adaptable continuity lock tailored to the actual medium (the example below shows live-action terms; replace with linework/shading/brushwork continuity for 2D or stylized media, and keep weather, particles, or bokeh only when the requested scene and medium actually use them):

```text
All shots must continuously retain the overall color system, color-temperature relationship, luminance distribution, contrast, lighting logic, material rendering, and artistic medium of <Subject N> (SN). Cuts must not cause a jump in palette, lighting ratio, rendering texture, or (when applicable) focal feel and skin rendering. Preserve only scene-appropriate weather and environmental depth cues fitting the chosen medium.
```

A visual-style reference is optional. If none is supplied, follow the user's written style instructions and derive restrained continuity constraints from available content references. If neither provides a style, use neutral visual language without inventing a genre-specific direction. Apply style-reference separation only when such a reference exists.

## Scene and performance workflow

1. Convert the user's story into a timed, shot-by-shot sequence. Respect all stated durations, hard cuts, camera distance, screen positions, and audio constraints. Use `00:00.000` timing and `[Shot N]` labels. State the total duration and aspect ratio when either is specified or inferable.
2. Use unambiguous framing language. Describe both shot size and crop, for example: `two-person medium-close shot, framed from mid-thigh upward`. For a two-person close shot, state focus ownership according to the staging and medium: when foreground/background separation is wanted, specify which face is sharp and which is soft; for same-plane blocking, deep focus, or flat 2D media, both figures may stay sharp.
3. Preserve continuity across cuts: character identity, outfit, accessories, time of day, location, props, weather direction, and screen-left/screen-right placement remain stable unless the user requests a change.
4. For delicate emotional beats, select only the 1–2 visible facial or postural changes that genuinely fit the framing, character, and emotion, and order them chronologically with clear cause and outcome (do not run every scene through the same fixed pupils → head → eyelid → mouth checklist).
5. Restrict a delicate emotional beat to one clear change at a time. Choose the actual movement from the user's scene and intended performance, not a default smile or eye-opening routine. Limit exaggerated movement only when it conflicts with the requested acting; preserve explicitly requested broad smiles, abrupt turns, or heightened performance.
6. Let the ending rhythm match the scene: hold a brief resting beat when quiet emotional aftermath calls for it, or end cleanly on ongoing motion or an abrupt cut when the story wants momentum. Do not tack a mandatory static tail pose onto every clip.

## Professional emotion-performance planning

When a request involves emotional acting, treat emotion words as outcomes to be earned, not as a list of expressions to display. Before drafting the timeline, internally define this compact performance brief:

1. **Given circumstance and trigger:** What has just happened, who is the character responding to, and what specific visible, audible, or already-established fact begins each change? Do not invent a trigger when the user has supplied none; use the least disruptive continuity-based trigger or keep the performance internally motivated and restrained.
2. **Objective, obstacle, and subtext:** What does the character want from the other person in this moment, what prevents it, and what are they unable or unwilling to say outright? Let dialogue, silence, and gaze serve that intention rather than label emotions.
3. **Emotional quality and intensity:** Distinguish the quality of an emotion (for example, indignant hurt versus betrayed anger; frightened compliance versus startled fear) and its intensity level. Do not treat every "sad," "angry," or "afraid" request as the same facial shape.
4. **Emotional arc and carryover:** Plan a causal path with readable stages—such as contained anger → hurt exposure → loss of control—rather than abrupt swaps. A later state retains appropriate residue from the prior one: anger may remain in breath and diction after tears begin; fear may remain in gaze and vocal hesitation after a plea.
5. **External score:** Select only the visible and audible evidence that the supplied framing can show: face (eyes, brows, mouth, jaw), voice (pace, volume, texture, pauses), and body only if the user permits it and the framing supports it. Coordinate all selected channels with the same event and avoid decorative gestures.
6. **Character and situation calibration:** Match amplitude to the stated personality, relationship, privacy of the setting, and stakes. A request for heightened performance permits larger, still-causal expression; a request for restraint favors pressure, interruption, and incomplete release rather than stock gestures.
7. **Playable endpoint:** State what remains at the end—recovered resolve, suspended fear, unresolved sobbing, relieved warmth, etc. Do not reset to neutral or a smile by default.

For actor-test prompts, make the acting challenge observable without turning the output into a grading rubric: provide a clear trigger, a legible inner shift, coordinated facial/voice evidence, and an end state. When the user asks for evaluation criteria, map the result to psychological causality, emotional quality, transition continuity, technical coordination, control of intensity, and felt realism.

## Actor performance: voice, expression, and timing

When a clip involves dialogue, vocal performance, or facial acting, read [演员演绎速查表](references/actor-performance.md). Select only the entries that serve the requested performance; do not paste the whole glossary into the prompt.

### 根据用户输入选择，不随机搭配

速查表是可选表达词库，不是随机抽取池，也不是每次必须覆盖的清单。先理解用户内容，再选择能实现这段表演的词条；不为了丰富画面、增加变化或展示标签而添加动作。

1. **提取依据**：识别用户明确指定的演法、禁用项、原始台词、人物关系与意图、正在发生的事件、情绪起点与变化、景别和时长。未提供的信息不编造成确定事实。
2. **按优先级判断**：用户明确演法与限制优先，其次是剧情事件和人物意图，再其次是台词语义与上下文。不能仅凭一个词或问号推断哭腔、愤怒、恐惧或嘲讽；如用户要求“笑着说狠话”，应保留笑与狠话的反差。
3. **先定表演节拍**：明确谁在什么刺激下产生什么变化，以及何时说话、停顿或保持沉默。没有情绪变化的平静陈述可以维持自然表情，不必制造转折。
4. **分别选择声音和可见动作**：对每个候选标签或微表情，内部确认“输入依据 → 表演目的 → 具体表达 → 触发时机”。声音、面部动作可表达不同层次的情绪，但这种反差必须有用户要求或情境依据。没有依据的候选项删除；不需要声音标签时可以只保留普通对白。
5. **检查可执行性**：只保留当前景别可读、时长可容纳且互不冲突的动作；根据克制或外放的演法调整幅度。不能为了加入某个词条而改写用户台词、人物意图或镜头计划。
6. **依据不足时收敛**：选择中性、自然、最少附加动作的表达，不随机补哭、笑、喘、结巴、耳语或吞咽。只有缺失信息会改变核心剧情或表演含义且无法保守处理时才询问。

以上判断在内部完成，默认仍只交付六段完整提示词；用户询问选择理由时，再说明输入依据与选用项的对应关系。同一输入的表达可以变化，但表演意图、强度和触发依据应保持一致。

### 将表演意图组织成连续过程

- 先确定人物此刻想做什么、为什么迟疑或改变，再安排可见动作。同一句台词可表达害羞、崩溃、麻木或克制，不能由台词字面直接套用演法。具体方法见[演员演绎速查表中的编排规则](references/actor-performance.md#从表演意图到连续过程)。
- 按需要形成“起始状态 → 刺激或准备 → 变化或中断 → 说话／行动 → 余波”的因果链；这不是固定五阶段模板，平静陈述不必制造爆发，短片段也不必填满所有阶段。
- 分别控制情绪强度、动作幅度、语速、音量、音色和对白清晰度。低声不自动等于含混，平淡不等于嘴唇不动；按实际发音呈现自然口型，不为清晰度强制夸张张嘴。
- 附属运动跟随真实原因：转头带动头发，低头带动饰物，呼吸带动肩胸。只使用用户描述或参考图确有的元素，不随机补风、飘带、流苏或配饰；强烈动作也要符合用户要求的画面边界。
- 结尾承接该次表演留下的状态或运动，不默认微笑、恢复中性或冻结画面。若未明确要求冻结帧，“停留在某种神态”可保留自然呼吸、眨眼或尚未结束的惯性运动，但不能违背声音与动作限制。
- 输出前统一台词版本并检查发声时间与声音范围。明确的台词修正或“只说某句”优先于示例中混入的台词；无法判断的核心冲突才询问。对白时长不够时先减少可选动作、调整未锁定的时间分配，不擅自删改台词、加速慢速演法或延长指定总时长。

### 多情绪转换与对白递进

当用户要求多个情绪变化时，先为整个片段写一句可检验的情绪弧线：人物因同一事件或关系变化，从什么状态经过哪些转折，最终留下什么状态。情绪数量服从时长和剧情，不为了“多”而排列无关表情。详见[演员演绎速查表中的多情绪编排规则](references/actor-performance.md#多情绪转换与对白递进)。

- 每次转换都必须有可见或可听的触发：对方的动作、沉默、已知信息、人物意识到自己的失态，或用户指定的事件。不得用未说明的画外声音、突然出现的物件或无原因的情绪跳变推动转折。
- 将台词当作情绪弧线的一部分：每句台词应推进人物目标、关系或压力，并与说话前后的表情相衔接。不要把多句台词写成同一语气、同一表情下的平铺陈述。
- 先安排目光、表情或身体准备，再让台词落下；说完后为对方的沉默、人物的意识或动作后果留出反应时间。若一句话本身是情绪顶点，允许其先说出口，再在余波中显露反应。
- 按台词含义和用户要求分别设定每句的语速、音量、重音和停顿；相邻句须保留声音连续性。强度可以上升、降低或反转，但不能无依据地从耳语跳到嘶吼，或从崩溃瞬间变成愉快。
- 无入画的对话对象可以作为角色的稳定注视方向，但只能以用户明确或已建立的剧情意图描述其状态。不得为方便推进情绪，擅自给对方补台词、脚步、关门声或其他可听行动。

以下仅演示选择逻辑，不是情绪到标签的固定映射：

| 用户输入 | 可选择的演绎 | 不应自行附加 |
| --- | --- | --- |
| “压低声音，怕门外的人听到” | 根据压低程度选择 `<softer>` 或 `<whisper>`；有观察门口的剧情时才加入侧瞥 | 无依据的哭腔、喘气、惊恐表情 |
| “想哭但忍住，平静地说完” | 用眼睛湿润但不落泪等少量可见变化体现克制，声音保持用户要求的平静 | 自动使用 `[Chinese, crying]`、抽泣或下唇持续颤抖 |
| “跑到门口，喘着气说话” | 按台词间隙放置 `<pant>` 或 `<catches breath>`，给恢复呼吸留时间 | 将喘气直接解释为害怕，或在同一瞬间安排持续说话与吸气 |
| 只有“你真的要走吗？” | 保留询问语义，使用自然语气；等待上下文决定更具体演法 | 仅因“走”或问号就指定悲伤、哭腔或挽留动作 |

- Bind each speaking character once in `subject_definitions`, using `<Subject N> (SN)` with the same subject number throughout. Do not assign speaker identities to environment or style references. Keep the intended delivery consistent across cuts without promising identical timbre across independent clips.
- In timed `detailed_description` blocks, place language and delivery cues plus dialogue and vocal tags inside `<d>...</d>`. Keep the speaker label, facial movements, body acting, and camera instructions outside it. Preserve the user's actual dialogue and language; translate descriptive prose only as requested. Tags retain their exact spelling.
- Convert each emotional beat into a visible sequence: trigger → localized facial change → spoken or silent reaction → release or hold. Specify amplitude, duration, gaze target, and the relation to speech when useful. Word-triggered reactions must follow an actual word in the supplied dialogue; do not change dialogue merely to fit an example.
- Coordinate speech, breathing, and visible movement on one timeline. Allow enough time for the line, pauses, and reactions. Avoid simultaneous contradictory actions such as closed lips during speech, an inhale during a sustained utterance, or a smile held while its disappearance is requested. Sequential beat windows may contain naturally synchronized audio and visual actions.
- Use a small number of readable changes per beat. Match detail to framing: subtle eyelid or throat changes belong in a readable close view, while distant shots need larger visible gestures. Do not insert a close-up or cut against the user's shot plan merely to show a micro-expression.
- Silence does not require a dialogue block. Do not add speech, humming, audible breathing, or other vocalizations when the user requests a silent performance; visible breathing can be described outside `<d>`.
- These tags are user-provided writing conventions, not a verified universal H3 parser or API contract. Use them as the skill's default notation; if the target environment is known not to support them, express the same performance in plain language. Do not add compatibility disclaimers to every generated prompt.
- Include `Facial Realism` only when the user or actual workflow confirms that `MiniMax-H3-Facial-Realism-CloseUp` LoRA is loaded. Never assume it is loaded, load it automatically, or treat the phrase as a universal quality booster.

## Single-clip action and audio planning

Build one readable beat: starting state → main action or interaction → visible result. Allocate non-overlapping time windows that cover the full duration without gaps. For a continuous take, use one `[Shot 1]` block with timed sub-beats. Add further shot blocks only when cuts are requested or necessary to the user's stated shot plan.

Use micro-expression details for delicate emotional acting; use clear anticipation, contact, weight transfer, and follow-through for physical actions. Do not force restrained smiles or small movements onto energetic action. Keep the final hold only when it fits the requested ending; ongoing motion can remain ongoing when requested.

In `overall_soundscape`, describe ambience, action sounds, voice quality, and mixing priorities, referring to the speaker and dialogue timing already written in `detailed_description`. Write each full dialogue line once in its timed shot block to avoid duplicate delivery or conflicting directions. In `non_diegetic_music`, follow the requested music treatment; default to no added score when unspecified. Do not invent dialogue, lyrics, captions, or extra people. These six headings are this skill's writing format, not a claim about H3 API fields.

## Quality pass before output

任何改动后（包括只改 `summary`）旧勾选作废。重新打开最终保存稿或回读最终聊天正文，逐条重跑全部检查，未核不得勾选。

- `detailed_description` 按原文顺序逐对核时间窗，从 `00:00.000` 到完整提交末，起点小于终点，前窗终点等于后窗起点，无重叠、无空档。同步声画写进同一窗，跨窗续写动作，不重复台词。
- 六段含 `summary` 逐处对照 `subject_definitions`，主体引用须完整 `<Subject N> (SN)`，不可只写人名。重算台词、停顿和动作时长，有帧时对实图复核光向、朝向与景别。
- 核对 `summary` 与 `detailed_description` 一致：凡已为防崩改写掉的高危过程（如门缝塞物、跨门槛、全蹲、画外人敲门动作），`summary` 中同样不得残留前情表述。

Check that:

- all attached references have a defined role;
- every extraction-only composition/action source is omitted from the final H3 reference-image upload set, omitted from `subject_definitions`, and represented only by text constraints in `detailed_description`;
- frame inputs, Omni Reference assets and text-only mode remain mutually exclusive throughout all six sections;
- each subject mention matches the complete token and canonical name in the approved definitions;
- the timeline covers the approved submission duration and preserves the cut, sound bridges, silence boundaries and restart cues after trimming;
- every cut has a clear pre-cut and post-cut framing;
- when a style-only reference exists, it controls visual treatment, never source content;
- when a scene genuinely calls for delicate micro-expression acting, the selected visible changes are ordered chronologically with clear cause and outcome;
- for emotional acting, each change has a causal trigger or an explicitly established inner realization; the emotional quality, intensity, visible/aural evidence, and carryover from the previous beat agree;
- the performance uses only the expression channels the user permits, fits the framing and character situation, and ends in the requested residual state rather than a default reset;
- style-only references contribute attributes only, never content;
- visual continuity is locked across all shots;
- the prompt forbids the likely generation failures for the requested beat;
- sound and music do not contradict the user's requirements;
- speaker bindings remain consistent, and each dialogue line appears once with enough time for its delivery and pauses;
- `<d>` blocks contain only dialogue, language/delivery cues, and vocal tags; facial actions and camera directions stay outside;
- expression triggers, lip movements, breathing, and spoken words agree on the timeline, including silent-performance requirements;
- `Facial Realism` appears only when the corresponding LoRA is confirmed loaded.
- every selected vocal tag and facial action has an identifiable basis in the user's instructions or scene context; unsupported embellishments and automatic emotion-to-tag mappings are removed.
- emotional changes, accessory motion, and ending states follow the scene's causal sequence rather than a stock performance template;
- dialogue wording, delivery speed, available speaking time, and permitted sound sources agree; unresolved hard constraints are not concealed by an impossible timeline.
- for multi-emotion performance, every change has a stated trigger and causal link; dialogue, reaction windows, and the final state form one continuous emotional arc.
