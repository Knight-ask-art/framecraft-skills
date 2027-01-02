<div align="center">
  <img src="skills/framecraft/assets/logo.png" alt="Framecraft Skills · 帧造 Logo" width="120" />
  <h1>Framecraft Skills · 帧造</h1>
  <p>面向影视创作者的 AI 图像与视频技能包。把一句想法、参考图或已有长稿，整理成可直接使用的提示词、局部改图指令、分镜与视频方案，也能接手拉片、审片与成片质检。</p>
  <p>
    <strong><a href="https://github.com/Knight-ask-art/framecraft-skills/releases/download/v0.6.5/framecraft-skills-v0.6.5.zip">下载 v0.6.5 运行包</a></strong>
    &nbsp;·&nbsp;
    <a href="#快速上手">快速上手</a>
    &nbsp;·&nbsp;
    <a href="#同题实图对照">同题实图对照</a>
    &nbsp;·&nbsp;
    <a href="#按创作任务查找">29 个技能目录</a>
    &nbsp;·&nbsp;
    <a href="CHANGELOG.md">变更记录</a>
    &nbsp;·&nbsp;
    <a href="https://github.com/Knight-ask-art/framecraft-skills/releases">历史版本</a>
  </p>
  <p><sub>v0.6.5 包含 29 个技能 · 纯 Markdown 写词零依赖 · 自研 GPLv3 / 第三方保留原许可</sub></p>
</div>

---

## 快速上手

只写提示词不需要 Python、FFmpeg 或任何额外安装，打开目录就能直接用。实际出图或生成视频取决于你使用的宿主工具与授权，安装本身不会提交生成请求。

### 1. 下载并解压运行包

