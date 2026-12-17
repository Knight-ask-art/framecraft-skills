# Target-model adapters

These profiles are compilation guidance, not permanent API truth. Before emitting executable API parameters, verify the selected model version against its current official documentation. Keep prompt text separate from request parameters. `supports_negative_prompt` describes this bundle’s output convention, not a guarantee about the platform.

## Choosing T2V vs I2V vs FLF2V

- **T2V (`--mode t2v`)**: Full scene description — subject anchors, wardrobe, environment, lighting, palette, shot progression, camera motion, and audio.
- **I2V (`--mode i2v`)**: Assume the opening reference frame already locks subject appearance, wardrobe, and static scenery. Spend the prompt budget on **motion, trajectory, expression change, camera choreography, lighting shift, and audio**.
- **FLF2V (`--mode flf2v`)**: Describe the **transition trajectory, intermediate beats, camera path, and pacing** connecting the opening frame cleanly to the ending frame.

## 先分配动作，再选平台

单镜默认上限：**1 个主体核心动作 + 1 个镜头运动 + 1 个环境附属运动**。可以全静，不能为了填槽另加风、眨眼或运镜。这是可调整的导演预算，不是厂商上限，也不是按动词计数。每条运动都要能说明**起态 → 可见路径/因果 → 终态**；终态可仍在运动。先锁说话人、原文、禁音项、切点和画幅，再删可选变化。明确要求复杂调度时按触发点错峰，仍放不下就征求拆镜或延长，不暗改源时间。

例：女店主把钥匙推还给客人。钥匙从自己指下沿桌面滑至对方手边；相机从双人中景向前推到两手同框；门帘由被推开到自然垂下（仅现场有此动作时）。不要再让客人起身、相机环绕、灯同时变色。原片只看见递交前一刻？只写可见事实，不补“钥匙已交到手里”。

**多参考防串人**：按“人物 → 唯一身份依据 → 画面位置与可见区别 → 当前动作/声音”对应。左边递、右边等，不把同一张脸、衣服、视线或口型复制给两人。同一人的多角度合并核对；多人同照不要当作一人多视角。构图或节奏样例只提几何或节拍，风格只控制影调。用户刻意让双胞胎同步时不强行改造。素材角色冲突，先停下核实，而不是凭文件顺序认人。

