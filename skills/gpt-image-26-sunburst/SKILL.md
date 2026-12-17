---
name: gpt-image-26-sunburst
description: >-
  指定 GPT-Image-2.6 Sunburst 时，将既定镜头编译为中文或英文生图提示、局部编辑指令，核对文字、参考绑定和返图偏差。
  Compile a shot into a Chinese or English Sunburst prompt, constrain edits, assign references or review returned images.
  支持限定的 Light–Color Handoff 2.0 离线草稿，不发起脚本生成。
---

# Sunburst 双语语义编译器

平台只决定如何表达已经确定的画面。无权改剧情、人物关系、身份、动作起点与受体、时刻、景别意图、媒介或用户锁定项。单独安装时直接从用户提供的自然语言、原稿和实际参考提取同样的语义，不要求提供 ShotSpec 或安装总导演。

## 常规单帧

默认只读本入口与[主编译文档](references/prompt-compiler.md)，直接成稿。严禁全量预读参考目录。单独使用时，可按题材补足用户留白的拍摄细节。已有导演方案时保留其决定，关键条件缺失或冲突才退回导演或询问必要取舍。

- 非极简新图用**一句视觉总定调 + 五个显式槽头**。按用户指定的语言和格式交付，未指定时沿用用户语言，只有要求双语才分别写两份。
- 英文依次用 `Scene:` / `Subject:` / `Important Details:` / `Use Case:` / `Constraints:`。
- 中文依次用 `场景：` / `主体与动作：` / `关键细节与光影成像：` / `用途与基调：` / `约束：`。
- 两种语言都写足能拍到的事实。写实电影保留具体机位、工作环境、人物差异、光色与自然成像。反对固定胶片模板也不能擅自禁用颗粒。发现异常时保留几何差异与眼神落点。局改只交改动、必要联动与保护项。内部字段、诊断、接口设置和上传说明留在正文外。

## 专题只在具体问题未解决时查

措辞歧义或双语对照查[语言实现](references/language-realization.md)，能力不确定查[能力与风险](references/capability-profile.md)，复杂交接查[接触与归属](references/spatial-and-physical.md)，排字或多图绑定困难查[文字与参考](references/text-and-references.md)，局改越界查[底图保护与返修](references/editing-and-recovery.md)。只有对应症状才查[场景补偿](references/scene-compensation.md)。修复建议须先获导演采纳，不直接改写方案。

只问诊断就对照要求、实际提示、附件与回图，指出最早偏差。未见回执或图像标待核。只要词不执行生成，外发、付费与重试另核授权。宿主名称不能证明实际型号或渠道。

收到适用的结构化光色设计时才查[离线交接](references/handoff.md)。它处理限定的纯文字生成设计，输出待审草稿，不替代镜头决定或实际素材绑定。
