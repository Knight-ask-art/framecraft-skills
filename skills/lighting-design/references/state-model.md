# LCS：共享光色状态 v0.3

一个任务一个状态；新图不继承历史场景，编辑从当前真实源建立状态。模式与路径、媒介、风格独立。以下定义由 SKILL.md 与脚本共同采用；原 v0.2 的 light_ledger/value_plan/tone_plan/render_intent 是本状态不同投影视图，不是独立重复输入。

| 字段 | 内容 |
|---|---|
| task_id / mode / path / medium | 当前任务唯一ID，environment或human，generate/edit/transfer/grade，photo/illustration/lineart/3d/video/other |
| scene / intent / focus / style | 仅当前主体空间与目标、视觉重点、媒介表达 |
| protected / changes | 不变项、允许改变的维度；使用同一词汇：identity, anatomy, expression, geometry, framing, camera, intrinsic_color, material, medium, light_field, shadow_geometry, value, color, output |
| references | id、role（source/identity/structure/lighting/tone/style/baseline）、locator、use；角色分开，可同一文件但职责明确；baseline不作为生成输入 |
| lights | id、kind direct/indirect、position、quality、strength、color、evidence，间接光 parent |
| regions | id、spatial、semantic、band、sources（光源ID列表）、origin（lighting/material/medium/grade的列表）、response、value、color、transition、anchor、evidence |
| appearance | adaptation、surround、density、look，记录估计或未知的观看条件，不必计算物理数值 |
| output | input_space/work_space/target/transform；unknown或明确值。transform只描述计划；不能假装执行 |
| capabilities | text、edit、reference、mask、grade、color_management、video、structure 布尔，依据实际接口声明。不是对工具的检测结果 |
| temporal | video 必须记录 world、events、continuity，否则可省略；events含 time/event |

证据标签 observed=实际可见/已读，inferred=推断，designed=创作目标，unknown=未确定。灯光及区域的证据不等于求得辐射度。脚本只验证声明，不能替代检查图片与实际提交接口。

### 路径约束
- generate：不存在当前编辑源；身份/风格/光色参考仅在实际支持时提交。
- edit：恰好一个 source，必须支持真实图像编辑，否则只给方案并明确未执行。
- transfer：至少一个明确取用 lighting/tone/style 参考；有 source 走编辑，没有 source 走新图参考；工具不支持图像参考则只生成文字方案或要求真实输入。
- grade：恰好一个 source；锁定 light_field、shadow_geometry、geometry，不能授权改变灯/几何；局部明度只在 value 未锁且 changes 含 value 时改变；材质/身份不因调色改变。使用专业调色计划，不用文本生成代替调色。
- video：时间计划需要实际视频能力才能执行，不因填了 events 就认为通过。
- 黑白线稿：style 明确黑白时不能擅自彩色重渲染；只有用户授权才改变 medium/color。代码不解析创意自然语言，人工检查。

### 更新与冲突
依赖图：light -> 下游 indirect light -> regions -> appearance -> output；material/medium/geometry -> regions -> appearance/output；grade -> regions 的呈现层 -> output，不能反改灯。光源更新后复查所有引用它或间接依赖它的区域、阴影及反射；用 `affected state.json light-id` 得到必须复核的光源/区域集合。编辑时由用户明确授权改变项，保护与改变冲突直接拒绝计划。用户明确要求本身可能冲突，应报告而不是自动解锁。输出技术约束不靠审美覆盖。

### 简化编译
只将当前意图、必要光源与区域关系、观察目标和保护项交给模型。对普通单光源任务可以只有1–3个重要区域。对复杂光场写真实归属，不以字段数量取代判断。若实际接口不支持 mask/normal/relight，只能用文字近似，不声称精确控制。

## 本地执行

从skill根目录运行 `python scripts/light_color.py validate assets/environment-state.json`；`compile` 得到当前图像描述，`plan` 得到真实参考列表、声明能力缺口和依赖；`affected assets/environment-state.json window` 追踪间接光与区域。所有命令只读取输入文件，不调用生成API。`compile` 不代表工具能力足够；实际调用前读取 `plan.capability_check` 并核验真实接口。`grade` 仅使用 plan。output.transform 取 none（无指定转换）、unknown（不明确）、display-referred（已有显示编码内处理）、managed（已知输入/工作/目标且有相应管理能力）。不宣称执行任何实际变换。`capabilities` 是当前任务声明，须按实际工具填写，不是自动发现。只有可见或真正已取得的实际参考/条件才能提交。示例是纯计划，不含实际图片。
