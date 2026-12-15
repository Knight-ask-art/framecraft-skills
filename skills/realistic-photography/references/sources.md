# 来源、边界与版本

本 Skill 为独立原创摄影工作流 v2.0，并非原人物真人化视频的逐字提取或 v2.0 的覆盖升级。设计动机来自本项目先前的自然光人像测试及用户提供的真实自拍对照；这些可见观察用于总结摄影控制规则，未复制、内置或持久保存自拍照片。人物真人化 v2.0 仍由原包负责。

## 摄影原理参考

以下来源用于核对原理；配方、路由、质量门禁、组合协议及回归用例为本 Skill 的工程化设计，并非来源提供的现成 AI 提示词。相机实际表现因器材、场景和处理流程而异。

- Cambridge in Colour, Understanding Camera Lenses: https://www.cambridgeincolour.com/tutorials/camera-lenses.htm — 视场、机位与透视关系。
- Cambridge in Colour, Understanding Camera Exposure: https://www.cambridgeincolour.com/tutorials/camera-exposure.htm — 光圈、快门与 ISO 的摄影取舍。
- Cambridge in Colour, Understanding Depth of Field: https://www.cambridgeincolour.com/tutorials/depth-of-field.htm — 焦点、距离与渐进式景深。
- Cambridge in Colour, Introduction to Portrait Lighting: https://www.cambridgeincolour.com/tutorials/portrait-lighting.htm — 光源角尺寸与阴影软硬。
- Cambridge in Colour, Making the Most of Natural Light: https://www.cambridgeincolour.com/tutorials/natural-light-photography.htm — 直射、天空漫射和反射光的结合。
- Cambridge in Colour, Understanding White Balance: https://www.cambridgeincolour.com/tutorials/white-balance.htm — 色温与混合光处理。
- Google Research, Hasinoff et al., Burst photography for high dynamic range and low-light imaging on mobile cameras (2016): https://research.google/pubs/burst-photography-for-high-dynamic-range-and-low-light-imaging-on-mobile-cameras/ — 多帧合成的降噪和动态范围思路，不代表所有手机模式。
- Adobe Camera Raw, Make color and tonal adjustments: https://helpx.adobe.com/camera-raw/desktop/using/make-color-tonal-adjustments-camera.html — 色调、直方图和裁切判断；不要求生图工具真实支持 Adobe 控件。

## 版本与验证边界

v1.0：定义八层成像控制、七道门禁、参考风格提取、独立摄影配置、主题配方及与 realistic-human-skin v2.0 的交接。此版本为可安装的指令型 Skill；不包含摄影渲染引擎、特定品牌 ISP、可执行 LUT 或真实相机仿真代码。无需额外第三方连接器，但生成/编辑需要运行环境支持相应工具。回归用例为后续媒体测试计划，不保证所有模型按提示词精确执行。来源只用于摄影原理，不将视觉效果描述为物理模拟结果。

## v2.0 新增依据与开发记录

- Liba et al., Handheld Mobile Photography in Very Low Light (ACM TOG, 2019): https://research.google/pubs/handheld-mobile-photography-in-very-low-light/ — 根据运动估计安排曝光和帧数，处理合成、低照度白平衡与夜间色调。该研究不是任何指定手机全部模式的算法说明。
- Google Research, HDR+ (Hasinoff et al., 2016): 上方论文的相同曝光 RAW 帧合并例证，用于区分单帧、同曝光合并与其他 HDR 策略，不能假定所有手机都采用曝光包围。
- Amateur Photographer, Best smartphone for selfies – selfie camera test: https://amateurphotographer.com/buying-advice/best-smartphone-for-selfies-selfie-camera-test/ — 同一评测作者比较多款手机在日光、弱光无闪光、闪光及人工光等情况下的可见自拍效果；非实验室测试，不能泛化为固定设备缺陷。用于弱光参考校准，不直接复制照片或人物身份。

v2.0：根据 v1.0 的一次实际雨夜便利店自拍及事后对照分析，增加拍摄意图、场景语义、材质交互、光源账本、曝光预算、传感器/ISP/多帧处理约束、区域细节预算、实拍校准及因果门禁。保留全部原有题材/配置与组合协议。本次重新查阅上述计算摄影论文摘要及自拍测试内容，技术原理与工程化规则明确区分。未找到完全匹配的同条件自拍；案例只保留视觉观察和假设。v2.0 是指令型工作流，尚未进行新版本图像生成或跨模型视觉验证；回归列表不是实测结果。

## 2026-12-14 复核补充
- Amy Davies, 2024-07-05, 上述自拍测试：已实际查看 iPhone 15 Pro Max low light no flash、artificial light no flash，Galaxy S24 Ultra low light no flash。对照前摄在较暗室内的区域细节与光向；不假定雨夜模式。
- Julien, Kyoto wet street, https://unsplash.com/photos/7-eleven-convenience-store-illuminated-at-night-on-a-wet-street-g7dzrBKuX3M （2026-06-25 发布，Panasonic DC-S5M2）。环境/反射候选参考，非前摄；页面可访问，原图链接本次不可访问。
- Wiki.cullin, Osaka 7-Eleven, https://commons.wikimedia.org/wiki/File:7-Eleven_convenience_store_at_night_in_Osaka,_Japan.jpg （2025-12-28 拍摄，iPhone 14 Plus，CC0；页面元数据载明自动曝光和未闪光）。环境几何/夜景候选参考；非已确认雨天前摄，图片链接本次不可访问。

## 2026-12-14 框架复核

本轮直接查阅官方IP-Adapter/ControlNet文档、InstantID、IC-Light、CodeFormer作者项目，以及BFL生成、单图与多参考编辑指南。来源链接、实际能力、借鉴方式与不可迁移项统一见 [框架依据](framework.md)。采用职责分离、操作路由、显式输入与有针对性的编辑；未安装或实测这些外部模型，不声称替换了当前生图引擎。
