# 来源与改编范围

2026-12-17，本目录参考下列两个 MIT 开源仓库的方法与结构，以中文按帧造规则重新编写与调整（走位优先、人际四区、权力几何、单镜选型与多镜强度曲线、诊断序等由所列上游改编并重写）；未整份复制上游源文件，未复制英文成品提示词模板、代码脚本或图片素材；本目录不包含任何非商用或 AGPL 仓库内容。上游许可仅适用于其原始内容，不表示原作者对本目录的认可或背书。

## 方法与结构参考

- [wuwangzhang1216/DirectorSKILL](https://github.com/wuwangzhang1216/DirectorSKILL/tree/c65ae0d14457053efb1e354c7e7f7e120d97fad1) · MIT · Copyright (c) 2026 wangzhang-wu · [LICENSE](https://github.com/wuwangzhang1216/DirectorSKILL/blob/c65ae0d14457053efb1e354c7e7f7e120d97fad1/LICENSE)（参考 `references/blocking-and-staging.md` 的走位先于构图、人际距离四区与距离变化的叙事作用、权力几何九法、视线引导、前景纵深、出入画与典型调度几何结构，以及 `references/cinematic-language.md` 的轴线、景别与画幅衔接思路；全部改写为中文自然语言，未采用其平台适配与视频参数内容）
- [TimTsung/cinematic-composition-skill](https://github.com/TimTsung/cinematic-composition-skill/tree/b80f6e25f8ea32f153a10981ca782045137122df) · MIT · Copyright (c) 2026 TimTsung · [LICENSE](https://github.com/TimTsung/cinematic-composition-skill/blob/b80f6e25f8ea32f153a10981ca782045137122df/LICENSE)（参考 `cinematic-composition/SKILL.md` 的“一个主构图加至多一层辅助、单镜 ≤3 技法”选型原则、`cinematic-composition/references/07-film-theory.md` 的视觉强度曲线、景别阶梯、轴线与场面调度理论，以及 `cinematic-composition/references/09-qc-repair.md` 的固定诊断顺序；未搬入任何生成模型公式、平台适配或英文模板）
- [lixiaoxiao9888-create/happywan-director](https://github.com/lixiaoxiao9888-create/happywan-director/tree/52536a460d412cfd29f7d8f5f08a5503603f0dd7) · MIT · Copyright (c) 2026 漫剧老李 (lixiaoxiao9888-create) · [LICENSE](https://github.com/lixiaoxiao9888-create/happywan-director/blob/52536a460d412cfd29f7d8f5f08a5503603f0dd7/LICENSE)（2026-12-26 参考 `references/blocking-and-spatial.md` 的位移先于特写、同侧纵深避过肩、手部大特写交代另一只手去向、禁借同类核心家具作前景、后景配角错峰反应与段首单一方位权威方法，独立改写进通用场面调度，未搬入平台固定机位配额或提示模板）

## 独立编写部分

- 反常构图意图保护（中心对称、故意失衡、拥挤压迫、大面积留白、人物背对）、横竖屏（16:9 ↔ 9:16 ↔ 2.39:1）改画幅重心重构、双人靠肩/叠手/手持小物时的遮挡归属与支撑检查、优先用相对空间关系描述而非写死归一化像素坐标、只改构图不改画风/人脸/服装/光色等规则，为独立洁净室编写，基于公开摄影与场面调度常识，不取自上述仓库或任何待核许可的本地旧文件。

## 范围说明

- 未整份复制上游源文件，未复制英文成品提示词模板、脚本、参考图或样片；未纳入任何特定生成平台的语法、参数或模型适配公式。
- 本目录不绑定任何生成平台语法与参数；指定平台时的最终编译交给对应模型模块。
- 编写时未使用生成工具对本目录所述构图做对照实测；文中的验收要点是可复测的待验项目，不是实测胜率或已出图证明。

## 2026-12-30 补充方法参考

- [62656456/ai-film-skills（Open Film Skills）](https://github.com/62656456/ai-film-skills/tree/5fda5740853969c3dcb690b5b386dd1acc4c5f02) · Apache-2.0 · [LICENSE](https://github.com/62656456/ai-film-skills/blob/5fda5740853969c3dcb690b5b386dd1acc4c5f02/LICENSE)。参考实验白模的检查边界、时间轴对应与失败记录方法，独立写作《多镜节奏与诊断》的可选连续空间预演一节与原创车站示例。未采用源码、原文模板、素材、第三方媒体、平台适配、动作后端或软件依赖；未声称 Framecraft 已有三维执行器或白模收益实测结果。
