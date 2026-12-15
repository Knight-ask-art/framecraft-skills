# v0.7 开放协作协议

## 角色不是固定名单

以用户的主任务为中心，而非以 lighting-design 或 realistic-photography 为中心。所有 Skill 可以分别安装、独立使用；本 Skill 不负责安装、发现或调用外部 Skill。环境/人类仍是唯一的光色内部模式；媒介不决定是否写实。主任务可以是任何未来 Skill（如版式、游戏场景、漫画、舞台、产品、插画、材质、角色、3D、摄影）。没有主 Skill 时也能交接给对话协调者。

默认仅在当前任务需要光色时介入；明确要求光色辅助时读取主任务与锁定项，提取可复用光色关系，然后输出区域、灯源、过渡、色彩密度、材质、输出色貌目标及验收要求。主 Skill 控制其自身内容与实现。不要将辅助 Skill 的完整图像提示词和主 Skill 的完整提示词机械拼接；一份目标 LCS、一份有效请求、一处最终执行。保留用户授权和工具能力边界。

## 交接内容与冲突

| 信息 | 默认归属 |
|---|---|
| 题材、目标、媒介、显式锁 | 用户；主 Skill 协调 |
| 身份、结构、动作、服装、线稿、产品形态 | 已声明的实际主/其他 Skill |
| 光源、传播、受光面、明暗、局部色调、环境适应、材质受光表现 | lighting-design 或用户指定的光场主责；共享一份定义 |
| 相机、焦点、曝光取舍、计算摄影、渲染器、画笔和笔触 | 对应的媒介主 Skill；只接收光色意图，不由光色擅自写入 |
| 色彩输出 | 一次统一解释、创意呈现和输出变换；由实际执行端实施 |
| 源图、保护项、实际工具绑定 | 用户与当前协调者；不能用评审图代替输入 |

以上是默认语义分工，不是封闭角色枚举。新贡献者可声明任意合法字段。冲突时用户要求和硬锁优先；若主创作方式与光色目标冲突，先保留主媒介，再寻找等效表现。只调色时不可把原光场改造成新光源。锁定线稿不可添加结构或擅自上色。不能合法实现的关系标为 unresolved，交回主协调者，而非自行放宽权限。

## 轻量路径

1. 主任务给出内容、媒介、约束、已有光场/光色参考及预计工具。
2. 辅助层给出最小必要的光色关系：源→受光区域→明度与色彩→材质/介质→输出观感；只处理当前请求。
3. 主协调者合并一次。主摄影只采纳共享光场，自己定义相机；水墨用墨色层级/留白表达，不能添加摄影颗粒；线稿按授权仅上色或明暗渲染；3D 按实际渲染器支持的条件实施；未知 Skill 先读它的真实说明。工具适配不可凭借 Skill 名称臆造接口。
4. 核对最终指令和输入绑定；若只要提示/分析就停止。实际生成时，光色和主任务分别审查，出现退化不晋级。

## 复杂任务：可执行协调记录

使用已有 v0.6 `graph.json` 作为唯一光色状态（见 visual-engine-v06.md）。`scripts/collaborate.py` 读取 graph 和 v0.7 `session.json`，返回 plan-only JSON。无需安装任何其他 Skill；协调者负责读取其真实声明。完整示例：`assets/v07-examples/photography-session.json` 搭配 `assets/v06-examples/highkey-ceramic.json`；`assets/v07-examples/open-ink-graph.json` 与 `open-ink-session.json` 是自定义主 Skill 演示，不是已安装技能。

session 字段：
- `version`: "0.7"；`task_id` 必须等于 graph.state.task_id。
- `primary`: 已声明的实际非光色主 Skill ID 或 null；`participants`: 任意唯一参与者 ID（必须含 `lighting-design`，可含 `user`）。
- `deliverable`: `handoff`、`analysis`、`prompt`、`image`、`grade`。前两项永不产生图像提示；grade 仅 grade path，可用 grade actions，不添加生成指令。
- `field_owners`: 自定义非光色字段 → `{owner,channel}`。`channel` 为 `prompt` 或 `metadata`。主协调者显式授予字段；lighting-design 不拥有宿主额外字段。`claims` 中每项为 `{field,contributor,value,clause}`，prompt 字段 clause 是已协商的自然语言片段，metadata 字段 clause 必须 null。相同声明去重，不同声明冲突即阻塞。`required_fields` 声明当前必需项。不要为简单任务制造大量字段。
- `assertions`/`locked_fields`: 预期值与锁定值，精确检查 graph canonical fields 或 agreed contributions。canonical: task_id, scene, intent, focus, medium, style, mode, path, protected, changes, references, output, light_ledger, regions, appearance。lights、capabilities、temporal 也属保留的原状态字段，不能用另一个 claim 改写这些；修改已授权光场时先协调 graph。光源定义为原 state.lights，不复制成第二光场。不同术语的语义冲突必须人工或模型审阅，字符串校验不保证等价。无权限记录时不自动批准。
- 输出 `optical_handoff` 含真实计划数据、有效光源与待确认光源、声明能力检查（不是工具能力证明）和原图引用角色、region/receiver 连接、关系、anchor、guide 状态、review 规则。`contributions` 是已协商字段，不是新光源。`execution_owner` 指主协调者或对话协调者；程序不调度或自动执行。prompt/image 仅输出一份合并文本，明确 `executed=false` / `visual_pass=false`。如果需要对媒介做专用编译，使用真实工具接口并重检保真义务。

## 现有 Skill 可选适配

本地实际摄影 v2.0 组合预检接受 `light_ledger`，只可传该协议已支持的字段。`collaborate.legacy_ledger(state)` 可投影为 id/kind/position/quality/relative_strength/color/origin/coverage 形式；不要将整个 v0.7 session 当作其原 compose_contract.py 输入。投影只传有明确受光面的已知灯及其必要上游；完整 ledger 仅供核对。具体参照 [integration.md](integration.md)。人物、线稿、MJ 等按其当前真实说明进行适配，未安装时不伪造调用。不对其它包做写入修改。专用适配失败不阻塞其他媒介的使用。

## 辅助层退出条件

用户要光色分析/设计，不渲染；需要主任务字段但确实没有提供且无法合理推断时，仅报告缺项。发现目标媒介、结构、光源权限冲突，先协调，不能强改。已试两次仍出现同种工具执行错误，停止重复采样；更换路径必须基于真实能力与权限，不假称换模型。已到渲染质地瓶颈时优先保留光色设计并评估不同后端。不得将 v0.7 的计划合并测试宣称为模型或图像验收。
