# 外部图库与范围

原姿势、服装和人像图库作者为ギア（@giaaibusi），中文整理 Anhao。对接 [anhao/ai-pose-gallery-zh 固定版本](https://github.com/anhao/ai-pose-gallery-zh/tree/6d432c1c36c50c3f388bb00c2814dd6e7665ac30) 的 [skills 目录](https://github.com/anhao/ai-pose-gallery-zh/tree/6d432c1c36c50c3f388bb00c2814dd6e7665ac30/skills)。上游代码 [MIT](https://github.com/anhao/ai-pose-gallery-zh/blob/6d432c1c36c50c3f388bb00c2814dd6e7665ac30/LICENSE) 标注 Copyright (c) 2026 Anhao。[上游说明](https://github.com/anhao/ai-pose-gallery-zh/blob/6d432c1c36c50c3f388bb00c2814dd6e7665ac30/README.md) 区分工程代码和素材，相关技能另列个人参考限制。图片与数据的商业使用、再分发许可未核实。帧造独立实现查询与交接，不复制技能原文、程序、CSV 或图片，不安装上游工作台和插件。

| 查询 | 上游目录 | 可查记录 |
|---|---|---|
| full | pose-reference-standard | 73 个动作 × 5 个视角 |
| upper | pose-reference-upper | 仅“可爱系”25 个手势 × 5 个视角 |
| costume | costume-reference | 1,068 套，含四季、礼服和度假 |
| portrait | portrait-reference | 1,499 条，样本集中于年轻东亚女性，避免泛化为通用选角库 |

每条姿势另有同名深度图，不重复计数。上半身原目录含其他类别，检索时只放行指定分类，完整编号也遵循相同规则。不读取成人专库、双人库、全姿势合库、CharaDB 或其他来源。分类过滤不能代替实际读图审核。

本地仓库按 `skills/<上游目录>/references/catalog.csv` 及 `img/` 读取。仅备有单份 CSV 时可命名为 `<上游目录>.csv`，例如 `costume-reference.csv`。无本地图时返回原图链接，除非显式取图，否则本地查询不联网。`--online` 和 `--fetch` 分别访问 GitHub 原始文件服务的固定目录和选中图片，不发送搜索词或个人素材。更新版本时重新核查来源、分类、路径、摘要与样图。
