---
name: lighting-design
description: >-
  开放式光影、色调与视觉材质辅助 Skill。用于光色设计、参考图反解及迁移、重照明、调色、滤镜视觉效果、环境、人像、产品、建筑、插画、水墨、动漫、线稿、平面设计、3D 与视频。统一光源光场、外观色调、材质与表面状态、滤镜成像、参与介质、视觉感知及参考迁移知识；按当前媒介、区域、权限与证据检索和组合。与任意主创作 Skill 协作或独立分析设计；经 Light–Color Handoff 2.0 交接独立生图模型 Skill，保留用户主体、构图、身份、结构及媒介，不接管模型专属编译和执行，不默认电影感、滤镜、写实化或改变固有色。
---

# 光影与色调

按用户媒介与授权确定改动范围。仅调色时保留现场光向与投影；重照明才重新设计光源。多人先看遮挡者与受光面，脸与耳颈沿同一光场响应。

先确定视觉重心，再选择入射方向、光源表观大小、明暗比例、反射与局部色。区分固有颜色和照明造成的颜色。材质响应与表面状态一起处理，勿把局部湿亮扩散到整幅画。

按需读取[环境](references/environment-depth.md)、[人物](references/human-depth.md)、[媒介](references/style-modes.md)。用 scripts/knowledge_base.py --help 查阅当前知识库工具。普通任务交付自然语言；严格交接使用 scripts/handoff_contract.py --help。

知识库用 `search` 查候选、`get` 看条目、`recipe` 看组合；用 `validate-catalog` 检查目录一致性。按[知识库检索指南](references/knowledge-system.md)限定场景、媒介和权限。遇到跨灯肤色、镜头匹配、品牌本色、画面导出色差或文字被烟雾抢走，读[色彩工作流](references/color-workflows.md)再给局部可验收的方案。命中不等于已观察或已授权，本包不提供图谱编译或审核。

用户说“加滤镜”“灯柔一点”，先按[滤镜取舍](references/knowledge-system.md#滤镜取舍)区分布光、调色和亮边效果。能用原光解决就不硬套；保护区无法避开就不加。只把获准的可见变化写进成品词。

遇到日光与实景灯串色、逆光曝光、相机条带、多机混剪、跨时补拍、HDR 转 SDR、印刷或动画保色，按[生产诊断矩阵](references/production-diagnostics.md)用 `diagnose` 给出欠缺证据、保护项和对照办法。只有具备相应证据及授权，才提供限定的修改建议；不改素材或生成。

结构化 Handoff 与人物的 claims 合约各有范围。Handoff 对光影关系与输入职责负责，claims 用于同场景设计合并。二者没有自动转换器，不能将一个 JSON 当成另一个输入。由协调助手从已选设计提取自然语言，若用户要求机器可验证转换，则说明尚未支持。

[方法来源](references/sources.md)。脚本校验不代表视觉效果通过。
