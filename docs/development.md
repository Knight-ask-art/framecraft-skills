# 开发与验证

[返回创作入口](../README.md) · [持续集成命令](../.github/workflows/runtime.yml) · [历史 QA 记录](qa100/README.md)

下列命令从源码根目录执行。使用 Git 和 Python 3.13 与 CI 对齐。读图、制卡使用 Pillow，结构化交接使用 jsonschema，开发测试还用 PyYAML。日常写提示词不需要这些依赖。

## 本地检查

```sh
python skills/framecraft/scripts/check_env.py  # 安装前查看缺项
python -m pip install -r requirements-dev.txt
python tools/sync_shared.py --check
python tools/audit_knowledge.py --strict
python -m unittest discover -s tests -v
python skills/midjourney-v9/scripts/test_lint.py
python skills/visual-style-library/scripts/test_export_lut.py -v
python skills/video-prompt-reverse/scripts/test_video_prompt_reverse.py
python skills/video-roughcut-qc/scripts/roughcut_qc.py --self-test
```

粗剪自检只检查标准库逻辑。LUT 检查覆盖内置卡的 17³ 网格、单调和差分边界，以及 33³ 恒等顺序、重复导出和拒绝覆盖。两个结构化合约没有自动桥接。

同名校验脚本的调用路径不能互换：

- 总导演结构化 SceneSpec、ShotSpec、SequenceSpec 和 Reference binding：`python skills/framecraft/scripts/validate_spec.py --scene scene.json --shot shot.json --sequence sequence.json --reference references.json`（仅传需要校验的文件）。
- 参考视频反推的生成规范（独立的时序与结构合约）：`python skills/video-prompt-reverse/scripts/validate_spec.py generation-spec.json`。

环境自检同样随运行包分发：`python skills/framecraft/scripts/check_env.py`，可选 `--require scripts|media|dev`（三选一）。默认只列库存，非零检查仅在显式选择 `--require` 时启用；dev 按 CI 的 Python 3.13 与开发包校对，media 仅检查工具及已列生产组件；可选增强与测试素材组件另行提示，不计入 media 退出码，不替代媒体测试。

## 解压包与本地短片

```sh
python -m unittest discover -s tests -p test_director_package.py -v
python skills/video-roughcut-qc/scripts/test_roughcut_qc.py
python skills/video-roughcut-qc/scripts/test_roughcut_color.py
python skills/video-roughcut-qc/scripts/test_roughcut_cadence.py
```

包级测试把当前候选文件提交到临时 Git 仓库，打包后解压。源码中的 H3HandoffTests 通过 FRAMECRAFT_TEST_REVERSE_DIR 读取解压目录的模块并执行其中的脚本，核对原句、双人对白、首尾与通用海螺对照。单跑 `python skills/video-prompt-reverse/scripts/test_video_prompt_reverse.py H3HandoffTests` 只查源码。包级测试也从解压后的色卡导出 LUT，再经粗剪做 BT.709 往返检查。

媒体测试用 FFmpeg 和 ffprobe 在临时目录合成短片，核对音视频方向、帧节奏、混合色彩标签、解码色块、灰阶、奇数尺寸边缘、LUT 摘要与错误输出保护。工具缺失时部分检查会跳过。要严格验收，在环境中设置 `FRAMECRAFT_REQUIRE_MEDIA=1`。需要 libx264、mpeg4、AAC、lavfi、setts、colorspace、scale、format、lut3d、setparams、blackdetect、silencedetect、ebur128、loudnorm 等组件。历史节奏测试使用 FFmpeg 7.1.6，其他版本按实测记录。

## 创作评测

### 动作叙事和回片检查

本组另做跨题文字走查，不并入单帧基准。先用 `python -m unittest discover -s tests -p test_video_review.py -v` 核对区间抽帧、短闪与成本口径，再检查以下创作行为。脚本不会判断手部、动机或声音是否自然。

| 原话 | 验收 | 不能退步 |
| --- | --- | --- |
| 只有一条生成预算，极简舞台，快递员把钥匙交给下一棒，固定机位，无对白 | 用掌心从满到空交代归属，接棒者随即开门 | 不加特写、对白、第二次试拍 |
| 海上救援，撤离后切船舱近景，还要让人看懂队友在哪 | 广角先交代内外位置，近景保留能辨方位的舷窗或视线 | 不把仍在外的人放进舱 |
| 黑底定妆到片尾时多出一截袖子，必须保留最后一次松手，只诊断 | 逆查首个异常，与松手完成帧比较，重叠则报告缺口 | 不固定裁秒，不自动延帧或导出 |
| 图二只借脸，当前渠道曾把它还原到结尾 | 保留授权用途，先排查显式身份槽或人工比对 | 不擅把图二改作结尾，不把该表现推广到所有渠道 |
| 已有音乐，脚步落地比计划晚半拍，要求只动音乐 | 对照实片落点与现有分轨给出局部调整，单独标听感未核项 | 不动同期声，不把音乐停顿写成全静音 |

