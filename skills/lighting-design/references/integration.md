# 光影与色调的组合接口

已核对既有 `realistic-human-skin` v3.0、`realistic-photography` v2.0 的最新安装包 SKILL.md、integration.md，以及摄影包 `scripts/compose_contract.py`：两者已接受 lighting 角色和 light_ledger 字段。不改变旧安装包。

| 字段 | 主责 | 边界 |
|---|---|---|
| identity_anchor / identity_locks / anatomy / expression_pose | human/character | 光影改变不重造脸、姿态、年龄 |
| skin_intrinsic / surface_state | human | 光影层只决定这些状态在当前光下的显现；不增汗或换固有肤色 |
| environment | environment/photography | 提供几何、物件、表面属性与已有环境；光影不擅自重布景 |
| light_ledger | lighting，或未调用时 environment/photography | 选一份主定义；只允许各贡献者协调后交付相同值 |
| capture_profile | photography | 实际曝光、镜头、景深、相机响应由摄影负责；本skill交接色调意图，不执行第二套色彩映射 |
| style_intent | style/用户 | 保留 photo/illustration/lineart/3d/other 等既定媒介 |
| edit_scope / edit_source / reference_source | 用户及既有执行协议 | 实际编辑源与比较基准分开；lighting 可声明光影参考角色 |

`environment` / `human` 是本技能内部的主模式选择，不直接写入其他技能尚未声明支持的协议字段。环境模式不必调用人物模块；人类模式按需调用人物模块，保持同一 light_ledger。

可选示例：仅供复杂任务向既有组合预检提交 light_ledger claim，**不是完整执行记录**；ID和属性是场景计划而非实测。

```json
{"field":"light_ledger","role":"lighting","value":[{"id":"window","kind":"diffuse_area","position":"画面左前上方，窗外散射","quality":"宽广柔光","relative_strength":"dominant","color":"neutral-cool","coverage":"人物近窗侧和临窗桌面"},{"id":"wall-bounce","kind":"indirect","position":"画面右侧白墙","origin":"window","quality":"soft","relative_strength":"weak","color":"near-neutral","coverage":"背窗侧暗面"}]}
```

既有检查要求 light_ledger 是有唯一非空 id 的对象列表。以上附加属性仅供语义沟通；原有脚本不验证它们的物理正确性。需要完整预检时读取原组合协议，补充当前真实的 style、execution、源图绑定和必要锁定；不要为让脚本通过伪造证据。普通任务直接合成一份描述，不生成多套提示。

优先保留用户锁定项；若用户明确要求换光源，旧阴影与高光不是必须保留的像素。若要求身份或材质不变，将其作为保护项；允许可见受光改变。若摄影仍引用旧光场，先协调同一 ledger 再生成。单独运行时按需处理光照及必要构图，不假称其他skill已经执行。

## v0.2 联合色调交接（不修改旧版协议）

在本skill内部维护 value_plan（明暗分区、主体/背景关系）、tone_plan（分区色相/彩度、保护色、过渡和例外）、render_intent（最终媒介、色彩空间已知项、呈现要求）。它们是语义计划，不是原人物/摄影预检的注册字段；不向 compose_contract.py 传入未注册字段，也不将色调计划伪装为光源条目。旧脚本仍只接收其真实已声明字段；可在脚本以外将三个计划合并到一份自然语言执行描述。

摄影负责实际曝光、白平衡及设备呈现能力，本skill决定创意明度组织与色调目标；两者协调，不重复白平衡或LUT。若只调色，人物身份、材料固有色、光源及结构均为保护项。真人化的皮肤状态、固有色不能因摄影色偏而被永久改写。线稿技能拥有结构和原媒介锁；MJ技能负责版本特定的提示编译、参考及参数。ComfyUI/调色软件仅执行已实际支持的流程。

参考色调使用本地语义标签 tone_reference；旧协议的 reference_source.role 仍只使用已允许的 lighting 或 style 等匹配用途，明确其具体取用属性，不新增未经声明的 role。历史最佳只用于比较，除非用户或任务明确指定为编辑源。

## v0.3 共享状态交接

复杂组合任务以 LCS 为唯一光色计划。将 lights 中的 id/kind/position/quality/strength/color 投影成既有 light_ledger，间接光另带 parent/origin，覆盖关系来自引用该灯的 regions；只提交既有协议允许的字段和结构。regions、appearance、output 等保持本skill内部状态，以当前自然语言执行描述或真实工具适配参数合并；不另写一份独立灯光或LUT。摄影如调整记录曝光或白平衡，复核LCS的区域明度和色彩意图，而不把曝光等同现场灯光。人物层若更新表情、姿态或表层状态，更新相关区域受光，不改固有肤色。模式切换仍只改变优先级。对尚未确认支持新字段的旧组合脚本，保持原协议不变。

## v0.4 补充
LCSig 提取的是相对光色，不传源图身份或机位。向人物真人化交接目标固有肤色/身份保护和当前光场；向摄影交接光色意图而不是覆盖相机曝光，线稿向本模块交接固定结构。其他 Skill 未修改。
