# Framecraft Skills · 帧造

用中文描述画面，把想法、参考图或已有长提示整理成一份能直接使用的影视创作指令。首个公开预览版收录 **10 个 Agent Skills**，重点打磨真人摄影、角色选角和多图参考。

## 真实生图：原始简报 vs 按帧造整理

| 场景 | 原始简报 | 按帧造整理 |
| --- | --- | --- |
| 午后旧店门口 | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/shop-before.webp" alt="旧店门口两位白衬衫成人，原始简报" width="400"> | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/shop-after.webp" alt="两人前后站位，脸部反光更克制" width="400"> |
| 两个选角参考换到阴天渡轮 | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/ferry-before.webp" alt="两位参照演员已摆脱硬直射光，原始简报" width="400"> | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/ferry-after.webp" alt="两位演员和外套仍可区分，阴天灰调更克制" width="400"> |
| 保住蓝盒，只把环境变暖 | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/blue-before.webp" alt="保留蓝盒与原字，但出现室内陈设" width="400"> | <img src="https://raw.githubusercontent.com/Knight-ask-art/framecraft-skills/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/blue-after.webp" alt="保留蓝盒和原字，暖背景没有多添道具" width="400"> |

这不是三场全胜：原始版的门口人物视线分离更明确，渡轮两版都去掉了原照硬阳光，蓝盒两版都读得到原字。[查看逐组观察、原始参考、六条提示词和文件校验](https://github.com/Knight-ask-art/framecraft-skills/blob/f5d5be7c3b865c60b527f03d02595d871234dd5f/docs/visual-evidence/README.md)。同一内置渠道各取第一张，参考和画幅一致；未暴露后端版本或 seed，不等于严谨胜率，也不代表 Midjourney。

> 夏日下午，两个穿白衬衫的年轻人坐在旧店门口等人。她靠在他肩上，两个人刚注意到镜头。想要自然的青春胶片感，别把脸磨得像塑料。

可以从这一句开始。想换演员、只改眼睛，或者只想让人脸和现场光线融在一起，接着用日常语言说就行。

## 快速开始

1. [下载 v0.1.2 预览包](https://github.com/Knight-ask-art/framecraft-skills/releases/tag/v0.1.2) 并解压，或克隆本仓库。
2. 用能读取项目指令的助手打开仓库，先读 [AGENTS.md](AGENTS.md)。也可以把 [skills](skills) 下选中的完整子目录复制到宿主的技能目录，保留 SKILL.md、references、scripts 和 assets 的相对位置。已有同名模块时先备份。
3. 第一次可直接说“先只给提示词，别出图”。单独安装时，真人摄影建议同时装人物和摄影模块。指定平台时再装对应的模型模块。

技能包提供创作方法和辅助脚本。实际生成需要宿主具备对应的图像或视频能力。没有图像输入功能时只能给出文字近似方案。仓库不带 API 密钥，不配置付费渠道，也不会在安装时发出生成请求。

## 先试这几句

| 想改什么 | 可以直接说 |
| --- | --- |
| 只去胶感 | 保留同一个人和妆容。脸上的反光像一层蜡，只修这一点，暗侧别补亮。 |
| 自己定长相 | 男生的眼形稍微拉长，下颌保持原样。女生、机位和光线都别动。 |
| 从多张合照选人 | 图一只取右边女生，图二只取左边男生。两个人换到阴天的渡轮上，别带过来原来的阳光。 |
| 接手长提示 | 保留原稿的服装、位置和对白，检查互相冲突的要求，最后只给我一份可复制的版本。 |
| 借参考片 | 只借这段视频的运镜和剪辑节奏，故事换成夜班便利店。 |

真人默认尊重创作者决定的长相。先看脸部结构、表情与现场光，再决定需要多少皮肤细节。保留自然的区域差异，避免统一磨皮、无来源的面部补光和刻意加痘。插画与风格化 CG 沿用目标媒介。

## 模块

| 技能 | 用途 |
| --- | --- |
| [人物真人化](skills/realistic-human-skin/SKILL.md) | 选角、去塑料感、参考图分工、局部修脸与身份保护 |
| [写实摄影](skills/realistic-photography/SKILL.md) | 机位、曝光、焦点、生活照与胶片质感 |
| [光影设计](skills/lighting-design/SKILL.md) | 布光、色调、材质响应和重照明边界 |
| [中性概念线稿](skills/clean-concept-lineart/SKILL.md) | 空间布局、人物站位、动作设计与场景线稿 |
| [视觉风格库](skills/visual-style-library/SKILL.md) | [下载后本地打开色卡页](skills/visual-style-library/index.html)，选配色与渐变 |
| [图片反推](skills/image-prompt-reverse/SKILL.md) | 反推提示、借画风、对照片返工 |
| [Sunburst](skills/gpt-image-26-sunburst/SKILL.md) | 整理图像需求、参考职责与编辑保护项 |
| [Midjourney](skills/midjourney-v9/SKILL.md) | 提示词、参考用途、用户提供的风格码与参数检查 |
| [H3 单片段](skills/tudou-single-h3/SKILL.md) | 对白、表演、声音和运镜的时间线 |
| [视频反推](skills/video-prompt-reverse/SKILL.md) | 抽帧、分镜取证、转写镜头与回片修订 |

## 依赖与边界

- 阅读技能和编写提示词无需运行脚本。辅助脚本按模块选择使用，开发验证采用 Python 3.13。只运行随包工具时，在根目录执行 `python -m pip install -r requirements.txt`。读图、制卡用 Pillow，交接包的 JSON Schema 校验用 jsonschema。视频抽帧另需系统提供 FFmpeg 和 ffprobe。执行外部命令前请检查配置和输入。
- 真人双人照做过小规模 Sunburst 探索。多张合照可能互相影响，换景后可能残留原姿势或光线。修脸时请从认可的原图开始，逐人检查。没有验证跨题材稳定胜出或精确锁脸。
- 平台功能以实际可用界面为准。历史参数表与实验文档仅供查阅。本版不附历史回归原图、第三方风格码汇编和许可待核实的模块。历史研究工具与实验素材已移出本运行包。

## 来源与许可

各模块独立保留来源说明与适用许可，详见 [NOTICES.md](NOTICES.md)。自研部分采用 GPLv3，第三方代码保留原许可与署名，见根目录 LICENSE。

## 运行验证

以下命令仅在源码仓库根目录执行。用 Python 3.13 运行 `python -m pip install -r requirements-dev.txt`（含运行依赖和测试元数据用的 PyYAML），然后执行 `python -m unittest discover -s tests -v`。知识库、帮助命令、协议缺省字段、源码换行哈希与色卡像素均有回归用例。源码同步使用 python tools/sync_shared.py，CI 以 --check 模式校验两端一致。两个结构化合约没有自动桥接，普通联合创作以自然语言交接。旧版图像实验只保存在 Git 历史与本地开发区。