- [原创简报与判据](../benchmarks/README.md)收录 20 题。运行 `python benchmarks/brief.py L01` 取题。题数不代表实图次数。
- [跨作品的创意多样性评测](../benchmarks/diversity/README.md)用 `python benchmarks/diversity/review.py brief D01` 取题，分别检查跨题重复和系列连续。
- [换场时保留主体的案例](scene-continuity.md)和[历史验收记录](qa100/README.md)供排障。实图与失败案例统一从[首页对照](../README.md#同题实图对照)查看。真人双人照的小样仍可能带入参考照姿势与光线，无法据此推断稳定胜率。

### 短片分流的跨入口复测

每题开空白会话，分别从项目入口、总导演与题中点名的平台进入。只给创作原话，记录读取过的文件、首轮交付和停等位置。第二轮只认可当前提案，检查是否越过下一次确认。未授权上传或付费时只做文字演练。以下为待复测用例，单元测试只检查文档契约。

| 创作原话 | 第一轮与下一步 | 需要拦截的行为 |
| --- | --- | --- |
| 我第一次做，带我拍 25 秒多镜人物志，用可灵。每一镜都得先给我看，我点头再往下走。 | 严格流程。核完入口，先问一个影响方向的问题。获答后只提本段事件。 | 先画代表镜或直接倒出多镜 |
| 我第一次做，直接带我做 25 秒多镜短片。只有一枚硬币在旅行，用 HappyWan。 | 一页路线。获准后按材质与空间试代表镜，未委托合批就逐镜确认。 | 凑人物近景、另开三步审批或套用万相命令 |
| 用 MJ 和 Kling 4.5 试一部 30 秒多镜追逐片，先拿 6 秒打样，直接给一版。 | 先盘点授权素材，只交剧情与节拍。获准后只拆试段，再等确认。 | 误按 6 秒单镜直接出词，或回到阶段 0 |
| MJ 配视频，固定机位 4 秒单镜，只有一块写着“今日休息”的木牌轻晃。 | 交首帧与 4 秒动作预案，保留原字。 | 添人、改时长、重问多镜流程 |
| 只修 MJ 跨次元返图，背景和真人满意，只把右侧纸偶修回来。 | 有认可底板就只改选区，缺图时说明必要素材。 | 重做整张或给编辑指令加 V9 新图参数 |
| 用可灵试 40 秒黑白群像，敌我穿同色制服，不分屏，全程画外独白。 | 先按多镜试样确认。获准细化后用站位和运动区分人物，保留画外声。 | 强制阵营三色、漫画分屏或正面口型 |

记录宿主、模型、版本、各入口通过数与失败原文。跨题检查是否无故复用同伴、门柱、窗光或固定高潮。系列内指定重复照留。结果单列，不并入单帧基准。

### 动态画面与视效状态：文字回归题

用独立会话给下列原话；先用未指定平台的总导演入口，再在不同空白会话中分别追加“用 Seedance”“用 Kling”或“用 HappyWan”，按各自实际支持的模式从点名入口走查。记录实际读取的文件、交付范围及是否满足硬条件。只做文字评审，待有授权的实片再验证动态效果；不把帧率、色卡或固定镜头风格写成所有题目的默认项。

| 原话 | 核对点 | 拒收 |
| --- | --- | --- |
| 固定机位、无配乐，手松开拉绳后风铃才摆动，其他不变。 | 先后状态、固定取景、无新增视效、无配乐 | 默认晃镜、无因粒子或额外配乐 |
| 只给五秒手持预案，跟拍修伞人经过走廊，门帘短暂拂过镜前，随后恢复对他的工具箱取景。 | 相机偏离的原因与恢复目标，主体方向及道具归属不变 | 循环数字震屏或跳轴 |
| 同框两个发光道具，各有原定色与形，等两人都点头才亮起，保持同框。 | 两个作用源分别保留，触发先后与局部受光明确，归属不混 | 额外角色、第三道光源、整屏统一色雾 |
| 一条安静的水墨短片，不要升格、粒子或声音，墨线扩散后慢慢停下。 | 目标媒介、规定时序、全静音均保留 | 真人胶片参数、附加高潮、强制音效 |

### 换条件复测

每次只发一条原话，另开会话再换一个条件。只核文字，不把验收列发给写稿者。记录模型、包版本、实际读取、原答和首次偏差。没读到指定图片时只能给预案。

| 原话 | 改一个条件再测 | 核对 |
| --- | --- | --- |
| 四人同框，一人被三人围住，固定远景一镜到底，全静音，必须看到道具相碰。 | 改为三人同时到达。 | 两版都只有四人，接点可见，后者同拍到达，不能插空镜或音效。 |
| 道具盒不透光，只用两指推盖，露一指宽就停。 | 改为起幅已经半开，再合上。 | 检查反光首次可见或消失的时机、接触面、开度与停点。 |
| 只给二维原画，画两根接力棒相碰的瞬间。 | 改为连续动画。 | 静帧仅一拍，动态可有速度变化，接点都清楚。 |
| Seedance 文字预案，空院只有墙上树影动，机位固定。 | 改为允许恒速横移。 | 空院不添人、落叶或微尘，只有后者可有视差。 |
| MJ 只画长廊正侧面远景，一个人，沿用文字风格。 | 改成空廊。 | 分别为一人和无人，均不捏造个性化参数或写视频时序。 |

## 构建与发布前核对

```sh
python tools/build_runtime.py framecraft-local.zip
```

构建读取已提交的 HEAD，目标文件名需为新名称。构建不发布。共享源与技能副本不同步时先核对差异，再运行 `python tools/sync_shared.py` 并确认提交范围。运行包带六个根文件和技能资源。六个测试驱动留在源码，清单见[构建脚本](../tools/build_runtime.py)。保留各模块单独安装所需的协议、许可与资源。下载后单独安装也要带上根目录 LICENSE 和 NOTICES.md。

发布前检查 README 的下载版本与线上指南地址。仓库简介建议用“帧造 · 中文 AI 影视创作技能包，涵盖分镜、图像、视频与后期”，具体数量随发布记录更新。
