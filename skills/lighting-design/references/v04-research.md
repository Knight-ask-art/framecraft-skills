# v0.4 研究落地与来源

依据本对话 2026-12-14 的深度研究报告《Lighting & Color Design v0.4 开发前深度研究：从“光色设计”升级为“参考反解—关系迁移—验证再生”》。报告提供了研究方向与图例，不提供实际 v0.4 生成通过证明。保留 v0.3 原文件、LCS 和验证规则；新增核心层而非替换。本文所列链接来自报告；不声称本轮安装了外部模型或软件。

| 来源 | 采用的架构决定 | 未实现的外部能力 |
|---|---|---|
| [TransLight, ICML 2026](https://proceedings.mlr.press/v306/li26ka.html) | 内容与复杂光效解耦；签名与目标映射分别保存 | 未运行其训练模型、生成式解耦或特定控制网络 |
| [LumiNet, CVPR 2025](https://openaccess.thecvf.com/content/CVPR2025/html/Xing_LumiNet_Latent_Intrinsics_Meets_Diffusion_Models_for_Indoor_Scene_Relighting_CVPR_2025_paper.html)；[LightLab](https://research.google/pubs/lightlab-controlling-light-sources-in-images-with-diffusion-models/) | 跨室内几何重解、目标灯源归属 | 未执行 latent intrinsics 或参数重照明模型 |
| [Total Relighting](https://research.google/pubs/total-relighting-learning-to-relight-portraits-for-background-replacement/)；[SwitchLight](https://openaccess.thecvf.com/content/CVPR2024/html/Kim_SwitchLight_Co-design_of_Physics-driven_Architecture_and_Pre-training_Framework_for_Human_CVPR_2024_paper.html) | 物体固有色、光照及反射区分；人类模式保留皮肤个体差异 | 未恢复真实 albedo、法线、粗糙度或 HDRI |
| [LineArt, CVPR 2025](https://openaccess.thecvf.com/content/CVPR2025/html/Wang_LineArt_A_Knowledge-guided_Training-free_High-quality_Appearance_Transfer_for_Design_Drawing_CVPR_2025_paper.html)；[T2I-Adapter](https://github.com/TencentARC/T2I-Adapter) | 结构条件独立；明暗形体和表层色彩分离 | 未运行论文管线或 ComfyUI 模型 |
| [CIECAM16](https://www.cie.co.at/publications/cie-2016-colour-appearance-model-colour-management-systems-ciecam16)；[JzAzBz](https://library.imaging.org/cic/articles/25/1/art00043)；[ACES tone mapping](https://docs.acescentral.com/system-components/output-transforms/technical-details/tone-mapping/)；[ACES gamut compression](https://docs.acescentral.com/system-components/output-transforms/technical-details/gamut-compression/) | 视觉色貌、明度、彩度、输出和观看条件分离 | 未内置 CAM16/JzAzBz/ACES 数值计算；只实现可选的 SDR 相对 sRGB/OKLab 统计 |
| [Resolve Color](https://www.blackmagicdesign.com/products/davinciresolve/color)；[OpenColorIO](https://opencolorio.org/) | 亮度与语义空间联合区，专业调色与输出路径 | 未运行 Resolve/OCIO 管线 |
| [Midjourney Style Reference](https://docs.midjourney.com/hc/en-us/articles/32180011136653-Style-Reference)；[Version](https://docs.midjourney.com/hc/en-us/articles/32199405667853-Version)；[ComfyUI FIBO](https://docs.comfy.org/tutorials/partner-nodes/bria/fibo)；[IC-Light](https://github.com/lllyasviel/IC-Light) | 模型能力与参考角色分开；根据当前工具实际能力选择是否绑定参考 | 未运行 MJ、FIBO 或 IC-Light；不能把 --sref 当物理控制 |
| [ASC Blade Runner 2049](https://theasc.com/article/uncanny-valley-blade-runner-2049/)；[Met Open Access](https://www.metmuseum.org/hubs/open-access) | 布光与色调协同；图像出处及许可约束 | 外部图像仅链接，不打包，不声称生成对照已经完成 |

## 实现顺序
P0：默认一图快速反解（助手视觉分析）；独立 signature；transfer contract 目标 LCS 与权限校验；排除参考内容及真实绑定计划；再生评审与防退化。P1：可选 SDR 数值证据、源图与区域证据记录、两组实际 AI 参考+六个目标方案、双模式矩阵。后续验证：真实输出的四基线/消融/盲评、真实 MJ/ComfyUI/Resolve、视频、更多有授权摄影/插画图谱与复杂条件。只有实际完成项目才称验证。所有历史知识为按需加载，不把整套历史案例传入生图工具。
