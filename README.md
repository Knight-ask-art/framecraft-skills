# Framecraft Skills · 帧造

说一句想拍什么，或者交来一段反复改过的长稿、几张参考图。帧造先分清哪些不能动，再给一份能直接用的提示词或分镜，不需要你挑模块、填表或手动拼词。

**第一次用**　解压后，用能读取项目指令的助手打开含 [AGENTS.md](AGENTS.md) 和 [skills](skills) 的文件夹。直接说想做什么。若助手没有选中帧造，在开头加 `$framecraft`。

- 想拍一张图，可以说“雨停了，夜班司机在车里吃早饭。像隔着马路偶然看到的，先只给一条生图提示词。”
- 带着原稿来，可以说“只改两人视线，构图、服装和光线照旧。后面是原稿。”
- 想做视频，可以说“写一个五秒固定镜头。屋里的人听见钥匙响，没回头。只给视频提示词。”

**版本**　v0.4.0 包含 26 个技能，见[变更记录](CHANGELOG.md)。只写词可直接开始，实际生成取决于宿主工具与授权。查角色图库另需上游目录。

## 真实生图：原始简报 vs 按帧造整理

| 场景 | 原始简报 | 按帧造整理 |
| --- | --- | --- |
| 午后旧店门口 | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/shop-before.webp" alt="旧店门口两位白衬衫成人，原始简报" width="400"> | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/shop-after.webp" alt="两人前后站位，脸部反光更克制" width="400"> |
| 两个选角参考换到阴天渡轮 | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/ferry-before.webp" alt="两位参照演员已摆脱硬直射光，原始简报" width="400"> | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/ferry-after.webp" alt="两位演员和外套仍可区分，阴天灰调更克制" width="400"> |
| 保住蓝盒，只把环境变暖 | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/blue-before.webp" alt="保留蓝盒与原字，但出现室内陈设" width="400"> | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/blue-after.webp" alt="保留蓝盒和原字，暖背景没有多添道具" width="400"> |

