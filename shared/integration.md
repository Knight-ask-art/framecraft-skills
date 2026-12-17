# 组合与参考分工

## 一份场景计划，一次明确请求

把各skill视作对同一张图的贡献者。用户已定内容优先，先合并字段再调用工具；不把两套完整提示相加，也不要求两套skill分别出图。

| 信息 | 主责 | 保留边界 |
| --- | --- | --- |
| 人物身份、人体和表演 | 人物/角色 | 用户指定五官、年龄、体型、妆发、动作 |
| 固有肤色和皮肤状态 | 人物 | 区域差异与有原因的暂时状态 |
| 非人物材质与空间 | 环境/摄影 | 产品结构、几何、接触和材质特性 |
| 光场 | 灯光/环境/摄影选一份主定义 | 同一光源位置、遮挡、色偏和相对强弱 |
| 取景、焦点、曝光、成像 | 摄影 | 用户指定的拍摄目的及相机位置 |
| 表达媒介 | 用户/画风 | 插画、线稿、照片等不被擅自转换 |
| 编辑范围 | 用户及实际工具 | 需要改变、需要保持、必要联动 |

皮肤反射由材质和光场共同决定；人物层不另造灯，摄影层不把反射颜色写回固有肤色。简单人物照片允许一次合并生成；角色资产或已知缺陷才需要分阶段修复。没有另一skill也能独立工作，不假称调用。

## 三种来源不能混用

1. `identity_anchor`：人物身份参照，只有人物连续性需要。
2. `edit_source`：当前要修改的画面；可以是产品、室内、人物。人物编辑同时给出 `identity_anchor_id` 关联。
3. 比较基准 O/B：只用于评估退步，不默认成为实际输入。

通用参考使用 `reference_source: {id, role}`。role 可用 subject、composition、lighting、material、style、environment、extraction_only。每张图单独一条 claim，保持原编号。单图回执仍是对象；多图按首次声明顺序组成列表。重复的完整声明只留一次；同一 ID 的职责或内容冲突先停。锁该字段时锁完整对象或整份有序列表。

**别把参考账当上传清单。** 只借构图或姿态时用 composition，写出人物占幅、遮挡与站位，成品词不再提原图。只有同图另外由用户明确指定为编辑底图（`edit_source` 的 claim 来自 user），才能在严格编辑中作为底图保留。若角色为 extraction_only 或该图声明 `extraction_only: true`，连这个例外也禁止。仅供评审的图不进输入清单。

例如确认分镜 02 后，A 是白底无字三视图，B 是用户另要的带色样和批注的评审副本，C 只提供衣料颜色，肤色锁定。将 B 标为 `extraction_only`，按要求单独交付，不把批注、色样或 B 的编号写进模型正文。即使退回 `prompt_only`，身份锚也要能以独立 ID 与 B 区分；需要同一人物时把 `identity_anchor` 列入 `required_fields`，缺 A 就等补齐，不用 B 顶替。只有平台确认能分工时才计划绑定 A（identity）和 C（material）。

## 可选复杂预检

仅有多skill字段冲突、严格编辑或场景切换风险时使用 `scripts/compose_contract.py`。普通用户不需填写 JSON。

保留已有结构：`claims` 包含 field/role/value；`locked_fields` 记录锁定原值；`required_fields` 只列当前必要项；`execution` 包含 track、capability、实际 source_id 和 binding_evidence。媒介用 `style_intent.medium` 明确指定；摄影捕获为 `physical_photo`，风格化空间表达为 `virtual`。

- `text_generate`：不声明图像绑定。
- `reference_generate`：旧单参考记录绑定 `reference_source`，未提供时绑定 `identity_anchor`。构图分析图不能充当生成源。
- `strict_edit`：绑定明确的 `edit_source`；旧记录可回退身份源。无人物的编辑不需伪造身份。
- `prompt_only`：只检查计划，不代表执行。

能力 A 仅表示可核实源图及编辑范围，仍不是像素保证；B 为参考引导，C 为文字生成，D 为仅编写提示。采用 [工具适配](tool-adapter.md) 的当前接口，不能用分级字母代替真实能力证据。

### 多参考：先排除，再核对

例如 A 只借构图，B 给人物，C 给站台。分别声明 A 的 composition、B 的 `identity_anchor`、C 的 environment 参考。最终写「人物在站台右侧，约占画高一半」，而不是「照 A 摆」。若入口能分别处理 B、C，可这样记录 execution（离线示意，不是模型参数）：

```json
{"track":"reference_generate","capability":"B","source_id":"B","multiple_references":true,"reference_bindings":[{"id":"B","role":"identity"},{"id":"C","role":"environment"}],"binding_evidence":"示例：人物位 B，场景位 C；使用时换成实际入口证据"}
```

- 绑定核对顺序是编辑底图（仅 strict_edit，角色 edit_source）、身份（identity）、其余获准通用图（沿用原角色），`source_id` 指第一项。严格编辑必须明确底图；有人物时底图还要关联 `identity_anchor_id`。有多个实际输入必须明确 `multiple_references: true` 及完整 `reference_bindings`；只有身份与一张通用图时也用此写法，不拿旧单图回执作双图证明。
- 独立槽位按职责核实，不把列表顺序冒充平台参数。没有多图能力或分工证据，退回文字计划。图像输入、角色或顺序不符，不能用更宽的允许列表绕过。换景按实际用途：仅身份用 identity_only，另有通用输入用 reference_source，严格编辑用 edit_source。
- `fields` 是本地核对账，含被排除项。多图预检通过时返回的 `reference_bindings` 只记录声明输入；纯文字和未通过的计划不交绑定清单。脚本不上传文件，不校验真实槽位、像素或平台执行。使用光色交接时还要另核各图的资产摘要与实际职责。

## 评估记录的来源

摄影修复记录在 `media_evidence` 中按需保存实际 reference_source、identity_anchor、edit_source，与 O/B/C 分开。所有被声明的来源都需真实文件、路径、摘要及观察；存在显式源时错误或缺失不能回退 B 掩盖。人物参考仍以 identity_anchor 为绑定，人物编辑源须关联同一身份。评价仍对 O/B 做，不因实际输入不同删去防退化比较。

## 当前会话约束与历史套件

遵守用户对素材、费用、结果展示和自动尝试的实际要求；授权已足够时继续，不反复确认。不要将开发中的限制自动施加给所有用户任务。

保留的联合版本套件使用 `autonomous_test: true`，要求 `explicit_inputs_only`、`private_review`、`zero_extra_cost_verified` 及来源允许列表的真实证据。它是该套件的严格条件，不是日常图片调用的通用前置。当前用户若要求只收到成功图，而工具会立即展示每次结果，不得声称能够私下筛选，也不能填写虚假能力值绕过套件。

脚本只检查记录一致性；真正的绑定、图像结果、环境光与身份仍要实际观察。文字审核、文件校验、图像评审和用户认可分别记录。
