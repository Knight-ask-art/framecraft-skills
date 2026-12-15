# v0.3 深度研究落实记录

本轮基于会话中已完成的 Lighting & Color v0.3 深度研究报告，以及实际恢复并核对的 v0.2 15 文件安装包。保留旧知识与36项设计回归；将旧七步改为统一语义状态及四条任务路径。以下是研究转化到本版的范围，不声称重新运行了原论文实验。

| 研究机制 | 当前实现 | 未实现/验证 |
|---|---|---|
| 统一光色状态 | JSON结构、状态校验、当前提示编译 | 真实光传输求解 |
| 光源归属/材质响应 | 光源ID、间接源依赖、区域归属、影响复核；扩充光学与材质规则 | 从单图恢复真实光谱、BRDF或法线 |
| 空间×语义×明度 | 区域选择器、来源、响应、色彩、过渡、锚点 | 像素级分割和自动蒙版 |
| 感知呈现 | 观看条件、密度、适应和输出字段、条件化规则 | CAM16/JzAzBz 数值计算及ACES真实变换 |
| 参考分解 | 实际源、身份、结构、照明、色调、风格、比较分工；比较图排除出生成输入 | 模型对不同参考的硬解耦 |
| 工具适配 | 生成/编辑/迁移/后期计划及能力预检 | 外部模型部署、软件运行和图像验收 |
| 时间状态 | 世界灯位、事件与连续性字段，视频门禁 | 视频生成、时序指标实测 |
| 防退化 | 真实文件哈希、人工证据记录和不自动晋级 | 自动视觉质量判定 |

两主模式专项扩充：environment-depth.md 与 human-depth.md；自然写实、电影、动漫、插画、线稿等仍是独立风格/媒介，不新增主模式。原人物真人化和写实摄影包不修改。光色交接只使用其已知支持的接口，不把LCS新字段冒充兼容字段。

## 主要研究来源（来自已完成研究报告，供按需核对）

- ACES 2 [Output Transforms](https://docs.acescentral.com/system-components/output-transforms/)、[Tone Mapping](https://docs.acescentral.com/system-components/output-transforms/technical-details/tone-mapping/)、[Gamut Compression](https://docs.acescentral.com/system-components/output-transforms/technical-details/gamut-compression/)。启发输入/工作/输出、明度、色度与色域分工，不复制算法。
- [OpenColorIO](https://opencolorio.org/) 与 [ARRI HDR FAQ](https://www.arri.com/en/learn/image-science/hdr-faq)。用于输出管理、观看条件和trim的计划依据。
- CIE [CIECAM16](https://www.cie.co.at/publications/cie-2016-colour-appearance-model-colour-management-systems-ciecam16)；Safdar等 [JzAzBz](https://pubmed.ncbi.nlm.nih.gov/28788944/)。用于区分适应与HDR感知空间，不将两者当固定滤镜或已部署计算。
- Blackmagic [DaVinci Resolve Color](https://www.blackmagicdesign.com/products/davinciresolve/color)。分区曝光、色彩、局部窗口与选择的生产实践参考。
- Google Research [Total Relighting](https://research.google/pubs/total-relighting-learning-to-relight-portraits-for-background-replacement/)、[LightLab](https://research.google/pubs/lightlab-controlling-light-sources-in-images-with-diffusion-models/)；[IC-Light](https://github.com/lllyasviel/IC-Light)、[PIXLRelight](https://mlfarinha.github.io/pixl-relight/)、[IRIS](https://irisldr.github.io/)、[Physically Controllable Relighting](https://arxiv.org/abs/2508.05626)。光源/材料/几何分解、可控重照明；单图近似不是唯一真实解。
- [ControlNet](https://github.com/lllyasviel/ControlNet)、[T2I-Adapter](https://github.com/TencentARC/T2I-Adapter)、[ComfyUI 文档](https://docs.comfy.org/)、[Midjourney Style Reference](https://docs.midjourney.com/hc/en-us/articles/32180011136653-Style-Reference)。实际工具能力依版本、模型和安装情况；参考风格不是灯光rig。
- [LightCrafter](https://zixinguo.me/lightcrafter/)、[Lux Post Facto](https://mlanthology.org/cvpr/2025/mei2025cvpr-lux/)、[ColorVideoVDP](https://www.cst.cam.ac.uk/research/rainbow/projects/colorvideovdp/)。时间一致性和感知差异评价启发，不声称执行模型或指标。

可实施性：当前实际可执行的是标准库状态、编译、依赖、记录检查。一般生图由对应真实工具完成；专业光色算法及可控重照明模型需实际环境。本版任何图像或视频质量均须真实测试后才能判断。
