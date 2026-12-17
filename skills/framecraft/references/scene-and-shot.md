# SceneSpec 与 ShotSpec

两者是导演内部的工作模型。前者记录世界里成立的事，后者选择这一帧能呈现的部分。按需出现，能用一句话核清就不展开。绝不要求用户填表，不向成图模型发送字段名、来源标签或校验记录。以下是语义说明，工具序列化以随包契约为准。

## SceneSpec · 世界事实

| 字段 | 用途 |
| --- | --- |
| `entities` | 区分人物、物件、地点和同类物的不同实例 |
| `relationships` | 人物关系、所属、当前持有、作用与接收关系 |
| `spatial_layout` | 固定位置、通路、朝向、隔断和支撑面 |
| `event` / `preceding_state` | 当前事件和此前状态，标出已经发生的变化 |
| `intentions` / `knowledge` | 各自目的、已知、误信与未获知的信息 |
| `environment` | 时间、天气、设施与材料的现有状态 |
| `art_direction` | 本作品的媒介、表现规则和艺术取舍 |
| `locks` | 用户明确要保留、禁止或仅允许改变的范围 |
| `references` | 素材版本、对应实体、用途与禁止迁移的属性 |

## ShotSpec · 本镜决定

| 字段 | 用途 |
| --- | --- |
| `dramatic_purpose` / `viewer_discovery` | 本图用途、观众凭何发现什么，允许留下何种疑问 |
| `selected_instant` | 当前唯一时刻，含静止或完成态 |
| `visible_actions` | 此刻可见的[动作关系](action-relations.md)、接触与阶段 |
| `visibility` | 分别核角色和摄影机的视路、遮挡、可辨程度 |
| `framing` | 画幅、景别意图、视点、屏位、边界与禁裁区 |
| `visual_priority` | 决定性证据、辅助线索和可省略细节 |
| `focus_and_exposure` / `light_response` | 当前媒介需要的清晰范围、曝光与材质受光 |
| `required_text` | 逐字原文、载体、行序与可读要求，区分后期留位 |
| `protected_regions` | 编辑时锁住的区域、边界及应保持的属性 |
| `uncertainties` | 缺图、不可见或仍需实测的事项，不作为已确认事实 |
| `failure_attribution` | 有证据时才记录[失败类别](director-core.md#失败归因)、证据和修复位置，不进入成图提示 |

## 来源与修改权

- `user_locked` 记录明确要求、禁止项和已确认沿用的决定。`locks` 贯穿镜头选择、编译与返工，只有用户明确修改对应项才能解除。省略字段不解除保护。
- `user_implied` 记录由原话可合理推知的条件。“还书”意味着此前借用，不能推出逾期。新证据优先，影响核心结果的歧义才确认。
- `director_inferred` 记录为实现画面所作的可撤回选择。机位推断失败就更换，不把推断升级为用户要求。
- `reference_bound` 记录来自哪份实际参考、哪一部分和获准用途。只借脸不带原场地，指定必须保留的特征同时受锁保护。未见参考不能猜作已核实。

按事实分别标来源。同一人物的身份可能绑定参考，白衣由用户锁定，站位由导演推定。若参考里穿黑衣，保留脸和白衣。来源无法裁决的同级硬冲突交还用户。

**投影核对**。先从世界事实选择本镜证据，画外前史只影响可见后果。再从本镜反查实体、时态、文字、保护区及授权。无人商品图省去心理，纯调色沿用底图且不重建事件。局改只重算受影响的关系，锁定项仍逐一复核。

## Mode B 的字段映射

仅在需要结构化校验时使用。场景和镜头的 `schema_version` 分别为 `framecraft.scene/1`、`framecraft.shot/1`。上述四个内部标签不直接填入契约的来源枚举。按事实路径在 `provenance.fields` 记 `path`、`source` 和必要的 `note`。

| 内部判断 | 契约记录 |
| --- | --- |
| `user_locked` | 明确要求用 `user_explicit`，确认沿用的设定用 `confirmed_canon`。在 `locks` 记录 `id`、`target`、已知值和 `immutable: true` |
| `user_implied` | 尚未确认的推断用 `unconfirmed_assumption`，在备注保留原话依据和推断性质 |
| `director_inferred` | 用 `director_inference`，不设为用户锁定 |
| `reference_bound` | 用 `user_reference`，分职责记录允许与禁止属性。只有核实实发附件后才将 `verified_attached` 设为真 |

纯表达适配可记 `platform_adaptation`，不改写原事实来源。特别注意，`visible_actions[].source` 是物件的动作起点，绝不能填入来源标签。

在模块目录可对已有文件运行 `python scripts/validate_spec.py --scene scene.json --shot shot.json --json`。检查错误与警告后仍需人工核对跨文件锁定项、动作起点、受体归属与实际视路。校验器不能代替完整契约校验或返图验收。