下载 [framecraft-skills-v0.6.5.zip](https://github.com/Knight-ask-art/framecraft-skills/releases/download/v0.6.5/framecraft-skills-v0.6.5.zip)，完整解压到一个新文件夹，确认目录根部直接包含 [AGENTS.md](AGENTS.md) 和 [skills](skills)。（GitHub 自动生成的 Source code ZIP 仅用于开发源码。）

### 2. 用 AI 助手打开解压目录

不必全局安装 29 个技能，也不要移动 `skills/` 目录。用支持项目指令的助手打开解压后的文件夹即可：

| 宿主 | 打开方式 |
| --- | --- |
| [Codex](https://developers.openai.com/codex/guides/agents-md) | 在应用中打开解压目录，或终端进入目录后运行 `codex`，新开会话加载项目指令。 |
| [Claude Code](https://code.claude.com/docs/en/how-claude-code-works) | 终端进入解压目录后运行 `claude`。若版本未自动读 `AGENTS.md`，直接让它读取即可，不必覆盖原有 `CLAUDE.md`。 |
| [Cursor](https://cursor.com/docs/context/rules) | 通过 Open Folder 打开解压目录，开启具备项目文件读取权限的 Agent 会话。 |

<details>
<summary>首次打开验证句（纯文字，不生成、不运行脚本）</summary>

> 请先读取当前项目的 AGENTS.md 和 skills/framecraft/SKILL.md。我只有一个故事点子，想做正式多镜短片。告诉我你实际读取的文件路径、应走的入口和第一步，只说明路线，不生成、不上传素材、不运行脚本。

正常情况下，助手会指出总导演入口，以及正式多镜项目「先定内容、再逐镜确认」的步骤。如果读不到文件，请先核对打开的是否是解压后的根目录以及宿主文件权限。该回复只用于确认已读到项目文件，不代表自动技能发现或实图效果验证。

</details>

### 3. 直接说你想做什么

助手会自动按任务分工；如果宿主没有自动选中，也可以在句首加上 `$framecraft`（明确点名的专业技能优先）：

- **单帧创作**
  > `$framecraft` 雨停了，夜班司机在车里吃早饭。像隔着马路偶然看到的，先只给一条生图提示词。
- **一起磨分镜**
  > 我想拍一段副官给吕布递戟的戏，想跟你慢慢磨。
  助手会先听你想突出什么，接着只写这一小段动作；你点头后再看第一镜。随时可以说「先别往下写」「只换这个动作」或「接下来两镜一起看」。有现成剧本也可以直接指定从哪一镜开始。

---

## 可以直接这样说

不用记内部模块名或术语，按你的真实需求直接开口就行：

| 常见场景 | 可以直接说 |
| --- | --- |
| 局部去胶感 | 保留同一个人和妆容。脸上的反光像一层蜡，只修这一点，暗侧别补亮。 |
| 自己定长相 | 男生的眼形稍微拉长，下颌保持原样。女生、机位和光线都别动。 |
| 多张合照选人换场 | 图一只取右边女生，图二只取左边男生。两个人换到阴天的渡轮上，别带过来原来的阳光。 |
| 接手并优化长稿 | 保留原稿的服装、位置和对白，检查互相冲突的要求，最后只给我一份可复制的版本。 |
| [同一场景换机位](skills/framecraft/references/same-scene-views.md) | 从这间候车室的另一端平视看回来。门窗和长椅都不动，没拍过的背面先标待核。 |
| 找动作参考（联网或本地图库） | 个人练习，找一张斜侧全身、跑完双手扶膝的姿势图。只借动作，保留我的角色和外套。 |
| 按需找[影视参考](skills/framecraft/references/cinema.md) | 找个阴天森林的环境参考，只借树冠漏光，保留我的构图；或给我两张双人戏的剧照，只看视线和遮挡。 |
| 借特定画法 | 借 WLOP《鬼刀》的边缘虚实，画正午港口大笑的老船工，保留亮色和日常穿着。（见[奇幻叙事插画](skills/stylized-art-direction/references/2d-anime-and-illustration.md#奇幻叙事插画)） |
| 保留角色特点 | 画一个修船老师傅的动画头像，保留方下巴和笑纹，别加配饰。（见[人物与环境](skills/stylized-art-direction/SKILL.md#人物与环境)） |
| 借参考片节奏 | 只借这段视频的运镜和剪辑节奏，故事换成夜班便利店。 |
| 安排动作戏 | 剪纸武戏，两人隔幕争台。先让人以为他们在较劲，最后才看出是合演。只给非接触拆镜。 |
| 六格分镜转视频 | 把这页从左到右、先上后下的六格写成 12 秒 Seedance 视频词。每格一镜，别拍出格线和时间码。 |
| 图生视频保首帧 | 可灵 3.0，固定首帧和机位。让柜台上的盒子滑到右边那人手里，盒上原字别被挡住。 |
| [拉片与成片审片](skills/framecraft/references/film-analysis-and-review.md) | 拉片分析这段短片为什么成立，或审我剪好的成片，只指出最值得修的局部，先别重抽。 |
| 本地查回片与粗剪 | 按 03、01、03 的顺序预演粗剪，告诉我哪里有片尾静音。先别导出。 |

> 角色、情绪和题材都不预设固定拍法。真人默认尊重创作者定好的长相，先看脸部结构、表情与现场光再决定皮肤细节，避免统一磨皮、无来源补光和刻意加痘；插画与风格化 CG 沿用目标媒介。

---

## 同题实图对照

以下三组均使用同一内置渠道、相同参考图与画幅，各取首抽结果。后端版本和随机种子未知，仅作实图观察，不据此推断统计胜率。

| 场景 | 原始简报 | 按帧造整理 |
| --- | --- | --- |
| 午后旧店门口 | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/shop-before.webp" alt="旧店门口两位白衬衫成人，原始简报" width="380" /> | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/shop-after.webp" alt="两人前后站位，脸部反光更克制" width="380" /> |
| 两个选角参考换到阴天渡轮 | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/ferry-before.webp" alt="两位参照演员已摆脱硬直射光，原始简报" width="380" /> | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/ferry-after.webp" alt="两位演员和外套仍可区分，阴天灰调更克制" width="380" /> |
| 保住蓝盒，只把环境变暖 | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/blue-before.webp" alt="保留蓝盒与原字，但出现室内陈设" width="380" /> | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/blue-after.webp" alt="保留蓝盒和原字，暖背景没有多添道具" width="380" /> |

- **实图观察**：门口一组原始版的人物视线分离更明确，整理版脸部反光更克制；渡轮一组两版都去掉了原照硬阳光；蓝盒一组两版都读得到原字，整理版没有多添杂物。详见[逐组观察、原始参考、六条提示词与文件校验](https://github.com/Knight-ask-art/framecraft-skills/blob/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/README.md)。
- **长提示对照与失误案例**：第四组要求骑手前轮刚碰水、后轮仍在干地，两版都有小水花但都不能确认后轮下是干路。详见[雨夜骑手两版长提示对照与失误](https://github.com/Knight-ask-art/framecraft-skills/blob/main/benchmarks/rain.md)（含两张实图、实发提示与匿名评审观察，两稿出自同一作者）。

---

## v0.6.5 核心更新

- **Seedance 2.6 全流程、复杂武戏编排与确定性预检**：新增 Seedance 2.6 实战手册、三层跨模块冲突仲裁、高风险武戏 6 步导演联合编排、固定预算五级负载降载表、特效力-介质分离专题、光学意图转译规则，以及零依赖前置预检脚本 `lint_prompt.py` 与 `A01`–`A09` 专项基准。
- **可灵 4.5 动作作画、32 画风图鉴与图片反推增强**：补齐可灵 4.5 动作与二维作画专题、风格化美术 32 种画风图鉴与图生视频保媒介规则；图片反推对齐 `$nano-banana-3`、画风图鉴、光学转译与图生视频 `t=0` 首帧模式。
- **拉片审片、可选执行预检与跨平台加固**：新增参考拉片与成片审片、离线 ComfyUI 图执行预检 `execution_preflight.py` 与实片实验留证模板；重排首页并随包加入帧造 Logo，加固三平台 CI 与运行包边界。

完整版本演进见 [CHANGELOG.md](CHANGELOG.md)，原调用名保持兼容。

---

## 按创作任务查找

整包按以下四类创作任务组织，共 29 个技能。

### 剧本与前期（6）

| 技能 | 用途 |
| --- | --- |
| [帧造总导演](skills/framecraft/SKILL.md) | 统一调度与分工，处理长稿冲突、参考职责、动作终点、[视频特效](skills/framecraft/references/dynamic-look-and-effects.md)、[拉片与审片](skills/framecraft/references/film-analysis-and-review.md)及返工止损 |
| [剧作与人物开发](skills/script-development/SKILL.md) | 从创意、大纲或小说写到可拍剧本，开发人物小传、节奏与对白，也可只整理格式 |
| [分镜导演](skills/storyboard-director/SKILL.md) | 设计[前三秒钩子](skills/storyboard-director/references/opening-hooks.md)、[运镜设计](skills/storyboard-director/references/camera-movement.md)与切点，分镜获准后逐镜规划视点、动作与参考 |
| [开机前资产清单](skills/asset-bible/SKILL.md) | 分列场景、角色服装、道具特效与表演声线，隔离同片新角与同人换装，按镜核对缺件 |
| [服化道造型师](skills/costume-design/SKILL.md) | 无服装参考时的古今日常、工装、礼服与甲胄造型设计，把控版型层叠、门襟闭合与穿戴痕迹 |
| [场景美术与置景设计](skills/set-and-environment-design/SKILL.md) | 无场景参考时的剧本因果、四层置景、空间核对图、同空间多机位与年代防穿帮 |

### 出图与视觉（14）

| 技能 | 用途 |
| --- | --- |
| [查角色参考：姿势、穿搭、发型（联网/本地目录按需查）](skills/character-reference-gallery/SKILL.md) | 个人练习按动作与视角查白模和深度图，或查穿搭与发型；联网/本地目录按需查，不含第三方原图 |
| [做角色三视图／商业视觉](skills/character-and-commercial-sheets/SKILL.md) | 角色三视图、表情表、换装网格、潮玩设定卡，以及商品材质、食品质感与时装大片 |
| [人物真人化](skills/realistic-human-skin/SKILL.md) | 选角、去塑料感、参考图分工、局部修脸与身份保护 |
| [写实摄影](skills/realistic-photography/SKILL.md) | 机位、曝光、焦点、自然生活照与胶片质感 |
| [光影设计](skills/lighting-design/SKILL.md) | 布光、色调、材质响应与重照明边界 |
| [构图与场面调度](skills/composition-and-blocking/SKILL.md) | 走位、人际距离与权力几何、构图选型、改画幅重心、多镜轴线与空间裁切复核 |
| [风格化美术](skills/stylized-art-direction/SKILL.md) | 2D 原画与赛璐璐、水彩水粉、厚涂油画、水墨、风格化 3D、定格黏土、概念美术与版画漫画 |
| [平面海报与字体](skills/graphic-poster-and-typography/SKILL.md) | 电影与品牌海报、杂志版式、精确中英文排字、结构化信息图与多格拼版 |
| [中性概念线稿](skills/clean-concept-lineart/SKILL.md) | 空间布局、人物站位、动作设计与中性场景线稿 |
| [视觉风格库](skills/visual-style-library/SKILL.md) | [本地打开色卡页](skills/visual-style-library/index.html)选配色与渐变，按需导出本地 BT.709 创意 LUT |
| [图片反推](skills/image-prompt-reverse/SKILL.md) | 看图反推提示词、限定属性借画风、对照返图修词 |
| [Sunburst 生图与局部编辑](skills/gpt-image-26-sunburst/SKILL.md) | Flare 与 Sunburst 选型、参考职责划分与编辑保护项 |
| [Nano Banana 3 生图与精准编辑](skills/nano-banana-3/SKILL.md) | 点名 `$nano-banana-3` 写 NB3 提示词，核对真透明 RGBA PNG、拆层或可编辑分层 SVG |
| [Midjourney](skills/midjourney-v9/SKILL.md) | MJ 提示词、远景人数、系列首帧、参考用途、用户提供风格码与参数检查 |

### 视频与表演（7）

| 技能 | 用途 |
| --- | --- |
| [参考视频拆镜与提示词反推](skills/video-prompt-reverse/SKILL.md) | 按区间或片尾逐帧取证、核对短动作、转写镜头与回片修订 |
| [文戏表演与微表情导演](skills/performance-and-acting/SKILL.md) | 把情绪标签拆成可见微表情、呼吸停顿与手部反应，覆盖静态瞬间与单镜表演弧线 |
| [MiniMax H3 单片段提示词](skills/tudou-single-h3/SKILL.md) | MiniMax H3 文戏、微表情、对白、声音时间线与 Omni Reference 分工 |
| [动作编排](skills/action-choreography/SKILL.md) | 虚构打斗、骑战与追逐，串起角色动机、站位、道具显露、接触受力与下一镜衔接 |
| [Seedance 导演](skills/seedance-director/SKILL.md) | Seedance 2.0 / 2.5 / 2.6 / 2.6 Flash 单镜与多镜、[六格分镜转视频](skills/seedance-director/references/six-cell-example.md)、[表演与对白](skills/seedance-director/references/acting-and-dialogue.md)、静帧微动与排障 |
| [可灵视频](skills/kling-video/SKILL.md) | Kling 3.0 / 4.5 短镜、长单条与跨幕续接、多人声画与只写运动变化的图生视频 |
| [HappyWan 视频](skills/happywan-video/SKILL.md) | HappyWan / HappyWan-Prime 单首帧保质感图生视频、首尾帧、多道具局部受光、分段长单条与原生音画 |

### 剪辑与声音（2）

| 技能 | 用途 |
| --- | --- |
| [粗剪质检](skills/video-roughcut-qc/SKILL.md) | 本地检测黑场、静音、综合响度与片尾叠影，按清单预演或导出新片，核算[素材采用率与成本](skills/video-roughcut-qc/references/usage-ledger.md) |
| [电影声音](skills/cinematic-sound/SKILL.md) | 给对白、配乐、环境底与拟音分工，设计声音先入或延后的切点 |

---

## 核对结果与返工边界

只借运镜时先看原片；文戏看谁说谁听，动作戏看谁先动、谁后回应。最后按你选定的平台整理一份稿，未指定模型就用自然语言。

- **图像验收**：保留原始简报、实发提示、画幅与参考顺序。拿到实图再逐项核对人物、动作、原字与光线，不用提示词更长证明画面更好。
- **视频验收**：单条 H3 先写清时长、台词与起止动作。借原片时先确认要用哪一镜；已有核对过的单镜记录，可按[参考视频拆镜与提示词反推](skills/video-prompt-reverse/SKILL.md)离线编译 `--target h3`，不要用通用 `minimax` 代替。拿到实片后再核说话人、接触点与结尾。
- **回片质检**：用[粗剪命令与阈值](skills/video-roughcut-qc/references/qc-standards.md)核对参数与画面。`concat` 默认只预演，实际导出须显式加 `--execute` 且只写新文件；转码、补静音和响度处理另行确认。排查短动作或片尾叠影时，可用[连续抽帧](skills/video-prompt-reverse/SKILL.md#影视包入口)核对动作和[最后一个可用画面](skills/video-roughcut-qc/references/qc-standards.md#多幕成片收尾与净尾核对)。
- **返工止损**：同镜同一问题连续两次实际单变量试验都没有改善，就保留能用的最佳版，再讨论换机位或拆镜。只改了两版词、接口报错或没拿到回片，都不算实测。

---

## 本地工具环境与开发

日常写提示词不需要安装本地工具。只有运行抽帧、LUT 导出、粗剪检测或环境检查等辅助脚本时，才需要本地 Python 与 FFmpeg。

```sh
# 安装脚本依赖（按需）
python -m pip install -r requirements.txt

# 离线检查本机 Python、依赖包与 FFmpeg/ffprobe 能力（不安装、不联网）
python skills/framecraft/scripts/check_env.py

# 粗剪逻辑自检（仅需 Python 标准库）
python skills/video-roughcut-qc/scripts/roughcut_qc.py --self-test
```

<details>
<summary>环境自检参数、跨会话反馈存储与单技能复制说明</summary>

- **环境自检参数**：Python 3.13 是开发 CI 对齐版本，并非声明其他版本不可用。加 `--require scripts`、`--require media` 或 `--require dev` 可在所选清单缺项时返回非零退出码；默认仅输出报告。媒体清单区分生产组件、可选增强与测试素材组件，`--require media` 只检查生产组件，也不是实际转码、音画或宿主路由通过的证明。
- **跨会话本地反馈目录**：若默认 HOME 目录本身是 Git dotfiles 仓库，请把反馈脚本的 `--store` 或环境变量 `FRAMECRAFT_MEMORY_DIR` 指向仓外实际目录。不要把存储根设为符号链接，也不要绕过真正的 Git 仓库保护（仅空且只读、非链接的 POSIX `.git` 占位目录会被识别为非 Git 仓库标记）。
- **单独复制单个技能**：保留 [skills](skills) 下对应子目录的完整结构，以及根目录的 [LICENSE](LICENSE)（GPLv3）和 [NOTICES.md](NOTICES.md)。已有同名技能时先备份；只装总导演不会自动包含其他模块。

</details>

- **可选执行预检与实测记录**：明确要求核查 ComfyUI 时，可用[执行预检](skills/framecraft/references/execution-preflight.md)检查已有 API 工作流与节点快照；实际生成对照另见[实片实验记录](skills/framecraft/references/render-experiment.md)。不联网、不自动提交，不影响纯提示词工作流。
- **开发与测试**：开发、评测与打包流程见[开发与验证指南](https://github.com/Knight-ask-art/framecraft-skills/blob/main/docs/development.md)，自动化检查命令见 [runtime.yml](https://github.com/Knight-ask-art/framecraft-skills/blob/main/.github/workflows/runtime.yml)。运行包不含开发工具，线上样图与源码文档需要联网。
- **来源与许可**：各模块独立保留来源说明与适用许可，详见 [NOTICES.md](NOTICES.md)。自研部分采用 GPLv3，第三方代码保留原许可与署名，见根目录 [LICENSE](LICENSE)。
