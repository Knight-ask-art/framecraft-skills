# 来源与改编范围

2026-12-17，本目录参考下列开源仓库的方法与结构，以中文按帧造规则独立重写与调整；未整份复制上游源文件，未复制英文成品提示词模板、编号标签体系、脚本、配置文件或图片视频素材。上游许可仅适用于其原始内容，不表示原作者对本目录的认可或背书。

## 方法与结构参考

- [zhouwei713/facial-expression-prompting](https://github.com/zhouwei713/facial-expression-prompting/tree/a3236cc9b8972ce3dab998c438bfbb51542a411b) · MIT · Copyright (c) 2026 zhouwei713 · [LICENSE](https://github.com/zhouwei713/facial-expression-prompting/blob/a3236cc9b8972ce3dab998c438bfbb51542a411b/LICENSE)（参考 `SKILL.md` 与 `references/facial-action-language.md`、`performance-camera-language.md`、`performance-recipes.md` 的由内而外表演因果链、面部解剖微动作与强度控制方法、纯表演区块插入思路，以及静态图截取情绪瞬间与常见崩坏纠偏方向；去除英文成品模板、动作单元编号标签与固定秒数配方，改写为帧造自然语言规则）
- [jijiutong/ai-visual-director](https://github.com/jijiutong/ai-visual-director/tree/b47f664ca00c50539c5365109e9360f82170972d) · MIT · Copyright (c) 2026 AI Visual Director Contributors · [LICENSE](https://github.com/jijiutong/ai-visual-director/blob/b47f664ca00c50539c5365109e9360f82170972d/LICENSE)（参考 `knowledge/directing-performance.md`、`knowledge/micro-expressions.md`、`knowledge/body-language.md`、`knowledge/dialogue-rhythm.md`、`knowledge/emotion-curves.md` 中视线设计、听者反应、停顿与呼吸节奏、手部与肩颈动作、情绪递进与克制释放的思路；未采用其编号速查格式与固定时长／镜数配比表）
- [liangdabiao/kling-extreme-performance](https://github.com/liangdabiao/kling-extreme-performance/tree/4679720ea26178937171f54cf13eacb01e1b9e30) · MIT · Copyright (c) 2026 FS Design · [LICENSE](https://github.com/liangdabiao/kling-extreme-performance/blob/4679720ea26178937171f54cf13eacb01e1b9e30/LICENSE)（参考多层微表情逐级放大、受限发声姿态与喜剧急停冷场的方法，去平台化后独立重写为按需选项；未复制上游提示词或案例）

## 独立编写部分

- 静态单帧高张力瞬间截取、视频单镜表演弧线组织方式与题材／媒介表演刻度表，结合帧造创作原则独立编写。
- 首帧图生视频的起点核对（可见朝向、眼口初始状态、遮挡与入画边界）、不强行大幅转头暴露未知侧脸、眨眼与呼吸不套固定周期、身份漂移防护等，按独立洁净室常识编写，不取自任何许可待核仓库文本。
- 协作分工、纯表演区块交付方式与排障表按帧造现有模块边界独立编写。

## 范围说明

- 未整份复制上游源文件，未复制英文或日文成品提示词模板、编号标签库、脚本、参考图或样片；九步因果链、分区微动作方向等由所列上游方法改编。
- 本目录不绑定任何生成平台语法与参数；指定平台时的最终编译交给 `$tudou-single-h3`、`$seedance-director`、`$kling-video` 等对应视频模块。
- 编写时未使用生成工具对本目录所述表演方法做对照实测；文中的验收要点与检查表是可复测的待验项目，不是实测胜率或已出图证明。
