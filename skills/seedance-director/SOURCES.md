# 来源与改编范围

2026-12-16，帧造按下列版本改编了部分提示编排方法，并重写中文流程和示例。四份版权声明与 MIT 许可全文按以下顺序保留在本目录的 [LICENSE](LICENSE)。它们适用于各自的上游部分，项目新增内容遵循帧造的 GPLv3 许可。未引入上游程序、第三方样片、人物素材、商标授权或服务账号；不把上游经验当作官方规格。

## 1. Emily2040/seedance-2.0

[4668457e560eee06e95d7fcfdf441c8c0bba802e](https://github.com/Emily2040/seedance-2.0/tree/4668457e560eee06e95d7fcfdf441c8c0bba802e) · Copyright (c) 2026 Iamemily2050 (@iamemily2050) · MIT

- `skills/seedance-prompt-short/SKILL.md`、`references/direct-for-the-model.md`、`references/failure-atlas.md`：短稿优先保留剧情动机、物理原因、画内落点与切点状态。附属动作改为按情境可选。
- `references/reference-transfer-contract.md`、`references/dense-storyboard-mode.md`、`references/retake-protocol.md`：参考职责、单镜与多镜分流、一次一项返工。40–110 词是本地编辑建议。

## 2. cclank/lanshu-awesome-ai-video-kit

[f4c1bbd09800a0002a169465d14060e3b6a88f1e](https://github.com/cclank/lanshu-awesome-ai-video-kit/tree/f4c1bbd09800a0002a169465d14060e3b6a88f1e) · Copyright (c) 2026 lanshu · MIT

- `skills/seedance-storyboard/SKILL.md`、`skills/seedance-debugger/SKILL.md`：镜头内的动作、空间和声音；十二类故障改写为可观察症状、取证边界、单项改动和失败判据。不套用固定删帧数或同音替字。

## 3. LearnPrompt/awesome-seedance

[5b9115f8c2bcac856a3a1b24b82999cce9f1652f](https://github.com/LearnPrompt/awesome-seedance/tree/5b9115f8c2bcac856a3a1b24b82999cce9f1652f) · Copyright (c) 2026 LearnPrompt · MIT

- `agents/skills/seedance-storyboard-grid-to-video/SKILL.md`、`docs/templates/zh/storyboard-grid-to-video.md`：单页分镜到视频的两步设计，角色卡与分镜板分工。本地六格方案把编号、时长和排版说明全部留在板外。

## 4. alchaincyf/seedance-skill

[a4ff7d8900c465e430d327456bdb0cb39af56330](https://github.com/alchaincyf/seedance-skill/tree/a4ff7d8900c465e430d327456bdb0cb39af56330) · Copyright (c) 2026 alchaincyf (花叔) · MIT

- `references/camera-rig.md`、`references/whitemodel.md`、`references/scene-spec.md`、`references/prompt-spec.md`：把空间和机位路径与外观分开，按画面证据核对机位、朝向与遮挡。不提供白模引擎或远程渲染。

## 另附：表演与对白方法参考

[专项表演与对白](references/acting-and-dialogue.md)转述教程方法，练习另写。未引进原片、完整字幕、音画或原案例素材；这不是新增 MIT 代码上游或官方模型规格。


- [用户指定哔哩哔哩教程](https://www.bilibili.com/video/BV1jLug6LEgp/)：Foyege 弗曳哥，标题为《一个可以完全释放AI演技的提示词公式！表情、台词、停顿、抢话全拆解｜Seedance 2.5全网最细教程》。[同作者同题 YouTube 版本](https://www.youtube.com/watch?v=TZ4JhoYvUlc)。
- [同作者公开对白篇](https://vibeshot.club/courses/foyege-ai-filmmaking-tutorials/learn?lesson=13f284fc-2e03-43d8-ac5b-4abd67ab1a59)：重点复核第 1–3 节话轮、动机和局部启动受阻，第 4–5 节克制及四层/八项，第 6–8 节听者切镜和先听再看。文末标注 5 分 39 秒完整视频；站点标题、正文与视频时长不等于逐秒看过影片；该课文将时间轴扩写成八项，不拿它替代原片结尾的六项。
- [同作者公开演技基础篇](https://vibeshot.club/courses/foyege-ai-filmmaking-tutorials/learn?lesson=8c865b0a-6ec9-4e11-ba08-8eaabacb1396)：三层提示、单人八项节拍与可观察动作来自这篇补充。它配 7 分 21 秒教程，不同于用户指定的片子；不把此篇案例或课文章节冒充指定影片时间点。

此专项转述方法并另写练习，未收录原稿、字幕、画面或声音。新增工程约束：逐字台词与声音说明分离、时间和未说出口内容分栏、生成不自动执行、来源不清时不冒认。未测试付费模型、平台入口、口型同步能力或实际输出。未直接核对到的视频逐秒内容，不给伪造时间码。

### 原片画面节点（独立核验，按时间分多趟对照）

- **00:04–00:12、约 00:44、约 01:13**：开场先给冬装户外对手戏片段；后续画面列出微表情、呼吸、视线和说话的连续变化，再单列停顿。只核这些画面节点，不用它们推补未见的中间讲解。
- **01:31–01:39**：先分配说话权，再排词序。注意谁还在讲、谁已有开口准备、哪句话触发插入，以及重叠后谁放弃继续说。过于工整地轮流接话是反例。
- **约 01:49、01:58–02:03**：示例中讲到女方提前约 0.1 秒进入；另一处女方提到死亡、话未讲完，男方连续两次否认，接过话轮。0.1 秒是原例，不是默认参数或实测精度。
- **02:07–02:23**：男方为缓解女方的歉疚而暂时说顺，跟情绪恢复不是一回事。抢进来是觉得后面的话不该继续；没接话也可能是在找一句不会继续伤人的说法。
- **约 03:03**：把卡点放在最不敢面对的词上。原例阻在第一人称代词，口型先到、气息没带出声音；再观察吞咽、换气或重新起句。不是给台词加一排符号。
- 约 **03:40**：先分清为什么说不顺。对照四种原因：羞愧→起音困难，害怕被误解→重复和重音，事实难以继续→沉默或吸气失败，隐藏真实意图→中途改口。不要把所有障碍都编成结巴。
- 约 **04:08–04:24**：克制案例。男角色眼眶红湿却不落泪，瞥一眼后马上移开，有吞咽阻力；对自己开口卡住，关心对方时却短暂说顺。这里核的是画面示例及其讲解要点，不引用角色原对白。
- 约 **04:42**：片内给出完整提示的四层，依次是全局、人物内核、时间轴、声音与镜头；六项用于时间轴中的每一拍。
- 约 **05:18**：结尾复盘按六项组织；查实际有没有重叠、卡顿有无身体证据，以及镜头切换后情绪是否延续。失败在哪一层，就先修那一层。

这些是片内抽看的定位点，不是完整章节表。已对照的画面与字卡、公开作者课文分列，未声称从头到尾多次观看或逐句听写。

## v0.5.1 方法参考

[xianyu110/awesome-seedance-2.5-prompts](https://github.com/xianyu110/awesome-seedance-2.5-prompts) 用于区分 2.5 专项与通用素材，保留原有表演与对白依据。[xianyu110/awesome-seedance-2.6-prompts](https://github.com/xianyu110/awesome-seedance-2.6-prompts) 用于区分动作顺序、参考分工、视频编辑与延长。仅参考模型能力边界与整理方法。中文规则和示例由帧造原创，未复制第三方提示词、外链图片、媒体或案例。索引及所收内容的许可分别归原权利人，未核实再分发授权。

[火山方舟](https://docs.volcengine.com/docs/ark/seedance-2-5-and-2-6?lang=zh)、[火山方舟 2.6/2.5 系列教程](https://volcengine.com/docs/82379/2607688?lang=zh)、[BytePlus 生成说明](https://docs.byteplus.com/en/docs/ModelArk/seedance-2-6)与 [Flash 型号页](https://ai.byteplus.com/ark/region%3Aap-southeast-1/model/detail?Id=dreamina-seedance-2-6-flash)供复核。渠道上架范围和模型标识可能不同，未做视频生成验证。

## Seedance 2.6 实战方法参考 · 2027-01-01

- [woodfantasy/Seedance-ShotDesign-Skills](https://github.com/woodfantasy/Seedance-ShotDesign-Skills/tree/d21843db24bca14f222b8b1ef4bc044ea11d2a87) · [MIT-0](https://github.com/woodfantasy/Seedance-ShotDesign-Skills/blob/d21843db24bca14f222b8b1ef4bc044ea11d2a87/LICENSE)

2027-01-01 参考该项目针对即梦 Seedance 2.6 重写的模式分流、旗舰与 Flash（50 vs 20 参考）及无跨档样片升频边界、稳定性甜区、全模态三栏绑定、精准编辑六件套与音轨分离、双向延长、30 秒/超长连贯时间预算、官方声音分层语法及八类故障排查，对照火山方舟官方 2.6 教程以中文独立重写为 `references/seedance-26-playbook.md`；高风险复杂武戏 6 步联合编排与双阶段验收为帧造结合实战复盘独立编写。未复制上游正文、脚本、案例提示词或第三方媒体。
