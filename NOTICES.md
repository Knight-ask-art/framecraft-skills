# 许可与来源

单独复制或分发单个技能目录时，须随附仓库根目录的 [LICENSE](LICENSE)（GPLv3）与本文件 [NOTICES.md](NOTICES.md)，以保留帧造新增内容的许可与来源说明。

本项目自研代码、提示流程与文档按 GNU GPL version 3 发布，见 [LICENSE](LICENSE)。保留第三方文件中的版权与来源；不授予第三方商标、远程作品或服务的权利。

## 原创平台适配

[HappyWan 视频](skills/happywan-video/SKILL.md) 为本项目原创，适用根目录许可。见[来源与待核规格](skills/happywan-video/SOURCES.md)。

## 影视参考索引

[帧造影视参考库](skills/framecraft/references/cinema.md) 的术语与作用摘编自 [ksamwang/film-creation](https://github.com/ksamwang/film-creation/tree/02d00c04777a1fadac68eee3c8596d141ad3e1fc)，Copyright (c) 2026 Ethan，附 [MIT 许可](skills/framecraft/assets/cinema/film-creation-LICENSE.txt)。其中 52 条运镜的落地路径、结构写法与避坑条件，以及[运镜设计](skills/storyboard-director/references/camera-movement.md)中的六项运动句、直出/首尾帧/后期分流、禁叠组合与 I2V 首帧约束均参考同一上游并由帧造以中文独立重写，未复制上游故事示例。环境索引使用 [Poly Haven API](https://polyhaven.com/our-api) 元数据。剧照观察依据 Blender Foundation 的 [Tears of Steel](https://mango.blender.org/)。图片不随包提供。

## 可选的外部图库

[角色参考图库](skills/character-reference-gallery/SKILL.md) 对接 [Anhao 中文整理的角色图库](https://github.com/anhao/ai-pose-gallery-zh/tree/6d432c1c36c50c3f388bb00c2814dd6e7665ac30)，原图库作者为ギア（@giaaibusi）。检索脚本独立编写。上游目录、图片、技能原文和插件均未随包分发。使用范围与固定版本见[图库来源](skills/character-reference-gallery/SOURCES.md)。

## 随包保留的上游作品

- [图片反推](skills/image-prompt-reverse/SKILL.md)基于 [LunarXuan/image-prompt-reverse](https://github.com/LunarXuan/image-prompt-reverse)，保留其 [GPLv3 许可](skills/image-prompt-reverse/LICENSE)。2026-12-15 修改交付、验收与模块协作方式。
- [视频反推](skills/video-prompt-reverse/SKILL.md)基于 [LunarXuan/video-prompt-reverse](https://github.com/LunarXuan/video-prompt-reverse/tree/bec3e4474f95f3995ed2ec720ad9cb9d3073a812)，保留上游 Copyright (c) 2026 LunarXuan 及完整 [MIT 许可](skills/video-prompt-reverse/LICENSE)。2026-12-16 本地工程适配包括单镜 H3、分镜编排、目标平台和粗剪质检的交接、校验与测试。许可文件仅统一为 LF 换行。上游 MIT 声明不为后续新增内容或其他模块另行授予许可。

修改后的源码随包提供。上述适配日期不替代各文件已有的历史记录。

## 新增视频模块 · 2026-12-16

下列七个项目的链接分别指向采用的提交和该提交的许可原文。四个目录各自保留对应的完整 MIT 声明；同一上游用于两个模块时，两处均附全文。MIT 适用于相应上游部分，帧造新增的内容遵循根目录 GPLv3。未随包分发 FFmpeg、ffprobe、远程模型或上游网站。

### 动作编排

[技能入口](skills/action-choreography/SKILL.md) · [本目录两份 MIT 全文](skills/action-choreography/LICENSE)

- [irenerachel/fight-prompt-director](https://github.com/irenerachel/fight-prompt-director/tree/fee4387b4c53a4b282efa67e143ac9b54d964150) · [MIT](https://github.com/irenerachel/fight-prompt-director/blob/fee4387b4c53a4b282efa67e143ac9b54d964150/LICENSE) · Copyright (c) 2026 fight-prompt-director contributors
  - 参考角色动作差异、交锋因果与剪辑节奏，改编为虚构银幕动作设计，按需交给 Seedance 连续整秒稿与 H3 单片段时间线。
- [ZzzAloong/fight-scene-director](https://github.com/ZzzAloong/fight-scene-director/tree/6265df37ae701449ef672f46db65ab15c4af9fc2) · [MIT](https://github.com/ZzzAloong/fight-scene-director/blob/6265df37ae701449ef672f46db65ab15c4af9fc2/LICENSE.txt) · Copyright (c) 2026 AIZAO Aloong
  - 参考空间推进、重击前后的反应与镜头任务。将起幅与轨迹分开，标注副本用于读出屏幕位移，不混入干净首帧。

### Seedance 导演

[技能入口](skills/seedance-director/SKILL.md) · [改编范围](skills/seedance-director/SOURCES.md) · [本目录四份 MIT 全文](skills/seedance-director/LICENSE)

- [Emily2040/seedance-2.0](https://github.com/Emily2040/seedance-2.0/tree/4668457e560eee06e95d7fcfdf441c8c0bba802e) · [MIT](https://github.com/Emily2040/seedance-2.0/blob/4668457e560eee06e95d7fcfdf441c8c0bba802e/LICENSE) · Copyright (c) 2026 Iamemily2050 (@iamemily2050)
  - 将短镜与复杂方案分流，重写意外因果、切点连续、配角表演和参考分工，接收总导演锁定的条件。
- [cclank/lanshu-awesome-ai-video-kit](https://github.com/cclank/lanshu-awesome-ai-video-kit/tree/f4c1bbd09800a0002a169465d14060e3b6a88f1e) · [MIT](https://github.com/cclank/lanshu-awesome-ai-video-kit/blob/f4c1bbd09800a0002a169465d14060e3b6a88f1e/LICENSE) · Copyright (c) 2026 lanshu
  - 将分镜与十二类排障重写为时序、现象和单项修订，对接视频反推的实片证据。
- [LearnPrompt/awesome-seedance](https://github.com/LearnPrompt/awesome-seedance/tree/5b9115f8c2bcac856a3a1b24b82999cce9f1652f) · [MIT](https://github.com/LearnPrompt/awesome-seedance/blob/5b9115f8c2bcac856a3a1b24b82999cce9f1652f/LICENSE) · Copyright (c) 2026 LearnPrompt
  - 改写单页分镜转视频的两步流程，区分角色卡和分镜板的职责，时间码留在图外，新增六格样稿。
- [alchaincyf/seedance-skill](https://github.com/alchaincyf/seedance-skill/tree/a4ff7d8900c465e430d327456bdb0cb39af56330) · [MIT](https://github.com/alchaincyf/seedance-skill/blob/a4ff7d8900c465e430d327456bdb0cb39af56330/LICENSE) · Copyright (c) 2026 alchaincyf (花叔)
  - 将机位跟随和白模方法改写为空间预检，核对轨迹、遮挡与视点，不附渲染程序。

### 可灵视频

[技能入口](skills/kling-video/SKILL.md) · [本目录 MIT 全文](skills/kling-video/LICENSE)

- [cclank/lanshu-awesome-ai-video-kit](https://github.com/cclank/lanshu-awesome-ai-video-kit/tree/f4c1bbd09800a0002a169465d14060e3b6a88f1e) · [MIT](https://github.com/cclank/lanshu-awesome-ai-video-kit/blob/f4c1bbd09800a0002a169465d14060e3b6a88f1e/LICENSE) · Copyright (c) 2026 lanshu
  - 将可灵提示与情绪外化方法改编为短镜、多人声画和图生视频三条路线，按需接入人物、光影和视频反推；示例与图标本地新作。

### 粗剪质检

[技能入口](skills/video-roughcut-qc/SKILL.md) · [本目录 MIT 全文](skills/video-roughcut-qc/LICENSE)

- [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill/tree/041d3f3a8ef97c76a248ea68db72eff2271f3cf9) · [MIT](https://github.com/kajisho5/ffmpeg-skill/blob/041d3f3a8ef97c76a248ea68db72eff2271f3cf9/LICENSE) · Copyright (c) 2026 kajisho5
  - 参考拼接兼容性与响度复测流程，独立编写本地 Python 工具，只处理回片检查、清单预演和获准的新片导出，不携带或调用上游脚本。

## 方法参考

以下仅参考工作方法，不随包复制这些项目的代码、提示词、示例或媒体。固定版本见各条链接。下列五个动态索引按仓库主页登记。

**剧作与人物开发**。见[方法分工](skills/script-development/SOURCES.md)，仅借鉴写作方法，不复制剧本或模板。

- [zenstory-ai/drama-skills](https://github.com/zenstory-ai/drama-skills/tree/14bc7302948990ceb1fcde4f7ae6b7c9cee6d9fa) · [MIT](https://github.com/zenstory-ai/drama-skills/blob/14bc7302948990ceb1fcde4f7ae6b7c9cee6d9fa/LICENSE)。参考 `short-drama-develop` 与 `short-drama-write` 的创作意图、分类型冲突、可拍分场、集尾与原文排版。
- [jtydhr88/screenwriting-skills](https://github.com/jtydhr88/screenwriting-skills/tree/81110874ee98d4415f86efb8310e06b0e778e2d9) · [MIT](https://github.com/jtydhr88/screenwriting-skills/blob/81110874ee98d4415f86efb8310e06b0e778e2d9/LICENSE)。参考人物小传、场内转折、潜台词与声音区分。

**开场与虚构动作**。仅借鉴叙事、构图和节奏方法，中文规则与场景示例独立撰写。

- [zenstory-ai/drama-skills](https://github.com/zenstory-ai/drama-skills/tree/14bc7302948990ceb1fcde4f7ae6b7c9cee6d9fa) · [MIT](https://github.com/zenstory-ai/drama-skills/blob/14bc7302948990ceb1fcde4f7ae6b7c9cee6d9fa/LICENSE)。参考 `genre-and-hook-playbook.md` 的分类型开场和 `fight-craft.md` 的交锋节拍、遮挡与烈度选择。
- [CY-CHENYUE/martial-arts-director-cy](https://github.com/CY-CHENYUE/martial-arts-director-cy/tree/65c7c1dd35fcf4a01bfc1372ab506b60e2d0d26d) · [Apache-2.0](https://github.com/CY-CHENYUE/martial-arts-director-cy/blob/65c7c1dd35fcf4a01bfc1372ab506b60e2d0d26d/LICENSE)。参考 `choreography-beats.md` 与 `martial-arts-systems.md` 的起落组织与动作风格区分，不收录招式库。
- [aicontentskills/ai-video-storyboard-skill](https://github.com/aicontentskills/ai-video-storyboard-skill/tree/93f8a6d6935858bc4acd7ff3bbea2411edf88caa) · [MIT（README 声明）](https://github.com/aicontentskills/ai-video-storyboard-skill/blob/93f8a6d6935858bc4acd7ff3bbea2411edf88caa/README.md#license)。参考首镜观看任务与后续揭示的衔接。该版本无单独许可文件。
- [liangdabiao/kling-extreme-performance](https://github.com/liangdabiao/kling-extreme-performance/tree/4679720ea26178937171f54cf13eacb01e1b9e30) · [MIT](https://github.com/liangdabiao/kling-extreme-performance/blob/4679720ea26178937171f54cf13eacb01e1b9e30/LICENSE) · Copyright (c) 2026 FS Design。仅借鉴方法并独立重写：将碰撞三级配方、慢镜配额、分画风冲击色彩规则、地标战损收账与转场遮镜链吸收进 [动作编排](skills/action-choreography/SKILL.md)；将状态时间表与锁定态表现、首尾帧三窗口与同色系换装、混介质帧率分层、审美类否定正向转译及可选的 480p 样片试拍思路吸收进 [可灵视频](skills/kling-video/SKILL.md)（按需专题 `references/24-kling45-playbook.md`）；将多层微表情递进、受限含糊发音与喜剧急停吸收进 [文戏表演与微表情导演](skills/performance-and-acting/SKILL.md)；将声场抽空与连续拟音音高递进吸收进 [电影声音](skills/cinematic-sound/SKILL.md)。未复制上游提示词、案例正文、图解或媒体。
- [liangdabiao/anime-action-sakuga](https://github.com/liangdabiao/anime-action-sakuga/tree/879fad56a6358a284addf7ea4f7376fe0cd54573) · [MIT](https://github.com/liangdabiao/anime-action-sakuga/blob/879fad56a6358a284addf7ea4f7376fe0cd54573/LICENSE) · Copyright (c) 2026 FS Design (Kling Extreme Performance) · Copyright (c) 2026 Anime Action Sakuga contributors。2026-12-30 仅借鉴方法并独立重写：将四类动作长单条结构选型（四行分镜卡、阶段秒表块、管死与放手、规则驱动单元）、镜号区间一致性总账与武器/数量双锁、四类媒介动作配方（2D 作画涂抹三分法、3D 写实物理反馈替代光效、风格化 3D 叠 2D 分色冲击帧与单镜破格、真人实拍变速与末秒反转双锁）、因果回收与焦段跳切、环境伏笔三拍、收招留白及动作回片单变量改词旋钮吸收进 [可灵视频](skills/kling-video/SKILL.md)（按需专题 `references/25-kling45-action-sakuga.md`）。未复制上游提示词模板、案例正文或关键帧图片。
- [lixiaoxiao9888-create/happywan-director](https://github.com/lixiaoxiao9888-create/happywan-director/tree/52536a460d412cfd29f7d8f5f08a5503603f0dd7) · [MIT](https://github.com/lixiaoxiao9888-create/happywan-director/blob/52536a460d412cfd29f7d8f5f08a5503603f0dd7/LICENSE) · Copyright (c) 2026 漫剧老李 (lixiaoxiao9888-create)。2026-12-26 仅借鉴方法并独立重写：将多参考集中声明与去重、多镜防穿帮六条、单一方位权威与长段空间防过载吸收进 [HappyWan 视频](skills/happywan-video/SKILL.md)（`references/specs-and-modes.md`）；将通用空间防穿帮吸收进 [构图与场面调度](skills/composition-and-blocking/SKILL.md)；将摄影机视角直写动作、交锋防停手短台词、避写刀鞘双刀、亮面重击与败者空间闭环吸收进 [动作编排](skills/action-choreography/SKILL.md)；将跨景别唯一主光源不自动补面光吸收进 [光影设计](skills/lighting-design/SKILL.md)。未复制上游提示模板、固定机位配额、段末长负向清单、脚本或测试夹具；其 70 路槽位与原生声音符号线索标为待按实际接口核实。
- [lixiaoxiao9888-create/forest-laoli-h3](https://github.com/lixiaoxiao9888-create/forest-laoli-h3/tree/b7618696e8fa699585842a0aeead87c64207fdaa) · [MIT](https://github.com/lixiaoxiao9888-create/forest-laoli-h3/blob/b7618696e8fa699585842a0aeead87c64207fdaa/LICENSE) · Copyright (c) 2026 H3 Short-Drama Director contributors。2026-12-26 仅借鉴方法并独立重写：将 FL2VA 三字段与 Ref2VA 六段式路由、`<scenetrans>`/`<cutoff>`、画外声闭口三要素与门外角色不挂 `<Subject>`、全片图槽不省图、五大真机防崩（穿门融化、门窗 `partially_preserved` 防双扇门、画外敲门隔离、全蹲/窄缝死锁、依托物与手对手传递）、词根正向占位与卡死四维排查树吸收进 [MiniMax H3 单片段](skills/tudou-single-h3/SKILL.md)（按需专题 `references/h3-field-guardrails.md`）；将平光参考图三层分工按题材触发的思路吸收进 [光影设计](skills/lighting-design/SKILL.md)。未复制上游脚本、测试夹具或强制对话密度/固定氛围套路；`H3-Highspeed`、`H3-Lite` 与局部编辑档位标为待按实际接口核实。

**v0.5.1 平台方法**。仅参考模型能力边界与整理方法。中文规则和示例由帧造原创，未复制第三方提示词、外链图片、媒体或案例。索引及所收内容的许可分别归原权利人，未核实再分发授权。本包许可不授予使用索引中第三方素材的权利。

- [xianyu110/awesome-nano-banana-3-prompts](https://github.com/xianyu110/awesome-nano-banana-3-prompts) 用于 [`$nano-banana-3`](skills/nano-banana-3/SKILL.md) 的输出模式和验收分工，见[方法说明](skills/nano-banana-3/SOURCES.md)。
- [xianyu110/awesome-gpt-images-2.6](https://github.com/xianyu110/awesome-gpt-images-2.6) 用于 [Flare 与 Sunburst 选型](skills/gpt-image-26-sunburst/SOURCES.md)。
- [xianyu110/awesome-minimax-h3-prompts](https://github.com/xianyu110/awesome-minimax-h3-prompts) 用于 [H3 参考上限与动作组织](skills/tudou-single-h3/SOURCES.md)。
- [xianyu110/awesome-seedance-2.5-prompts](https://github.com/xianyu110/awesome-seedance-2.5-prompts) 与 [xianyu110/awesome-seedance-2.6-prompts](https://github.com/xianyu110/awesome-seedance-2.6-prompts) 用于 [Seedance 版本分流、参考职责与编辑方式](skills/seedance-director/SOURCES.md)。
- [woodfantasy/Seedance-ShotDesign-Skills](https://github.com/woodfantasy/Seedance-ShotDesign-Skills/tree/d21843db24bca14f222b8b1ef4bc044ea11d2a87) · [MIT-0](https://github.com/woodfantasy/Seedance-ShotDesign-Skills/blob/d21843db24bca14f222b8b1ef4bc044ea11d2a87/LICENSE)：2027-01-01 仅借鉴其针对 Seedance 2.6 的档位/槽位边界、稳定性甜区、全模态三栏绑定、精准编辑与音轨分离、双向延长、长片时间预算、官方声音分层与八类排障思路，对照火山方舟官方 2.6 教程独立重写为 [Seedance 导演](skills/seedance-director/SKILL.md) 的按需专题 `references/seedance-26-playbook.md`（见[来源与改编范围](skills/seedance-director/SOURCES.md)）。未复制上游提示词、脚本、案例正文或媒体。

- [DirectorSKILL](https://github.com/wuwangzhang1216/DirectorSKILL/tree/c65ae0d14457053efb1e354c7e7f7e120d97fad1)（Copyright (c) 2026 wangzhang-wu，[MIT](https://github.com/wuwangzhang1216/DirectorSKILL/blob/c65ae0d14457053efb1e354c7e7f7e120d97fad1/LICENSE)）：先看人物走位、受力与遮挡，再决定镜头取景和交付范围。另将其提示编译思路吸收到 [gpt-image-26-sunburst](skills/gpt-image-26-sunburst/SKILL.md)、[de-slop.md](skills/framecraft/references/de-slop.md) 与 [lighting-design](skills/lighting-design/SKILL.md)，涵盖五槽结构与实例约束、成像链路事实、定点微小瑕疵及压暗面不补光；均以中文重写，未复制上游源码、英文模板或示例。
- [superpowers](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195)（Jesse Vincent，[MIT](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/LICENSE)）：用具体反例和修订前后的复核检验工作规则，而不是只检查说明文件是否存在。
- [ARIS-Movie-Director](https://github.com/wanshuiyin/ARIS-Movie-Director/tree/fe285ef410141f616d42f57f016746c70d21c1c9)（Ruofeng Yang，[MIT](https://github.com/wanshuiyin/ARIS-Movie-Director/blob/fe285ef410141f616d42f57f016746c70d21c1c9/LICENSE)）：先固定角色与场景依据，将生成和独立复核分开。不表示随包提供多模型渲染服务。
- [smixs/visual-skills](https://github.com/smixs/visual-skills/tree/df65a20f68f46ec36314a0b77fbf446da86b1f23)（Serge Shima，[CC BY 4.0](https://github.com/smixs/visual-skills/blob/df65a20f68f46ec36314a0b77fbf446da86b1f23/LICENSE)）：[风格化美术](skills/stylized-art-direction/SKILL.md)、[平面海报与字体](skills/graphic-poster-and-typography/SKILL.md)与[角色设定与商业模板](skills/character-and-commercial-sheets/SKILL.md)参考其“四行风格基因＋拒收清单”、先定文案再构图以及设定图/海报/商业模板结构思路，以中文重新编写并按帧造规则调整，未原样复制上游源文件、英文提示词模板、脚本或媒体。其分块提示与显式约束思路另吸收到 [gpt-image-26-sunburst](skills/gpt-image-26-sunburst/SKILL.md)、[de-slop.md](skills/framecraft/references/de-slop.md) 与 [lighting-design](skills/lighting-design/SKILL.md) 的五槽结构与实例约束、成像链路事实、定点微小瑕疵及压暗面不补光方法，同样中文重写，未复制上游源码或英文模板。
- [lukaizj/prompt-gallery](https://github.com/lukaizj/prompt-gallery/tree/b3ed78f9c374c21ea9cd277eaf7b1bdb99a5c6fa)（Copyright (c) 2026 lukaizj，[MIT](https://github.com/lukaizj/prompt-gallery/blob/b3ed78f9c374c21ea9cd277eaf7b1bdb99a5c6fa/LICENSE)）：2026-12-30 仅借鉴其 32 种画风图鉴分类维度、材质反差构型与图生视频保媒介思路，独立重写为 [风格化美术](skills/stylized-art-direction/SKILL.md) 的按需专题 `references/art-style-atlas.md`（见[来源与改编范围](skills/stylized-art-direction/SOURCES.md)）。未复制上游收集的 27,036 条提示词数据、故事示例、预览图片或成人/性感写真分类。
- [服化道造型师](skills/costume-design/SKILL.md)（[来源与改编范围](skills/costume-design/SOURCES.md)）参考下列五处开源项目的方法与结构思路，以中文按帧造自然语言规范重新编写与调整（九项清单、部件核对格式等由所列上游改编；未整份复制上游源文件，未复制英文／日文成品提示模板、标签库、脚本或图片素材，也不含任何非商用或 AGPL 仓库内容）：[Miint-Sunny/nai5-prompting](https://github.com/Miint-Sunny/nai5-prompting/tree/a5f3df8eaafe0f4563f64d6165e34c9aa112abb7)（GPL-3.0-only，八工具箱、六层上身架构、九项清单、部件核对格式与版型校准）、[jijiutong/ai-visual-director](https://github.com/jijiutong/ai-visual-director/tree/b47f664ca00c50539c5365109e9360f82170972d)（MIT，服装弧光、轮廓与面料动态）、[dlazy-ai/ecommerce-skills](https://github.com/dlazy-ai/ecommerce-skills/tree/1425a534f0fba7a880de9fc2e27ea9a233f16467)（MIT，缝制交接、纱线起绒与掠射受光）、[tandpfun/wardrobe](https://github.com/tandpfun/wardrobe/tree/75352bb1bb930642246e997b2f0204eb20a13699)（MIT，门襟闭合铁律 Closure Fidelity）、[hongye007/open-pose-costume-skill](https://github.com/hongye007/open-pose-costume-skill/tree/5004fbdb42487cdfe95351b6a41ee11938b33a23)（MIT，身份＋姿势＋服饰三图解耦）。中国历代冠服与甲胄形制基于公开历史与文物常识独立编写。
- [场景美术与置景设计](skills/set-and-environment-design/SKILL.md)（[来源与改编范围](skills/set-and-environment-design/SOURCES.md)）参考下列三处开源项目的方法与结构思路，以中文按帧造规则重新编写与调整（剧本因果先行、场景主图与空间核对图分工、四步置景、同空间多机位守恒、跨场道具状态与材质老化等由所列上游改编；未整份复制上游源文件，未复制英文成品提示词模板、标签关键词表、脚本或媒体素材，也不含任何非商用或 AGPL 仓库内容）：[62656456/ai-film-skills](https://github.com/62656456/ai-film-skills/tree/5fda5740853969c3dcb690b5b386dd1acc4c5f02)（[Apache-2.0](https://github.com/62656456/ai-film-skills/blob/5fda5740853969c3dcb690b5b386dd1acc4c5f02/LICENSE)，原始 LICENSE 为标准 Apache License 2.0 全文，未含单独 Copyright 行；仓库属主 62656456。剧本/叙事因果、场景主图与空间核对图、同空间反打与道具跨场状态）、[apekshik/anyscene](https://github.com/apekshik/anyscene/tree/88c1daf0b47b122359c357eb502cfc1b960609a5)（Copyright (c) 2026 Apekshik Panigrahi，[MIT](https://github.com/apekshik/anyscene/blob/88c1daf0b47b122359c357eb502cfc1b960609a5/LICENSE)，建筑外壳与功能家具到大到小置景、落点悬浮检查、污渍做旧与湿度控制）、[jijiutong/ai-visual-director](https://github.com/jijiutong/ai-visual-director/tree/b47f664ca00c50539c5365109e9360f82170972d)（Copyright (c) 2026 AI Visual Director Contributors，[MIT](https://github.com/jijiutong/ai-visual-director/blob/b47f664ca00c50539c5365109e9360f82170972d/LICENSE)，材质表面物理老化与时代建筑器物锚点）。四步置景中文操作规则、前中后景分层、现代/自然/工业科幻/奇幻结构锚点与历代生活锚点为独立编写。
- [构图与场面调度](skills/composition-and-blocking/SKILL.md)（[来源与改编范围](skills/composition-and-blocking/SOURCES.md)）参考下列两处 MIT 开源项目的方法与结构思路，以中文按帧造规则重新编写与调整（走位先于构图、人际四区、权力几何、单镜选型与多镜强度曲线、诊断序等由所列上游改编；未整份复制上游源文件，未复制英文成品提示词模板、代码脚本或图片素材，也不含任何非商用或 AGPL 仓库内容）：[wuwangzhang1216/DirectorSKILL](https://github.com/wuwangzhang1216/DirectorSKILL/tree/c65ae0d14457053efb1e354c7e7f7e120d97fad1)（Copyright (c) 2026 wangzhang-wu，[MIT](https://github.com/wuwangzhang1216/DirectorSKILL/blob/c65ae0d14457053efb1e354c7e7f7e120d97fad1/LICENSE)，走位先于构图、人际距离四区与权力几何、轴线与景别衔接）、[TimTsung/cinematic-composition-skill](https://github.com/TimTsung/cinematic-composition-skill/tree/b80f6e25f8ea32f153a10981ca782045137122df)（Copyright (c) 2026 TimTsung，[MIT](https://github.com/TimTsung/cinematic-composition-skill/blob/b80f6e25f8ea32f153a10981ca782045137122df/LICENSE)，单镜主构图与技法上限、视觉强度曲线与固定诊断顺序）。反常构图意图保护、横竖屏改画幅重构与遮挡支撑检查为独立编写。
- [文戏表演与微表情导演](skills/performance-and-acting/SKILL.md)（[来源与改编范围](skills/performance-and-acting/SOURCES.md)）参考下列两处 MIT 开源项目的方法与结构思路，以中文按帧造规则独立重写与调整（由内而外表演因果链、面部解剖微动作与强度控制、视线与听者反应、停顿呼吸与情绪递进等由所列上游改编；未整份复制上游源文件，未复制英文成品提示词模板、编号标签体系、脚本、配置文件或图片视频素材，也不含任何非商用或 AGPL 仓库内容）：[zhouwei713/facial-expression-prompting](https://github.com/zhouwei713/facial-expression-prompting/tree/a3236cc9b8972ce3dab998c438bfbb51542a411b)（Copyright (c) 2026 zhouwei713，[MIT](https://github.com/zhouwei713/facial-expression-prompting/blob/a3236cc9b8972ce3dab998c438bfbb51542a411b/LICENSE)，由内而外表演因果链、面部解剖微动作、静态情绪瞬间与崩坏纠偏方向）、[jijiutong/ai-visual-director](https://github.com/jijiutong/ai-visual-director/tree/b47f664ca00c50539c5365109e9360f82170972d)（Copyright (c) 2026 AI Visual Director Contributors，[MIT](https://github.com/jijiutong/ai-visual-director/blob/b47f664ca00c50539c5365109e9360f82170972d/LICENSE)，视线设计、听者反应、停顿呼吸节奏、手部肩颈与情绪曲线）。静态单帧截取、视频单镜表演弧线、首帧接续防护与协作分工为独立编写。

人物方法参考 Foyege 教程，由本项目独立整理。各模块所列教育资料属于方法来源，并未随包再分发课程、照片或原视频。

## 三件套升级 · v0.2.0

### 资产圣经

[技能入口](skills/asset-bible/SKILL.md) · [本目录 MIT 全文](skills/asset-bible/LICENSE)

- [EVZheng-Lab/ad-asset-bible · SKILL.md](https://github.com/EVZheng-Lab/ad-asset-bible/blob/8ed3496c880b9a3d51a859352c14e87d8952623a/SKILL.md) · [MIT](https://github.com/EVZheng-Lab/ad-asset-bible/blob/8ed3496c880b9a3d51a859352c14e87d8952623a/LICENSE) · Copyright (c) 2026 EV
  - 改编独立场景、角色服装、跨场道具／特效与表演的资产盘点方法。帧造自编双向隔离、三视图、试镜和虚构例子；未纳入外部表演引文、媒体或素材模板。

### 电影声音

[技能入口](skills/cinematic-sound/SKILL.md) · [本地改编范围](skills/cinematic-sound/SOURCES.md) · [本目录三份许可全文](skills/cinematic-sound/LICENSE)

- [bitwize-music-studio/claude-ai-music-skills](https://github.com/bitwize-music-studio/claude-ai-music-skills/tree/f43666fb5885981e3a6bda3f40c59d3295124cea) · [CC0 1.0 Universal](https://github.com/bitwize-music-studio/claude-ai-music-skills/blob/f43666fb5885981e3a6bda3f40c59d3295124cea/LICENSE)
  - 将分轨区分、串音复核与局部回退改写为对白、配乐、环境音和拟音的听审过程。没有拷入配方库、艺人资料或媒体。
- [elevenlabs/skills](https://github.com/elevenlabs/skills/tree/0b96c4747da23706eb3dcd1a305f3424417d3c10) · [MIT](https://github.com/elevenlabs/skills/blob/0b96c4747da23706eb3dcd1a305f3424417d3c10/LICENSE) · Copyright (c) 2024 ElevenLabs
  - 改编配乐分段、声效时长及单发／循环的文字委托，不附服务集成、模型、账号或录音许可。
- [wuwangzhang1216/DirectorSKILL](https://github.com/wuwangzhang1216/DirectorSKILL/tree/c65ae0d14457053efb1e354c7e7f7e120d97fad1) · [MIT](https://github.com/wuwangzhang1216/DirectorSKILL/blob/c65ae0d14457053efb1e354c7e7f7e120d97fad1/LICENSE) · Copyright (c) 2026 wangzhang-wu
  - 将连续环境底、听点、声音提前或延后以及可用素材余量改写为本地声音设计核对。未搬用固定响度、模板或剥离原声的默认做法。

### 色卡与粗剪协作

- [kajisho5/color-grading-skill](https://github.com/kajisho5/color-grading-skill/tree/07e40a42ea7ae62d25174fd83cbd732a4f40ff5a) · [MIT](https://github.com/kajisho5/color-grading-skill/blob/07e40a42ea7ae62d25174fd83cbd732a4f40ff5a/LICENSE) · Copyright (c) 2026 kajisho5
  - 参考 `docs/ffmpeg-skill.md` 里变换与标记分离、LUT 插值和成片复测。色卡采样算法、LUT 校验、粗剪命令和测试自研，未引入上游 LUT、示范成片、FFmpeg 二进制或额外 Python 依赖。分别在[视觉风格库](skills/visual-style-library/LICENSE)和[粗剪质检](skills/video-roughcut-qc/LICENSE)保留适用许可；旧粗剪的同作者 MIT 声明文本同时适用于此处引用部分。

本次额外核对了 O-Side Media、Sogni-AI、Terry Jia 和 Yuanzhen Pictures 的指定仓库；没有将这些项目的文件、撤回内容或媒体并入此版本。上游 SPDX 标签或根许可不等于单独引用、原录音、图片或第三方素材的可用许可。

### Seedance 表演与对白专项

参考 Foyege 弗曳哥的[原视频](https://www.bilibili.com/video/BV1jLug6LEgp/)，方法用自己的文字转述，示例为本项目另写。
[Seedance 导演来源说明](skills/seedance-director/SOURCES.md)分列原片节点与作者后续课程；不随包再分发视频、字幕、录音或画面，也不把来源声明为开源代码或平台规格。

### 同一场景换机位

参考老唐[《全能版场景 Skill》3.1 原文预览](https://pan.quark.cn/s/3f6d9ff9c3ee#/share/richtext/c44296f0915b44ae9d8cadd8d8dcafd4)（文件内标 2026-11-19）。取其画风与细节跨视点一致、按实际站位重新推导的思路；帧造自行写成小型参考和不同案例。未复制或再分发对方的 Skill 文件、图像、模板、程序或付费素材；可见预览不等于开放授权。

### 分镜导演

[来源说明](skills/storyboard-director/SOURCES.md)列明查阅的三个固定 MIT 仓库版本。仅参考工作流方法；不再分发上游文本、代码、图像或其他素材。银幕动作范例另写。

### 动态画面与视效状态

[动态画面与视效状态](skills/framecraft/references/dynamic-look-and-effects.md)为独立编写的通用创作与返片核对方法；由用户提供的 2026 年 7—11 月中文影视提示词示例预览启发（涵盖风雨、动作与镜头、风格化 CG、幻想特效及双主体场景）。未核实该批示例的开放分发许可，未将其原文、截图、角色设计、平台个性化参数或网盘入口随包再分发。新增文字及原创检查例按本项目根目录许可；不声称第三方示例为开源素材或此处经过生成实测。

### 创作决策、机位辨析、空间预演与返修归属

2026-12-30 对照以下上游方法；新增示例与文字为帧造独立创作、按本项目 GPLv3 发布，不复制或再分发上游原文、模板、代码、图像、影音、网站或生成服务；不声称这些上游工作流已经在帧造实片验证。上游许可仍适用于各自作品：

- [smixs/visual-skills](https://github.com/smixs/visual-skills/tree/df65a20f68f46ec36314a0b77fbf446da86b1f23) · Serge Shima（Copyright 2026，[NOTICE](https://github.com/smixs/visual-skills/blob/df65a20f68f46ec36314a0b77fbf446da86b1f23/NOTICE)）· [CC BY 4.0](https://github.com/smixs/visual-skills/blob/df65a20f68f46ec36314a0b77fbf446da86b1f23/LICENSE)：参考导演目标可见化、正反对照、视觉探索与参考分解的方法，写入[观众信息](skills/framecraft/references/viewer-information.md)、[风格选择](skills/visual-style-library/references/selection.md)。
- [AustinZ21/cinematic-skills](https://github.com/AustinZ21/cinematic-skills/tree/0e5b3fe575740cd022d9ffdec7b7568684c885a5) · [MIT](https://github.com/AustinZ21/cinematic-skills/blob/0e5b3fe575740cd022d9ffdec7b7568684c885a5/LICENSE)：参考易混运镜的区分与实片证据核对；见[分镜导演方法来源](skills/storyboard-director/SOURCES.md)。
- [62656456/ai-film-skills](https://github.com/62656456/ai-film-skills/tree/5fda5740853969c3dcb690b5b386dd1acc4c5f02) · [Apache-2.0](https://github.com/62656456/ai-film-skills/blob/5fda5740853969c3dcb690b5b386dd1acc4c5f02/LICENSE)：参考可选空间预演和时间轴对照的核验边界；见[构图与调度来源](skills/composition-and-blocking/SOURCES.md)。
- [sb-dev/video-production-skills](https://github.com/sb-dev/video-production-skills/tree/5e82bb9a188d3cfc83cae0979cc39737011411b9) · [Apache-2.0](https://github.com/sb-dev/video-production-skills/blob/5e82bb9a188d3cfc83cae0979cc39737011411b9/LICENSE)：参考将故障定位到负责环节、区分创作评价和技术检查；见[快修归属](skills/framecraft/references/creative-repair-and-budget.md#先定位返修归属)。

## Agent GenOps 方法参考

- [lepetitprince716-prog/agent-genops](https://github.com/lepetitprince716-prog/agent-genops/tree/87e274765b5797465d80f03706e54e1138e438fe) · [Apache-2.0](https://github.com/lepetitprince716-prog/agent-genops/blob/87e274765b5797465d80f03706e54e1138e438fe/LICENSE)，其 [visual-2afc-eye](https://github.com/lepetitprince716-prog/agent-genops/tree/87e274765b5797465d80f03706e54e1138e438fe/prompt-qa/visual-2afc-eye) 使用 [MIT](https://github.com/lepetitprince716-prog/agent-genops/blob/87e274765b5797465d80f03706e54e1138e438fe/prompt-qa/visual-2afc-eye/LICENSE)。借鉴工作流执行前核验、结构化后续动作、受控实测及匿名比较方法；帧造独立编写中文文档、离线工具和记录示例，不复制、不依赖或运行上游源码，不移植其模型实测结论。
