# 研究依据（2026-12-14）

下列资料用于提取方法，文档内容是本skill重新组织的执行与评审规则，不声称已经部署或调用外部模型。

- Physically Based Rendering, 4th ed., [Area Lights](https://www.pbr-book.org/4ed/Light_Sources/Area_Lights), [Distant Lights](https://www.pbr-book.org/4ed/Light_Sources/Distant_Lights), [Surface Reflection](https://pbr-book.org/4ed/Radiometry%2C_Spectra%2C_and_Color/Surface_Reflection), [Reflection Models](https://www.pbr-book.org/4ed/Reflection_Models), [Light Transport I](https://www.pbr-book.org/4ed/Light_Transport_I_Surface_Reflection). 用于光源类型、半影、传播、方向性反射与材质响应的基本关系；本skill只做语义计划和观察，不运行PBRT。
- Bill Holshevnikoff, ARRI Lighting Handbook, 4th ed. (2016), [原版手册](https://www.arri.com/resource/blob/83996/409091c612f371b0c68b41d9dcb636db/arri-lighting-handbook-english-data.pdf)，查看了第5、13、16、17页画面及正文。借鉴光质、主补光的职责、漫反射/镜面/阴影及边缘关系；不把布光配方当作所有场景的硬要求。关于软硬光采用表观角尺寸与遮挡距离的物理解释，不机械套用物理尺寸。
- Zhang, Rao, Agrawala, IC-Light, ICLR 2025, [官方实现](https://github.com/lllyasviel/IC-Light), [论文入口](https://openreview.net/forum?id=u1cQYxRI1H)。借鉴保留固有属性、明确目标光照和前景/背景条件。未实际运行模型或宣称一致光传输约束由提示词实现。
- Sun et al., [Single Image Portrait Relighting](https://research.google/pubs/single-image-portrait-relighting/) (SIGGRAPH 2019). 借鉴输入人物与目标环境光分离；从单张普通图无法保证唯一反演真实光场。
- Pandey et al., [Total Relighting](https://research.google/pubs/total-relighting-learning-to-relight-portraits-for-background-replacement/) (SIGGRAPH 2021). 借鉴人物前景与目标环境的协调、漫反射和镜面表现、边界保持。
- Rao et al., [Lite2Relight](https://arxiv.org/abs/2407.10487) (SIGGRAPH 2024). 借鉴三维感、头部结构与光照控制分离；不宣称普通文字工具具备其三维表示。
- Blender Manual, [Toon BSDF](https://docs.blender.org/manual/en/3.0/render/shader_nodes/shader/toon.html). 借鉴卡通明暗表达的可控过渡，与摄影、风格化媒介区分；不宣称运行Blender。
- 用户现有最新 realistic-human-skin v3.0、realistic-photography v2.0 安装包：本轮直接读取其入口和组合协议，并核对摄影包 compose_contract.py 支持的 lighting、light_ledger 和 reference_source 字段。新skill保持独立，不修改原包。

v0.1范围：光场计划、视觉提示编译、重照明与参考迁移路径、组合接口及评审。实际模型执行效果、跨场景稳定性、视频、物理精度均待测试。

## v0.2 色调、颜色管理与AI流程补充（2026-12-14）

以下为本轮直接核对的公开资料和据此提取的规则，不声称部署、运行或复制其算法。用户提供的三条逻辑作为本轮设计需求（亮暗冷暖分离、光质/介质的色彩落点、曝光/彩度与密度的联合）。其中曝光与彩度不是普遍单调关系，因此改为条件化、可回溯的明度—彩度协同。

- Academy ACES 2: [Output Transforms](https://docs.acescentral.com/system-components/output-transforms/)、[Tone Mapping](https://docs.acescentral.com/system-components/output-transforms/technical-details/tone-mapping/)、[Chroma Compression](https://docs.acescentral.com/system-components/output-transforms/technical-details/chroma-compression/)。借鉴明度、色彩强度和色域的分离计算与联合呈现，高光过渡及暗部保护；不把某个变换的压缩当作普遍定律或创意配方。
- Academy ACES: [Input Transforms](https://docs.acescentral.com/system-components/input-transforms/)、[Look Transforms](https://docs.acescentral.com/system-components/look-transforms/)、[AMF Implementation Guide](https://docs.acescentral.com/amf/guides/implementation/)。借鉴输入解释、工作/创意处理与输出路径区分，避免重复LUT。
- Blackmagic Design [DaVinci Resolve Color](https://www.blackmagicdesign.com/products/davinciresolve/color)。借鉴可调亮度分区、局部颜色/曝光控制和示波器辅助评估；不宣称已建立Resolve节点工程。
- Blender [Color Management](https://docs.blender.org/manual/en/4.3/render/color_management.html)。借鉴场景线性与显示呈现区分、AgX对高曝光颜色的呈现行为；不是默认给所有风格套AgX。
- Midjourney [Version](https://docs.midjourney.com/hc/en-us/articles/32199405667853-Version)、[Edit Model](https://docs.midjourney.com/hc/en-us/articles/48495453462797-Edit-Model)、[Inspiration Images](https://docs.midjourney.com/hc/en-us/articles/32040250122381-Inspiration-Images)、[Style Reference](https://docs.midjourney.com/hc/en-us/articles/32180011136653-Style-Reference)。借鉴按版本区分新图与编辑、灵感与风格参考；实际运行参数仍需匹配当时模型。
- ComfyUI [Preprocessor and Frame Interpolation Workflows](https://blog.comfy.org/p/preprocessor-and-frame-interpolation)。借鉴线稿、深度、姿态、法线模块化分工，与生成和后期分开；未安装或运行工作流。

v0.2仍是研究候选；保留原双模式全部资源，新加16个回归计划与专业调色/AI执行说明。视觉、软件运行和动态均未验收。

## v0.3 研究扩展

本轮已完成深度研究报告的来源与落实范围集中在 v03-research（历史研究资料未随运行包提供）。新增的光源归属、联合分区、感知层、参考分解和动态状态均为语义控制；不声称运行外部论文方法。实际视觉回归待执行。

## 2026-12-26 视频跨景别主光与平光参考图补充

- [lixiaoxiao9888-create/happywan-director](https://github.com/lixiaoxiao9888-create/happywan-director/tree/52536a460d412cfd29f7d8f5f08a5503603f0dd7)（MIT，Copyright (c) 2026 漫剧老李）：参考跨景别唯一主光源锁（切特写不自动补面光）。
- [lixiaoxiao9888-create/forest-laoli-h3](https://github.com/lixiaoxiao9888-create/forest-laoli-h3/tree/b7618696e8fa699585842a0aeead87c64207fdaa)（MIT，Copyright (c) 2026 H3 Short-Drama Director contributors）：参考平光参考图进视频时的外形/空间/氛围三层分工判据，按帧造规范改为按题材触发，不强加烟雾或前景遮挡。