这三组比较的是简报原文和整理稿，不是与其他写词助手比赛。原始版的门口人物视线分离更明确，渡轮两版都去掉了原照硬阳光，蓝盒两版都读得到原字。[查看逐组观察、原始参考、六条提示词和文件校验](https://github.com/Knight-ask-art/framecraft-skills/blob/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/README.md)。同一内置渠道各取第一张，参考和画幅一致；未暴露后端版本或 seed，不能估计胜率，也不代表 Midjourney。

**换成两份完整提示呢？** 第四组让骑手的前轮刚碰水、后轮仍在干地。两版都有小水花，但都不能确认后轮下是干路。见仓库中的 [`benchmarks/rain.md`](https://github.com/Knight-ask-art/framecraft-skills/blob/main/benchmarks/rain.md)，有两张图、实发提示和匿名评审观察。这一组由同一作者写两稿，不冒充独立模型对比。

> 夏日下午，两个穿白衬衫的年轻人坐在旧店门口等人。她靠在他肩上，两个人刚注意到镜头。想要自然的青春胶片感，别把脸磨得像塑料。

可以从这一句开始。想换演员、只改眼睛，或者只想让人脸和现场光线融在一起，接着用日常语言说就行。

## 快速开始

1. 使用本仓库的完整源码，或从 [Releases](https://github.com/Knight-ask-art/framecraft-skills/releases) 按版本下载运行包并解压。
2. 用能读取项目指令的助手打开仓库，先读 [AGENTS.md](AGENTS.md)。也可以把 [skills](skills) 下选中的完整子目录复制到宿主的技能目录，保留 SKILL.md、references、scripts 和 assets 的相对位置。单独复制选中的技能子目录时，须一并保留仓库根目录的 [LICENSE](LICENSE)（GPLv3）与 [NOTICES.md](NOTICES.md)，以保留帧造新增内容的许可与来源上下文。已有同名模块时先备份。
3. 第一次可说“先只给提示词，别出图”。整包按需分工；只装总导演不会自动装齐专业模块。允许隐式调用不保证宿主先选它，必要时直接点名 `$framecraft`。明确点名的专业技能优先。

技能包提供创作方法和辅助脚本。实际生成需要宿主具备对应的图像或视频能力。没有图像输入功能时只能给出文字近似方案。仓库不带 API 密钥，不配置付费渠道，也不会在安装时发出生成请求。

## 按需找影视参考

试试“找个阴天森林的环境参考，只借树冠漏光，保留我的构图”，或“给我两张双人戏的剧照，只看视线和遮挡”。[影视参考库](skills/framecraft/references/cinema.md) 支持离线查找 Poly Haven 环境、影片画面关系和拍法术语。图片按需联网查看。角色、情绪和题材都不预设固定拍法。

## 先试这几句

| 想改什么 | 可以直接说 |
| --- | --- |
| 只去胶感 | 保留同一个人和妆容。脸上的反光像一层蜡，只修这一点，暗侧别补亮。 |
| 找动作参考 | 个人练习，找一张斜侧全身、跑完双手扶膝的姿势图。只借动作，保留我的角色和外套。 |
| 自己定长相 | 男生的眼形稍微拉长，下颌保持原样。女生、机位和光线都别动。 |
| 从多张合照选人 | 图一只取右边女生，图二只取左边男生。两个人换到阴天的渡轮上，别带过来原来的阳光。 |
| 接手长提示 | 保留原稿的服装、位置和对白，检查互相冲突的要求，最后只给我一份可复制的版本。 |
| 借参考片 | 只借这段视频的运镜和剪辑节奏，故事换成夜班便利店。 |
| [同一场景换机位](skills/framecraft/references/same-scene-views.md) | 从这间候车室的另一端平视看回来。门窗和长椅都不动，没拍过的背面先标待核。 |
| 安排动作 | 剪纸武戏，两人隔幕争台。先让人以为他们在较劲，最后才看出是合演。只给非接触拆镜。 |
| 转六格分镜 | 把这页从左到右、先上后下的六格写成 12 秒 Seedance 视频词。每格一镜，别拍出格线和时间码。 |
| 图生视频 | 可灵 3.0，固定首帧和机位。让柜台上的盒子滑到右边那人手里，盒上原字别被挡住。 |
| 查回片 | 按 03、01、03 的顺序预演粗剪，告诉我哪里有片尾静音。先别导出。 |

真人默认尊重创作者决定的长相。先看脸部结构、表情与现场光，再决定需要多少皮肤细节。保留自然的区域差异，避免统一磨皮、无来源的面部补光和刻意加痘。插画与风格化 CG 沿用目标媒介。

## 模块

| 技能 | 用途 |
| --- | --- |
| [帧造总导演](skills/framecraft/SKILL.md) | 先判断交付，处理长稿冲突、参考分工、跨镜连续和返工止损 |
| [分镜导演](skills/storyboard-director/SKILL.md) | 先确认分镜骨架，获准后独立规划成片关键帧 |
| [资产圣经](skills/asset-bible/SKILL.md) | 把剧本拆成场景、角色服装、道具特效和表演声线四份清单，给三视图与试镜各自留出边界 |
| [角色参考图库](skills/character-reference-gallery/SKILL.md) | 个人练习按动作和视角找白模、深度图，或查穿搭与发型。支持本地目录与按需联网，包内不含第三方图库 |
| [服化道造型师](skills/costume-design/SKILL.md) | 无服装参考图时的古今日常/工装/礼服/古装与甲胄造型设计、门襟闭合铁律、织物微物理与弧光穿戴痕迹 |
| [场景美术与置景设计](skills/set-and-environment-design/SKILL.md) | 无场景参考图时的剧本因果、四层置景、场景主图与空间核对图分工、同空间多机位与年代防穿帮 |
| [人物真人化](skills/realistic-human-skin/SKILL.md) | 选角、去塑料感、参考图分工、局部修脸与身份保护 |
| [写实摄影](skills/realistic-photography/SKILL.md) | 机位、曝光、焦点、生活照与胶片质感 |
| [光影设计](skills/lighting-design/SKILL.md) | 布光、色调、材质响应和重照明边界 |
| [构图与场面调度](skills/composition-and-blocking/SKILL.md) | 走位、人际距离与权力几何、单镜构图选型、改画幅重心、多镜轴线与构图诊断 |
| [文戏表演与微表情导演](skills/performance-and-acting/SKILL.md) | 情绪标签转可见微表情、呼吸停顿与手部反应，静态瞬间与单镜表演弧线 |
| [风格化美术](skills/stylized-art-direction/SKILL.md) | 2D 动画赛璐璐、水彩水粉、厚涂油画、国风水墨、风格化 3D、定格黏土、概念美术与版画漫画的材料、造型和画面表达 |
| [平面海报与字体](skills/graphic-poster-and-typography/SKILL.md) | 电影/品牌海报、杂志版式、精确中英文排字、结构化信息图与多格拼版 |
| [角色设定与商业模板](skills/character-and-commercial-sheets/SKILL.md) | 角色三视图、表情表、换装网格、潮玩设定卡，以及商品材质、食品质感和时装封面的创作与返工 |
| [中性概念线稿](skills/clean-concept-lineart/SKILL.md) | 空间布局、人物站位、动作设计与场景线稿 |
| [视觉风格库](skills/visual-style-library/SKILL.md) | [下载后本地打开色卡页](skills/visual-style-library/index.html)，选配色与渐变，按需导出本地 BT.709 创意 LUT |
| [图片反推](skills/image-prompt-reverse/SKILL.md) | 反推提示、借画风、对照片返工 |
| [Sunburst](skills/gpt-image-26-sunburst/SKILL.md) | 整理图像需求、参考职责与编辑保护项 |
| [Midjourney](skills/midjourney-v9/SKILL.md) | 提示词、参考用途、用户提供的风格码与参数检查 |
| [视频反推](skills/video-prompt-reverse/SKILL.md) | 抽帧、分镜取证、转写镜头与回片修订 |
| [H3 单片段](skills/tudou-single-h3/SKILL.md) | MiniMax H3 文戏、微表情、对白与声音时间线 |
| [动作编排](skills/action-choreography/SKILL.md) | 虚构银幕动作、追逐、屏位与受阻反馈，成片词和制作说明分开 |
| [Seedance 导演](skills/seedance-director/SKILL.md) | Seedance 单镜与多镜、[六格分镜转视频](skills/seedance-director/references/six-cell-example.md)、[表演与对白](skills/seedance-director/references/acting-and-dialogue.md)、十二类返片排障 |
| [可灵视频](skills/kling-video/SKILL.md) | Kling 3.0 短镜、多人声画与只写运动变化的图生视频 |
| [电影声音](skills/cinematic-sound/SKILL.md) | 给对白、配乐、环境底和拟音分工，设计声音先入或延后的切点 |
| [粗剪质检](skills/video-roughcut-qc/SKILL.md) | 本地核对规格、首尾黑场与静音、综合响度，按顺序预演或导出新片 |

**从原片到成片**：只借运镜就先提取证据。文戏看谁在说、谁在听；动作戏看谁先动、谁后回应。最后只按你选的平台整理一份稿。没指定模型就用自然语言，不替你选。专业模块可分别整目录复制；跨模块协作需要宿主能找到相应技能。

**拿到视频后**：[粗剪命令与阈值](skills/video-roughcut-qc/references/qc-standards.md)区分查参数、解码复核和拼接。`concat` 默认只预演，流和时间戳都兼容才直接复制。转码、补静音和响度处理需单独确认。多来源 SDR 回片先核实色彩标签；获准后可在已有粗剪转换中选择统一 BT.709 及选定的本地 LUT。不明输入不靠改标签假装统一。实际导出要明确加 `--execute`，只写新文件；检测到黑场或停顿先复看，不自动剪掉。

## 怎么核对结果

- **图像**：记录原始简报、实发正文、画幅和参考顺序。拿到实图再逐项对人、动作、文字和光线，不用文字更长来证明画面更好。
- **视频**：只做单条 H3 就说清时长、台词和起止动作。借原片时先确认要用哪一镜；已有核对过的单镜记录，可按[视频反推](skills/video-prompt-reverse/SKILL.md)离线编译 `--target h3`，不要用通用 `minimax` 代替。实际回片再核说话人、接触点与结尾。
- **返工**：同镜同一问题连续两次实际单变量试验都没改善，就保留能用的最佳版，再讨论换机位或拆镜。只写两版词、生成失败或没收到回片，都不算实测。

## 依赖与边界

- 阅读技能和编写提示词无需运行脚本。辅助脚本按模块选择使用，开发验证采用 Python 3.13。只运行随包工具时，在根目录执行 `python -m pip install -r requirements.txt`。读图、制卡用 Pillow，交接包的 JSON Schema 校验用 jsonschema。视频抽帧和实际粗剪检测另需系统提供 FFmpeg 和 ffprobe。粗剪 CLI 的帮助和逻辑自检只需 Python 标准库。执行外部命令前请检查配置和输入。
- 真人双人照做过小规模 Sunburst 探索。多张合照可能互相影响，换景后可能残留原姿势或光线。修脸时请从认可的原图开始，逐人检查。没有验证跨题材稳定胜出或精确锁脸。
- 平台功能以实际可用界面为准。历史参数表与实验文档仅供查阅。本版不附历史回归原图、第三方风格码汇编和许可待核实的模块。历史研究工具与实验素材已移出本运行包。

## 来源与许可

各模块独立保留来源说明与适用许可，详见 [NOTICES.md](NOTICES.md)。自研部分采用 GPLv3，第三方代码保留原许可与署名，见根目录 LICENSE。

## 跨作品的创意多样性评测

在源码根目录用 `python benchmarks/diversity/review.py brief D01` 取新题。独立评测检查跨题重复与系列连续，按 `benchmarks/diversity/README.md` 记录硬要求、证据与待验项。题库和评测脚本仅在源码中提供。

## 源码验证与打包

在源码根目录使用 Python 3.13 和 Git。要试一题可直接运行 `python benchmarks/brief.py L01`。20 份原创简报及独立判据见 `benchmarks/README.md`，不是已完成的 20 次生图。日常创作不依赖脚本，两个结构化合约也没有自动桥接。

```sh
python -m pip install -r requirements-dev.txt
python tools/sync_shared.py --check
python -m unittest discover -s tests -v
python tools/build_runtime.py framecraft-local.zip
```

粗剪逻辑自检：`python skills/video-roughcut-qc/scripts/roughcut_qc.py --self-test`，不运行媒体分析。有本地 FFmpeg 和 ffprobe 时，可另跑 `python skills/video-roughcut-qc/scripts/test_roughcut_qc.py`，在临时目录合成短片核对；工具缺失时跳过媒体验证。

构建只读取已提交的 HEAD，需指定新文件名，不会发布。运行包保留技能、说明、许可和运行依赖清单；根级测试、打包工具、基准题与对照图留在源码。README 中的线上图片需要网络。
