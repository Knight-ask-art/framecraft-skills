# V2.1：混合路由与真实调用预检

只把**当前 brief、可验证的输入文件、当前工具真正支持的字段**编译成一次调用。`scripts/hybrid_plan.py` 不发请求、不生成图片、不估计深度/法线、不融合控制图，也不评判画质。它的 `ready` 表示参数可构造，任何状态都不表示模型已经执行或成图已经通过验收。

## 目录

- [三层输入](#三层输入)
- [实际路线与状态](#实际路线与状态)
- [原图加结构参考图](#原图加结构参考图)
- [原图加线条表现参考](#原图加线条表现参考)
- [几何证据与修复边界](#几何证据与修复边界)
- [精确接口](#精确接口)
- [命令与示例](#命令与示例)
- [执行后的验收](#执行后的验收)

## 三层输入

顶层只接受 `schema: "lineart-hybrid/2.1"`、`case`、`task`、`scene`、`evidence`、`drawing`，以及仅供 `task: "prompt"` 使用的可选 `prompt_for`。未知字段直接阻断，避免把报告、评分表、长历史或旧图列表混入模型输入。

| 层 | 内容 | 约束 |
|---|---|---|
| `scene` | `domain`、`brief`、`camera`、`aspect`、`landmarks`、`geometry`、可选 `invariants` | `domain` 为 `architecture`、`interior`、`industrial`、`natural`；均为空场景。`aspect` 为两个正整数。地标、连接与保留项使用短列表。 |
| `evidence` | 实际 `source`，可选 `structure_guide` 或 `finish_reference`，以及 `best_state`、`controls`、`requested_controls`、`fallback` | 只用于身份、路线和能力核对。文件 `path` 相对于请求 JSON；`sha256` 为实际文件字节的完整小写散列。 |
| `drawing` | `profile`、`change`、`look`、`exclusions`、`transparent_background`、`strict_local` | 按任务取用；提示词只读取这些明确的创作字段及 scene。 |

`source` 必须包含 `id`、`role`、`path`、`sha256`，可带 `review_status`。角色是任务约束，不是验证成功的凭证；`repair` 还必须读取并核对真实历史状态。

所有图片都拒绝非 1 的 EXIF Orientation，避免文件坐标与显示方向不同。应先明确旋转/镜像规范化步骤，重新检查原图、guide、控制图的共同坐标，再用实际新文件及 hash 建立请求；预检器不会自行改图。

| `task` | 来源与绘制约束 |
|---|---|
| `create` | 不得继承 source、guide、finish reference、best state 或任何历史图片。用当前 scene 从零写一幅图。若已有 blockout/原图，另建 `convert` 请求并绑定它。 |
| `convert` | 必须有 `source.role: "original"`。保留来源的画幅、视角、地标、结构与遮挡。可增加一张符合下文条件的结构参考图或独立线条表现参考，二者互斥。 |
| `repair` | 必须有 `source.role: "historical-best"`、实际 `best_state` 和真实对齐的白色许可 mask；`drawing.change` 只描述一次修改。 |
| `relight` | 必须有 `source.role: "lineart"`，`review_status` 为 `pass` 或 `provisional`；必须填写 `drawing.look`，不得带线稿 `profile`。 |
| `prompt` | 只交付提示词，`invocation` 始终为空。`prompt_for` 默认 `create`；若指定 edit 任务，其来源要求仍适用。不得声称生成或验收过图像。 |

线稿 `profile` 默认为 `structural`，另可用 `design-detail` 保留有意义的构造缝和识别性装饰。`change` 与 `strict_local` 仅属于 repair，`look` 仅属于 relight。`exclusions` 最多五条简短补充；不把 QA 量表写成生成要求。编辑时未显式指定透明背景的，保留原图检测到的透明性。

## 实际路线与状态

| 条件 | `actual_route` | 实际附件 |
|---|---|---|
| 新场景，无来源 | `direct` | 无 |
| 原图转换、修复候选、上色/打光 | `source-bound-semantic` | 已验证来源的一个绝对路径 |
| 原图转换且有审核、对齐的结构参考图 | `source-plus-guide-semantic` | `[原图路径, 结构参考图路径]`，固定顺序 |
| 原图转换且有独立、审核过的线条表现参考 | `source-plus-finish-semantic` | `[原图路径, 线条表现参考路径]`，固定顺序 |
| 核心来源无效，或要求无法满足且不允许降级 | `none` | 无调用 |

当前适配器没有 `geometry` 路线。即使磁盘上真有 depth 和 normal，当前 `image_gen.imagegen` 也没有接收它们的专用字段。未来只有在**实现了一个与实时可用工具 schema 匹配的适配器，并验证了该工具接收的控制类型、编码、画幅和来源**后，才能增加真实几何路线。不得通过配置 `supports_depth: true`、填入控制图名称或改路线字符串来启用它。

| `status` | 含义 |
|---|---|
| `ready` | 已构造符合当前适配器的调用参数；未执行，未验收。 |
| `candidate` | 请求中的硬控制无法兑现，调用方明确设置了 `evidence.fallback: "semantic-candidate"`；参数只支持语义候选。所有降级原因保留在 `diagnostics`。 |
| `blocked` | 无可执行参数，`invocation: null`，命令返回码为 2。 |
| `prompt-only` | 只输出提示词，`invocation: null`；若发生降级，仍在 `diagnostics` 中显式保留。 |

`fallback` 默认 `block`。不把缺失的控制悄悄当作“无须控制”。未满足的 `requested_controls`、坏来源绑定或未对齐的数据必须产生诊断；允许降级时，无效控制不进入 payload。缺少原图、损坏的 hash、拒绝图、无效修复 mask、失效历史最佳等核心证据错误不能靠降级绕过。

## 原图加结构参考图

这一混合入口使用当前工具真正支持的**多图附件**，没有把它冒充成 ControlNet。`evidence.structure_guide` 需要：

- `id`、实际 `path` 和 `sha256`；`role` 固定为 `visual_structure_guide`。
- `source_id` 和 `source_sha256` 与权威原图一致。
- `canvas: [width, height]` 与真实原图及参考图尺寸一致；`crop: [0, 0, width, height]`。当前实现不自动裁剪、变形或配准。
- `alignment.method` 为 `manual-source-trace`、`shared-render` 或 `registered`，`same_camera: true`，并填写实际 `evidence`。
- `review_status: "structure-reviewed"` 以及具体 `review_evidence`。拒绝图不得重新标记为 guide；需要人工核对可见结构、遮挡与偏差。

提示词明确：第一张是场景权威，第二张只辅助选线；发生冲突时服从原图，不把 guide 中的省略、误线或拓扑错误视为真值。参考图不必已经是可交付成稿，但必须确实经过结构审核。例如既有人工审核 trace 可以作 guide；未审核边缘检测、法线色彩图、深度预览或失败候选不能仅靠换角色名称变成 guide。

预检能核对文件、尺寸和声明的一致性；无法从同尺寸自动证明正确配准，也无法自动证明人工审核真实发生。这些限制在输出记录中保留。两张附件被实际写入 payload，不能仅在提示词里写“参考原图和 guide”却只附其中一张。

## 原图加线条表现参考

使用 `evidence.finish_reference` 把**原图几何**与**独立的笔触样例**分开。它只允许用于 convert，并与 `structure_guide` 互斥；不能让同一张辅助图兼任两种权威。

参考记录需要 `id`、真实 `path` / `sha256`、`role: "line_finish_reference"`、`review_status: "finish-reviewed"` 和具体 `review_evidence`。还要提供 `history_state: {path, sha256}`，绑定该参考所属案例的真实历史最佳记录；它不必与新场景同 case。当前实现只接受该历史状态中的真实 approved best 快照，状态为 pass 或 provisional，且没有匹配的拒绝字节/已有 RGB 像素 hash。失败候选不能靠改名称、角色或 finish-reviewed 标签重用。此限制让本轮使用的历史线条样例有可检查的来源，并不开放任意自报“已审核”的图片。

线条表现参考刻意独立于主图，因此不要求同 `source_id`、画幅、裁剪、尺寸或相机。其文件本身仍需真实、可读、EXIF 方向规范，并符合历史门禁的 RGB 像素身份约定。原图缺失时它不能代替原图；也不能提供场景几何、构图或内容。

实际 payload 顺序固定为 `[原图, finish reference]`。提示词限定第二张只贡献笔触质量、线条疏密和线重层级，明确不继承它的构图、对象、景物或几何形状；第一张始终是唯一场景权威。审核文字与历史状态不进入提示词。这仍是语义图像附件，不是原生 style/geometry 控件，不能保证完全没有内容或构图串入；输出必须单独对照原图验收。

## 几何证据与修复边界

`evidence.controls` 接受 `depth`、`normal`、`mask` 的真实文件记录。`requested_controls` 接受这些名字及 `seed`、`exact-aspect`，表示需要兑现的要求，不表示能力已存在。

每张控制图都要绑定 `source_id` / `source_sha256`，声明实际 `canvas`、完整 `crop` 和 `alignment`。它与原图尺寸及完整画幅必须一致；`alignment` 需记录 `shared-render` 或 `registered`、`same_camera: true` 与具体依据。相同宽高只是必要条件，不是视觉配准的证明。

Depth 还需声明 `convention.type`（`metric-depth`、`relative-depth` 或 `inverse-depth`）、`polarity`（`near-bright` 或 `near-dark`）、`units`、`encoding` 与 `invalid_values`。仅接收标量栅格，不把彩色可视化当深度值。

Normal 还需声明 `space`（world/camera/object）、x/y/z 轴意义、`handedness`、`encoding` 与无效值。当前检查器接收 RGB 栅格；不转换坐标系、不重建隐藏几何。Depth 与 normal 都必须记录 `confidence.value`（0–1 或未知时 `null`）和依据，以及 `calibration.status`（calibrated/relative/uncalibrated）和证据。元数据声明不能替代真正的标定。

Mask 必须是同画幅的二值 L 图，`convention.polarity: "white-edit"`，白色许可区大于 0 且不超过全图 25%。它保留在本地作为修改范围和后验像素审计的依据；**当前适配器不会把 mask 路径发成不存在的 API 字段，也不会把 mask 偷换成第二张语义参考图**。

Repair 读取 `best_state.path` 和其 SHA256，核对 case、当前 best 的路径/字节、通过或暂定状态、历史拒绝 hash 和已有拒绝像素 hash。修复底图限定为现有历史门禁实际支持的不透明 RGB；像素身份由尺寸及解码 RGB 字节定义，不对 RGBA/L/P 等格式宣称跨编码识别。对于当前 schema 3 状态，还核对 immutable initial、immutable original（若有）、锁定 shot contract，以及 brief/camera/aspect/landmarks/geometry/invariants。create 案例的 immutable initial 仍是后续回看原图的参照。旧 schema 2 仅能提供旧记录中的 brief/best/history 绑定，不能补造缺失的原图证据或替代新版验收。

即使 best 和 mask 都有效，当前 imagegen 没有严格局部编辑能力：默认阻断；显式允许语义候选时为 `candidate`。`drawing.strict_local: true` 会继续阻断，不受降级策略影响。提示词描述待改目标，输出始终 `strict_locality_verified: false`；必须检查结果的范围外像素和视觉质量，不能把请求语气当作已经保留了周围像素。

## 精确接口

当前适配器只编译以下已暴露字段：

```json
{
  "prompt": "非空、按当前任务编译的提示词",
  "referenced_image_paths": ["/absolute/original.png", "/absolute/optional-secondary-reference.png"],
  "transparent_background": false
}
```

create 省略整个 `referenced_image_paths` 字段。工具虽然也提供 `num_last_images_to_include`，但本地预检器不能核对最近 N 张图片的实际内容，因此仅输出可验证的本地路径；不能在预检后换成最近图计数。若图片只有会话附件且没有可用文件，应先按真实能力取得源文件，或明确报告本地预检无法建立来源绑定。不能伪填 hash。

`referenced_image_paths` 与 `num_last_images_to_include` 永不并用。工具没有 typed `mask`、`seed`、`depth`、`normal`、`width`、`height`、`size`、`aspect`，也没有硬几何锁；预检拒绝任何额外字段。scene 中的 aspect 仅编译进提示词，输出尺寸必须再核对。

提示词固定分为 **TASK / SCENE AND GEOMETRY / LINE RULES / SINGLE CHANGE / EXCLUSIONS**。source hash、状态记录、历史拒绝图、审核报告、配准说明、置信度和能力诊断不进入生成提示词。真正调用时只传 `invocation.arguments`，不能把整个计划 JSON 传给模型。

## 命令与示例

在 skill 目录运行，依赖 Python 3 与 Pillow。以下命令只读取既有图片并生成 JSON；不会调用生成服务。

```bash
python3 -B scripts/hybrid_plan.py capabilities
python3 -B scripts/hybrid_plan.py plan assets/v21/examples/create-architecture.json
python3 -B scripts/hybrid_plan.py plan assets/v21/examples/convert-with-structure-guide.json
python3 -B scripts/hybrid_plan.py plan assets/v21/examples/convert-with-finish-reference.json
python3 -B scripts/hybrid_plan.py plan assets/v21/examples/repair-industrial-candidate.json
python3 -B scripts/hybrid_plan.py plan assets/v21/examples/geometry-controls-blocked.json
python3 -B scripts/hybrid_plan.py plan assets/v21/examples/prompt-natural.json
```

最后的 geometry 示例有实际 hash 对齐的旧合成 depth/normal 文件，仍预期 `blocked`：这是可用工具没有专用字段的正确结果，不能将其改写为一次已成功执行的几何实验。

导出精确参数并重新预检，避免手工换图、追加 API 字段或把空提示词发给模型：

```bash
mkdir -p lineart-run
python3 -B scripts/hybrid_plan.py plan assets/v21/examples/convert-with-structure-guide.json --payload-only > lineart-run/arguments.json
python3 -B scripts/hybrid_plan.py preflight assets/v21/examples/convert-with-structure-guide.json lineart-run/arguments.json
```

先检查完整计划的状态与降级诊断，再导出参数；`--payload-only` 不显示诊断，因此不能代替完整计划审核。`preflight` 会从请求重新读取文件/状态并核对参数完全一致；计划之后修改了来源、请求或附件顺序，必须重新编译。调用前仍需按工具规则查看原图，并核对实时工具声明；该脚本不探测远程服务或账号可用性。

| 示例文件 | 可复现的范围 |
|---|---|
| `create-architecture.json` | 建筑空场景、无历史附件的 direct 参数。 |
| `convert-interior.json` | 实际室内原图的单附件转换参数。 |
| `convert-with-structure-guide.json` | 同原图加既有已审核 trace；两个附件的真实语义混合路线。 |
| `convert-with-finish-reference.json` | 合成石灰岩原图加历史 coast 线条样例；原图提供几何，独立参考只提供线条表现。 |
| `repair-industrial-candidate.json` | 工业场景的历史最佳与真实 mask；显式候选降级。 |
| `relight-industrial.json` | 暂定线稿作为上色/打光来源，保留几何，单独审结果。 |
| `prompt-natural.json` | 自然空场景，仅提示词、无调用。 |
| `geometry-controls-blocked.json` | 真实几何证据不等于当前工具支持，明确阻断。 |

示例是来源与路由的工程样例，不是跨场景画质验证，也不能作为新用户任务的默认景物。新导出的调用计划不替代已执行实验所保留的原始 request/receipt。源文件和历史状态如有变更，应从真实当前记录重新建请求；不要为跑通样例把变化后的 hash 伪装成旧版本。

运行边界测试：

```bash
python3 -B -m unittest discover -s scripts -p test_hybrid_plan.py -v
```

测试关注空提示词、错附件/顺序、双引用机制、伪造字段、来源丢失/变化、EXIF 方向、guide 错绑、finish reference 与 guide 互斥及拒绝历史、缺少/未对齐控制、严格局部承诺、无效 mask、拒绝 base 重新标签，以及 QA/history 不进入 payload。测试只读取/复制已有资产字节或添加临时方向元数据，不生成新像素内容或样张、不请求付费服务。

## 执行后的验收

实际返回图像后，另记录真实工具参数、源/guide/输出 hash、调用结果与各项视觉证据。`execution: not-called` 的计划不能改成成功回执。新输出仍需通过独立画面、空场景、原图一致性、结构/遮挡、线稿中性、表面选线与后续上色可用性的视觉检查；repair 还必须通过范围外审计与历史最佳比较。只有真实调用和真实图像检查才能产生对应证据；任何 `ready` 或单项低层指标都不是成稿通行证。
