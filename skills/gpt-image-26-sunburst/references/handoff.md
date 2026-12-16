# Light–Color Handoff 2.0：文字草稿与校验分开

在独立 Sunburst 技能目录，用已分发的合成茶具样例复跑（Python、jsonschema 4.x）：

~~~sh
python scripts/sunburst_handoff.py assets/handoff-v2/examples/handoff.json
~~~

`draft_only` 输出 `text`、原设计摘要 ID 和逐项 `coverage`。只将 `text` 作为待审场景草稿，保留原句、逐条关系、偏好强弱和保护项。检查当前意图与约束互不冲突、背景无多余文字、观察与设计未混淆，再由人决定是否采用；不把检查字段送进画面。示例不是实际请求，脚本不读取宿主原话示例，也不向外传图。

支持通过摘要核验的 `operation` 与 `logical_path` 同为 `generate`、有非空场景描述、无图像参照的设计。数值色彩、非文字能力、区域绑定、对比要求和未知扩展均转人工，因果依赖由原合同检查。编辑、分析和参考任务不降级为文生图；按[参考职责](text-and-references.md)和[返修边界](editing-and-recovery.md)核实源图和工具后另行处理。

若已有**独立且符合本次任务**的能力声明，可追加 `--capability CAPABILITY.json`。要求 `compiler_id=gpt-image-26-sunburst`、`model=gpt-image-2.6-sunburst`、文字能力为真且摘要对应。自带的 capability 示例属于另一个合成编译器，不得替换其标识冒充真实证据。输出的 `receipt` 可与本文本在 `scripts/handoff_contract.py check-compile` 重验（按 UTF-8 写出 `text` 原值，不另加换行）。`compiled_pending_review` 仅说明声明可对应；不验证模型身份、语义、授权、执行或视觉效果。没有能力记录时不虚构回执。

若已从原始简报手动确认某类色偏、双人表演或无源补光风险，可传 `--scene-compensation NOTES.json`。按[补偿表与可运行示例](scene-compensation.md)填写。这只产生独立的 `scene_compensation` 提案；顶层 `text`、`coverage` 与可选回执始终保留原样。即使同时给了能力声明，其回执也**不覆盖**提案的 `candidate_text`。缺角色、物件不在简报、摘要过期、参考或编辑路径不会被脚本猜测。