| 有据可查的入口（不是通用参数表） | 尾段、多人和时长的处置建议（非实测效果） |
|---|---|
| [MiniMax-H3 基础版 V2](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)：4–15 整秒；文生需指定画幅。首/尾帧随图自适应，不能混入多模态参考；参考模式最多 9 图。Max 变体起点不同。 | 开头先交代屏位和声音归属，切回时核对发声人、手势接触和余音。身份卡与动作首帧冲突时选一路，不叠加。 |
| [火山方舟 Seedance](https://docs.volcengine.com/docs/ark/video-generation-tutorial?lang=zh)：2.0 输出 4–15 秒，2.5 常规生成 4–30 秒；编辑任务另有约束。2.0 / 2.5 / 2.5-flash 全模态参考图上限分别为 9 / 30 / 10。不直接上传含真人人脸的参考图或视频。非即梦客户端全端保证。 | 动作视频只借速度曲线，人物身份另定。越过遮挡后检查衣物和人数；后半段走样先移除次要运动或从稳定接点拆分，不预设统一衰减秒数。 |
| [快手可灵 Video 3.0 发布说明](https://ir.kuaishou.com/node/11216/pdf)：最长 15 秒，支持多镜、图或视频参考；不据此推断其他版本的最短时长、素材个数或参数。 | 以人物各自的外形和道具为锚，切后核对左右、目光和发声顺序。尾镜串人先退回单个关系动作，再决定是否分镜。 |
| [Gemini API Veo 3.1](https://ai.google.dev/gemini-api/docs/veo)：4 / 6 / 8 秒，16:9 或 9:16；参考图（最多 3 张）、延展、1080p 或 4K 要用 8 秒。具体变体另查。 | 同一主体多视角先核对是否一致，不把图数理解成可独立控制的人数。长段按动作接点规划，逐段看接点两侧视线和环境声，不能只看首帧。 |

这是离线写作与复核指南，未调用平台。任务入口、版本、画幅、素材资格不明时，保留创作意图并列出待核条件，不发可执行参数。回片按起幅、关键接触、落幅对照；角色未入画不是换脸证据。只改失败的那一项。

## Generic

- Produce semantically aligned natural-language Chinese and English positive prompts plus a time-coded shot list.
- Put durable subject and scene anchors before shot-specific actions in `t2v`; lead directly with dynamics in `i2v`/`flf2v`.
- Express each shot as opening state, action path, camera path, ending state, and transition.
- Include matching Chinese and English negative prompts when the target tool supports a dedicated negative input and specific failure risks require exclusion.

## Seedance (即梦)

- **Native language**: Chinese or English (Chinese works natively for domestic Seedance / Jimeng workflows).
- **Prompt style**: Clear chronological shot beats with explicit shot size, camera movement, motion speed, subject action, lighting/color atmosphere, and native audio cues.
- **Multimodal references**: When the user explicitly plans to attach reference images or clips in Seedance 2.0/2.5, bind asset roles cleanly (e.g., `@图片1` for subject/first frame, `@视频1` for motion rhythm) and keep standalone text prompts usable when no assets are attached.
- **Negative constraints (`supports_negative_prompt: false`)**: Fold critical stability guards directly into positive visible phrasing (e.g., “人物面部与服装全程保持一致，画面无字幕与水印，镜头平稳不突兀缩放”) rather than relying on a separate negative box.

## 海螺 H3 · 单镜离线交接

一般对话只给一份成品。已有反推材料时，交给 `tudou-single-h3`：角色与位置 → 六段第一、三段；时长、画幅和意图 → 第二段；首尾事实、动作、机位、表演和对白 → 第四段；现场声与配乐分列第五、六段。证据、推断和改编要求分开；没有授权台词就不把 `speech_function` 变成对白。指定多镜、换人、非中文、重叠对白、多参考或不符合基础版时长的需求，走人工编排或先确认限制，不默认改用通用 `minimax`。

### 自动化入口（可选）

在已有[反推记录](analysis-contract.md)中补 `target_prompts.h3`，不用让普通用户填 JSON。下面是创作示例，台词是作者指定的，不是反推听写：

```json
{
  "subjects": [
    {"role": "character", "description": "画面右侧穿深蓝雨衣的行人"},
    {"role": "character", "description": "画面左侧戴帽的摊主，等候回应"}
  ],
  "dialogue": [
    {"speaker": 1, "start": 0.5, "end": 1.75, "text": "[Chinese] <softer> 还没走？"}
  ],
  "soundscape": "雨声压低，让出人声",
  "music": "不加配乐"
}
```

- 一条完整连续镜头，从 0 到素材总长；不替用户剪片、凑整或删镜。T2V 严格按源宽高匹配基础版 `ratio`：21:9、16:9、4:3、1:1、3:4、9:16。2520×1080 等精确 7:3 在正文、计划和回执中写成 21:9；不把 2101×900 等近似值凑到 21:9。I2V/FLF2V 以首帧/首尾帧为准，计划中的 `aspect_ratio` 只是来源记录。
- `subjects` 第一位明确指定为主动作承担者；用文字定义人物 `character`、物件 `object` 或场景 `scene`。主体序号与证据 ID 无关。第 N 个主体发声时才绑定 `<Subject N> (SN)`；`speaker` 是从 1 开始的主体序号。每句原文及获准声线标记只放一次，单行，时间以片内秒计，最多三位小数，顺序不重叠。无对白显式给 `[]`。声景与配乐须分别确认，不自动拆解混合音轨。
- 景别、角度、构图、动作、轨迹、运镜、起幅、落幅各写中文描述，招牌和台词保留原文。固定镜头也如实写。起止可用同镜证据 ID（如 `E01`、`E02`，职责分别为 `opening`、`ending`），此时检查 `caption_zh`。脚本仅检查是否含汉字及常见占位，不代替人工审读。I2V 必须明指首帧 ID，FLF2V 两端都要明指。纯构图图不作为首尾帧。`visual_evidence` 是本地证据，不是上传清单。
- **本镜不能变的事实**放 `shots[0].continuity_anchors`，如“雨伞始终由左侧摊主持握”。它和全局 `global.continuity_invariants` 都是可省略的单行文字列表；按全局、本镜顺序合入第四段，去掉首尾空白后相同的锚点只写一次。相互矛盾时先人工核对，不以其中一项覆盖另一项。这是拍摄要求，不是成片验证。
- 连续性锚点可直接写 `左侧牌面“L1  /20”务必看得清`、`左侧边缘留 1 /3 空白`。常见牌面编号和留白分数按原文交接，不压缩内部空格、不改引号。只在这两类锚点栏区分数字分隔符，不从附件名推断画面文字；遇到混写的文件引用或其他不明斜杠，先核对原文与素材用途。
- **纯文生复刻要交代谁在谁前面。** 同样是“蓝色方块从左滑到右”，从黑色立柱前滑过和被立柱挡住不是一回事。核对中途画面后，已有的 `global.foreground_midground_background` 如“前景黑色立柱，中景蓝色方块，背景白墙”可原样进入第四段。它只写空间顺序；何时消失、从哪侧露出，仍按实际观察写进动作轨迹。
- 仅限固定机位、单镜 `recreate`（默认）的 T2V。两三处景层各指一个已定义的中文短称，主动作主体还要在本镜事实中同名出现。不从编号、近似名或左右站位推断。已有手写中文稿、连续性锁、负向约束、换景提示、证据中层序存疑或除单独焦距外的待核项时，不自动补写。只识别常见表述，“挡板”等名称也可能触发保守省略；请核对原片与最终稿。图生模式不加这句。
- **复刻时分清哪一层在焦内。** 核对起幅、中段和落幅后，在 `shots[0].depth_of_field` 记录稳定的可见关系，如“前景清晰，后景略虚但可辨”或“画左在焦内，画右轻微虚化”。单镜 `recreate`（默认）在三种模式的第四段保留这类观察，不按角色序号猜焦点，也不带入推测焦距。
- 自动交接只认两处不带名称的短描述：前／中／后景之间或画面左右，一处清楚、一处虚。点名人物或道具、只写“浅景深”、重度模糊、动态换焦、景深待核，或已有焦点与保字要求时，不另补句。脚本只识别常见说法，不检查像素或排除所有语义冲突。另核原字、屏位、参考帧和实际清晰度；未带入的必要要求由编排者对照原片写入最终稿。
- **声音以确认过的 H3 交接为准**。`soundscape`、`music` 只写状态（如“待确认”“原片配乐：未确认”“录音暂未确认”）会停下，不覆盖已有输出；明确静音可写“全程静音”“无配乐”和 `dialogue: []`。不把 `sound_and_music` 或 `speech_function` 拆成目标声轨。实际曲名《待确认》和 `dialogue[].text` 的逐字台词不删改。
- **静音或无对白的版本不交定时台词。** 当 `soundscape` 明写“音轨：全片静音”“全片没有对白”“全程静音，禁止任何声音”或“无对白，只留环境声”，`dialogue` 却还有台词，脚本在导出前暂停。先确认这一版要保留禁声要求还是保留台词，不替用户删词或解除限制。
- 复句按常用并列和陈述标点分开，连续感叹号算一个分隔。每句都要能识别为完整的目标混音指令，且至少一句明确禁声或禁对白。“禁止任何配乐”“环境声全程静音”本身不禁人声。脚本只识别常见中文声明；问句、引文、分段静音、“除了对白”等例外和其他自由描述不据此拦截，仍须人工核对声音范围和配乐。
- **首尾帧用干净的 ID**。ID 本身不要带外层引号或首尾空白，避免把起落幅和同名的仅构图证据混用；画面内招牌等文字的引号不变。图生模式须按计划和回执里指定的实际首尾文件、时间与哈希核对角色，不按图库头尾取图。
- 运行 `python scripts/compile_prompt.py SPEC.json --target h3 --mode t2v --output-dir OUT`。失败：按错误补齐，旧输出不得当作本次成功。通过：复核 `prompt_native.txt` 六段、首尾、分工、口型和时间窗；确认没有把私密细节、舞台指示或字面对白写错位置，才只复制该文件。双语稿和证据留作核对；不把整包、路径、原片或自动生成的参数交给平台。`--target h3` 不接受 `execution_parameters.h3` 或未检查的原文覆盖。真人身份、语速、素材真实内容和自由描述中的语义矛盾仍需人工核对。
- 本地检查：`python scripts/test_video_prompt_reverse.py H3HandoffTests`，含中文、逐字双人演法、首尾、两镜阻断和通用海螺对照。六个标题、`<Subject N> (SN)` 与 `<d>…</d>` 是本项目写法，不保证目标解析器识别。

## MiniMax Hailuo (通用海螺 `--target minimax`，非 H3)

- **Native language**: English or Chinese.
- **Prompt style**: Lead with clear subject motion and explicit, grounded camera-movement cues (push in, pull out, pan left/right, tilt up/down, truck left/right, orbit, static shot). Budget one camera path per shot by default. Do not add a move to a locked camera.
- **I2V discipline**: When using an input first frame, omit static appearance repetition and describe how the subject, clothing, camera, and lighting evolve from the initial state.
- **Negative constraints (`supports_negative_prompt: false`)**: Express stability, anatomy, and lighting consistency as positive visible outcomes.

## Google Veo

- **Native language**: English (paired with aligned Chinese bundle).
- **Prompt style**: Natural chronological prose matching the source visual medium and style, with explicit subject, action, context, camera language, temporal progression, and first-class audio cues (**Dialogue**, **SFX**, and **Ambience** when observable).
- **Unit sizing**: Prefer coherent ~8-second units per generation. For longer reference videos, split on shot or narrative boundaries and plan extensions or editorial assembly.
- **Conditioning & negatives (`supports_negative_prompt: false`)**: Recommend first/last-frame or reference-image conditioning when visual continuity matters; fold key avoidance rules into positive visible descriptions.
- Reference: https://ai.google.dev/gemini-api/docs/veo

## Kling (可灵 AI)

- **Native language**: Chinese (paired with aligned English bundle).
- **Prompt style**: Use explicit multi-shot storyboard blocks when the selected Kling version supports multi-shot generation. Include duration, shot size, perspective, narrative function, subject motion, and camera movement per shot.
- **Continuity & audio**: Keep subject/element references consistent; prefer reference assets for identity and environment lock. State dialogue order, language, delivery, and ambient sound clearly for audio-capable variants.
- **Negative constraints (`supports_negative_prompt: true`)**: Provide concise, failure-grounded negative prompts alongside the positive prompt. Do not emit camera-control JSON until the exact Kling endpoint and version are verified.
- Reference: https://ir.kuaishou.com/node/11216/pdf

## Wan (通义万相)

- **Native language**: English (or Chinese for Wan workflows; keep compact English native prompt ≤100 words when following official Wan2.2 prompt-extension style).
- **Prompt style**: Lead with dynamic content — subject action sequence, motion direction, expression change, and camera movement. In `i2v`/`flf2v`, do not waste prompt budget repeating static details fixed by the input image.
- **Reproducibility & negatives (`supports_negative_prompt: true`)**: Record task (`t2v`, `i2v`, `flf2v`/`ti2v`), checkpoint, resolution, frame count, sampler, steps, guidance scale, base seed, and prompt-extension setting; include targeted negative prompts.
- References:
  - https://github.com/Wan-Video/Wan2.2/blob/main/wan/utils/system_prompt.py
  - https://github.com/Wan-Video/Wan2.2/blob/main/generate.py

## OpenAI Sora

- **Native language**: English (paired with aligned Chinese bundle).
- **Prompt style**: Chronological prose matching the source medium (emphasizing physical continuity and material fidelity for live-action, or preserving the native visual language for 2D animation, stop-motion, and stylized media), with fluid temporal progression, camera choreography, lighting, pacing, and audio intent.
- **Negative constraints (`supports_negative_prompt: false`)**: Convert key failure guards into positive physical/visual descriptions. Always verify active model/interface availability before emitting executable API calls.

## Shared negative constraint groups (when supported or requested)

For models with `supports_negative_prompt: true` (or when the user explicitly requests negative prompts), tailor constraints strictly to observed failure risks across both Chinese and English:

- **identity**: face drift, age drift, hairstyle drift, inconsistent body proportions;
- **anatomy**: extra fingers or limbs, fused hands, broken joints, malformed facial features;
- **wardrobe_props**: color or texture changes, disappearing accessories, duplicated props;
- **environment**: background flicker, moving architecture, inconsistent shadows or reflections;
- **motion_physics**: teleportation, sliding feet, discontinuous trajectories, impossible contact, object penetration;
- **camera_editing**: accidental zoom, horizon roll, focus pumping, unmotivated cuts, reversed screen direction;
- **rendering**: temporal shimmer, texture boiling, ghosting, compression artifacts, subtitles, logos, watermarks.
