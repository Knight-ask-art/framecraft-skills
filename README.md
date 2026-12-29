# Framecraft Skills · 帧造

把一句想法、参考图或已有长稿交给帧造，拿到可直接用的生图提示词、局部改图指令、分镜或视频方案。也可以带回成片查问题。

**[下载 v0.6.4 运行包](https://github.com/Knight-ask-art/framecraft-skills/releases/download/v0.6.4/framecraft-skills-v0.6.4.zip)** · [其他版本](https://github.com/Knight-ask-art/framecraft-skills/releases)。展开压缩包，用支持项目指令的助手打开含 [AGENTS.md](AGENTS.md) 和 [skills](skills) 的文件夹。AGENTS.md 由助手读取，你只需说想做什么。GitHub 的 Source code ZIP 是开发源码。

v0.6.4 补齐视频运镜与特效的设计、分流和排障能力：新增六项运动句与 52 种运镜落地检索，补全七类特效分媒介词法、直出/首尾帧/后期合成分流与实景四层联动，并同步强化短片前三秒承接、同片新角身份隔离、单镜短表述护栏与 HappyWan / H3 真机防崩。

> $framecraft 雨停了，夜班司机在车里吃早饭。像隔着马路偶然看到的，先只给一条生图提示词。

**一起做分镜**　直接说“我想拍一段副官给吕布递戟的戏，想跟你慢慢磨”。助手会先听你想突出什么，接着只写这一小段动作。你点头后，再看第一个镜头。随时可以说“先别往下写”“只换这个动作”或“接下来两镜一起看”。有现成剧本也可以直接指定从哪一镜开始。

## 同题实图对照

| 场景 | 原始简报 | 按帧造整理 |
| --- | --- | --- |
| 午后旧店门口 | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/shop-before.webp" alt="旧店门口两位白衬衫成人，原始简报" width="400"> | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/shop-after.webp" alt="两人前后站位，脸部反光更克制" width="400"> |
| 两个选角参考换到阴天渡轮 | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/ferry-before.webp" alt="两位参照演员已摆脱硬直射光，原始简报" width="400"> | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/ferry-after.webp" alt="两位演员和外套仍可区分，阴天灰调更克制" width="400"> |
| 保住蓝盒，只把环境变暖 | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/blue-before.webp" alt="保留蓝盒与原字，但出现室内陈设" width="400"> | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/blue-after.webp" alt="保留蓝盒和原字，暖背景没有多添道具" width="400"> |

三组都比较原始简报与整理稿。原始版的门口人物视线分离更明确，渡轮两版都去掉了原照硬阳光，蓝盒两版都读得到原字。[查看逐组观察、原始参考、六条提示词和文件校验](https://github.com/Knight-ask-art/framecraft-skills/blob/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/README.md)。同一内置渠道各取第一张，参考和画幅一致。后端版本和种子未知，不能估计胜率。

**换成两份完整提示呢？** 第四组让骑手的前轮刚碰水、后轮仍在干地。两版都有小水花，但都不能确认后轮下是干路。见仓库中的 [雨夜骑手两版长提示对照与失误](https://github.com/Knight-ask-art/framecraft-skills/blob/main/benchmarks/rain.md)，有两张图、实发提示和匿名评审观察。两稿出自同一作者。

## 使用与安装

v0.6.4 包含 29 个技能，按[四类创作任务](#按创作任务查找)排列，原调用名继续有效，见[变更记录](CHANGELOG.md)。整包会按需求分工，宿主未自动选中时可直接点名 `$framecraft`。明确点名的专业技能优先。

单独复制技能时，保留 [skills](skills) 下对应子目录的完整结构，以及根目录的 [LICENSE](LICENSE)（GPLv3）和 [NOTICES.md](NOTICES.md)。已有同名技能时先备份。只装总导演不会自动安装其他模块。

只写提示词无需运行脚本。实际生成取决于宿主工具和授权，安装不会提交生成请求。查角色参考另需自备图库。想从已有画面开始，直接说明希望保留或借用的部分。

### 第一次打开：三种常见宿主

下面是项目内加载方式，不必先全局安装 29 个技能，不移动 `skills/`。先将运行包完整解压到一个新文件夹，确认该目录直接包含 `AGENTS.md` 和 `skills/framecraft/SKILL.md`。

| 宿主 | 操作顺序 |
| --- | --- |
| [Codex](https://developers.openai.com/codex/guides/agents-md) | ① 应用中打开该目录，或终端进入该目录后运行 `codex`。② 新开会话让项目指令加载。③ 发送下方验证句；未自动发现技能时仍可显式读取文件。 |
| [Claude Code](https://code.claude.com/docs/en/how-claude-code-works) | ① 终端进入解压目录。② 运行 `claude` 并开启会话。③ 发送验证句；宿主未加载 AGENTS.md 的版本可显式要求读取，不必覆盖既有 CLAUDE.md。 |
| [Cursor](https://cursor.com/docs/context/rules) | ① Open Folder 打开解压目录。② 启用有项目文件读取权限的 Agent 会话。③ 发送验证句，若无自动发现则显式读取文件。 |

**验证句（仅文字，不生成）：**“请先读取当前项目的 AGENTS.md 和 skills/framecraft/SKILL.md。我只有一个故事点子，想做正式多镜短片。告诉我你实际读取的文件路径、应走的入口和第一步，只说明路线，不生成、不上传素材、不运行脚本。” 应能说明总导演入口及正式多镜先定内容再逐镜确认；若读不到文件，先检查打开的是解压后的根目录和宿主文件权限。回复中的加载声明不是自动技能发现或实图效果证明。

### 本地工具环境自检（按需）

日常纯提示词不需要 Python、FFmpeg 或这些包。需要使用本地辅助脚本时，在解压根目录运行：

```sh
python skills/framecraft/scripts/check_env.py
```

自检只列本机 Python 版本、包版本、FFmpeg/ffprobe 及编码器、滤镜等能力清单，不安装、不生成、不联网。Python 3.13 是开发 CI 对齐版本，并非声明所有其他版本不可用。`--require scripts`、`--require media` 或 `--require dev` 可让所选清单有缺项时返回非零退出码；默认仅报告。媒体清单区分生产组件、可选增强和测试素材组件；`--require media` 只检查所列生产组件，不要求纯测试用途的组件，也不是实际转码、音画或宿主路由通过的证明。

如需跨会话保存本地反馈，而默认 HOME 本身是 Git dotfiles 仓库，请将反馈脚本的显式 `--store` 或 `FRAMECRAFT_MEMORY_DIR` 设为仓外实际目录。不要将存储根设为符号链接，也不要绕过真正的 Git 仓库保护。只有空且只读、非链接的 POSIX `.git` 占位目录可被识别为非 Git 仓库标记；真实 Git 仓库、`.git` 文件或链接不放行。

## 按需找影视参考

试试“找个阴天森林的环境参考，只借树冠漏光，保留我的构图”，或“给我两张双人戏的剧照，只看视线和遮挡”。[影视参考：剧照、环境与拍法](skills/framecraft/references/cinema.md) 支持离线查找 Poly Haven 环境、影片画面关系和拍法术语。图片按需联网查看。角色、情绪和题材都不预设固定拍法。

## 先试这几句

- 想让角色更有特点，可以说“画一个修船老师傅的动画头像，保留方下巴和笑纹，别加配饰。” 见[人物与环境](skills/stylized-art-direction/SKILL.md#人物与环境)。
- 只想借一种画法，可以说“借 WLOP《鬼刀》的边缘虚实，画正午港口大笑的老船工，保留亮色和日常穿着。” 详见[奇幻叙事插画](skills/stylized-art-direction/references/2d-anime-and-illustration.md#奇幻叙事插画)。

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

## 按创作任务查找

### 剧本与前期

| 技能 | 用途 |
| --- | --- |
| [帧造总导演](skills/framecraft/SKILL.md) | 先判断交付，处理长稿冲突、已有设定、附件分工、动作终点、[视频特效](skills/framecraft/references/dynamic-look-and-effects.md)、跨镜连续和返工止损 |
| [剧作与人物开发](skills/script-development/SKILL.md) | 从创意、大纲或小说写到可拍剧本，开发人物小传、节奏和对白，也可只整理格式 |
| [分镜导演](skills/storyboard-director/SKILL.md) | 设计[前三秒钩子](skills/storyboard-director/references/opening-hooks.md)、[运镜设计](skills/storyboard-director/references/camera-movement.md)和切点，修复片头与后文脱节，分镜获准后逐帧规划视点、动作和参考 |
| [开机前资产清单](skills/asset-bible/SKILL.md) | 分列场景、角色服装、道具特效和表演声线。区分同片新角与同人换装，按镜核对换版和缺件 |
| [服化道造型师](skills/costume-design/SKILL.md) | 无服装参考图时的古今日常/工装/礼服/古装与甲胄造型设计、衣物开合、面料与穿戴痕迹 |
| [场景美术与置景设计](skills/set-and-environment-design/SKILL.md) | 无场景参考图时的剧本因果、四层置景、场景主图与空间核对图分工、同空间多机位与年代防穿帮 |

### 出图与视觉

| 技能 | 用途 |
| --- | --- |
| [查角色参考：姿势、穿搭、发型（需自备图库）](skills/character-reference-gallery/SKILL.md) | 个人练习按动作和视角找白模、深度图，或查穿搭与发型。支持本地目录与按需联网，包内不含第三方图库 |
| [做角色三视图／商业视觉](skills/character-and-commercial-sheets/SKILL.md) | 角色三视图、表情表、换装网格、潮玩设定卡，以及商品材质、食品质感和时装封面的创作与返工 |
| [人物真人化](skills/realistic-human-skin/SKILL.md) | 选角、去塑料感、参考图分工、局部修脸与身份保护 |
| [写实摄影](skills/realistic-photography/SKILL.md) | 机位、曝光、焦点、生活照与胶片质感 |
| [光影设计](skills/lighting-design/SKILL.md) | 布光、色调、材质响应和重照明边界 |
| [构图与场面调度](skills/composition-and-blocking/SKILL.md) | 走位、人际距离与权力几何、单镜构图选型、改画幅重心、多镜轴线与构图诊断，复核操作空间、取景裁切和接点可达性 |
| [风格化美术](skills/stylized-art-direction/SKILL.md) | 2D 动作原画与赛璐璐、水彩水粉、厚涂油画、国风水墨、风格化 3D、定格黏土、概念美术与版画漫画的材料、造型和画面表达 |
| [平面海报与字体](skills/graphic-poster-and-typography/SKILL.md) | 电影/品牌海报、杂志版式、精确中英文排字、结构化信息图与多格拼版 |
| [中性概念线稿](skills/clean-concept-lineart/SKILL.md) | 空间布局、人物站位、动作设计与场景线稿 |
| [视觉风格库](skills/visual-style-library/SKILL.md) | [下载后本地打开色卡页](skills/visual-style-library/index.html)，选配色与渐变，按需导出本地 BT.709 创意 LUT |
| [图片反推](skills/image-prompt-reverse/SKILL.md) | 反推提示、借画风、对照片返工 |
| [Sunburst 生图与局部编辑](skills/gpt-image-26-sunburst/SKILL.md) | Flare 与 Sunburst 选型、参考职责与编辑保护项 |
| [Nano Banana 3 生图与精准编辑](skills/nano-banana-3/SKILL.md) | 点名 `$nano-banana-3` 写 NB3 提示词，核对真透明 RGBA PNG、拆层或可编辑分层 SVG |
| [Midjourney](skills/midjourney-v9/SKILL.md) | 提示词、远景人数、系列首帧、参考用途、用户提供的风格码与参数检查 |

### 视频与表演

| 技能 | 用途 |
| --- | --- |
| [参考视频拆镜与提示词反推](skills/video-prompt-reverse/SKILL.md) | 按区间或片尾逐帧取证、核对短动作、转写镜头与回片修订 |
| [文戏表演与微表情导演](skills/performance-and-acting/SKILL.md) | 情绪标签转可见微表情、呼吸停顿与手部反应，静态瞬间与单镜表演弧线 |
| [MiniMax H3 单片段提示词](skills/tudou-single-h3/SKILL.md) | MiniMax H3 文戏、微表情、对白、声音时间线与 Omni Reference 分工 |
| [动作编排](skills/action-choreography/SKILL.md) | 虚构打斗、骑战和追逐，把角色动机、多人站位、道具显露、接触、受力和脱险结果接到下一镜，制作说明另列 |
| [Seedance 导演](skills/seedance-director/SKILL.md) | Seedance 2.0、2.5、2.6 与 2.6 Flash 单镜与多镜、[六格分镜转视频](skills/seedance-director/references/six-cell-example.md)、[表演与对白](skills/seedance-director/references/acting-and-dialogue.md)、静帧微动与十二类返片排障 |
| [可灵视频](skills/kling-video/SKILL.md) | Kling 3.0 / 4.5 短镜、按实际参考槽位规划长单条与跨幕续接、多人声画与只写运动变化的图生视频 |
| [HappyWan 视频](skills/happywan-video/SKILL.md) | HappyWan / HappyWan-Prime 单首帧保质感图生视频、首尾帧、多道具归属与局部受光、分段长单条与原生音画提示词，规格按入口核实 |

### 剪辑与声音

| 技能 | 用途 |
| --- | --- |
| [粗剪质检](skills/video-roughcut-qc/SKILL.md) | 本地核对规格、首尾黑场与静音、综合响度，复核片尾叠影，按顺序预演或导出新片，核算[素材采用率与成本](skills/video-roughcut-qc/references/usage-ledger.md) |
| [电影声音](skills/cinematic-sound/SKILL.md) | 给对白、配乐、环境底和拟音分工，设计声音先入或延后的切点 |

只借运镜时先看原片。文戏看谁在说、谁在听，动作戏看谁先动、谁后回应。最后按你选的平台整理一份稿。没指定模型就用自然语言。

拿到回片后可用[粗剪命令与阈值](skills/video-roughcut-qc/references/qc-standards.md)核对参数与画面。`concat` 默认只预演，导出需明确加 `--execute`，只写新文件。转码、补静音和响度处理需单独确认。检测到黑场或停顿先复看。 例如“只查交接时有没有松手，末尾像是多了一只手，别改片”。可用[连续抽帧](skills/video-prompt-reverse/SKILL.md#影视包入口)核对动作和[最后一个可用画面](skills/video-roughcut-qc/references/qc-standards.md#多幕成片收尾与净尾核对)。

## 怎么核对结果

- **图像**：记录原始简报、实发正文、画幅和参考顺序。拿到实图再逐项对人、动作、文字和光线，不用文字更长来证明画面更好。
- **视频**：只做单条 H3 就说清时长、台词和起止动作。借原片时先确认要用哪一镜；已有核对过的单镜记录，可按[参考视频拆镜与提示词反推](skills/video-prompt-reverse/SKILL.md)离线编译 `--target h3`，不要用通用 `minimax` 代替。实际回片再核说话人、接触点与结尾。
- **返工**：同镜同一问题连续两次实际单变量试验都没改善，就保留能用的最佳版，再讨论换机位或拆镜。只写两版词、生成失败或没收到回片，都不算实测。

## 工具与开发

使用本地辅助脚本时，在包根目录运行 `python -m pip install -r requirements.txt`。视频抽帧和实际粗剪检测还需 FFmpeg 和 ffprobe。粗剪逻辑自检只需 Python 标准库，运行 `python skills/video-roughcut-qc/scripts/roughcut_qc.py --self-test`。

开发、评测与打包见[开发与验证指南](https://github.com/Knight-ask-art/framecraft-skills/blob/main/docs/development.md)，也可查阅[自动测试命令](https://github.com/Knight-ask-art/framecraft-skills/blob/main/.github/workflows/runtime.yml)。运行包不含开发工具。线上样图和源码文档需要联网。

## 来源与许可

各模块独立保留来源说明与适用许可，详见 [NOTICES.md](NOTICES.md)。自研部分采用 GPLv3，第三方代码保留原许可与署名，见根目录 LICENSE。
