# 防退化、基准与晋级协议（G7）

## 基准与状态

- O：原始固定参考/初始输出，不覆盖。B：历史最佳比较下限，初始化时可等于 O，不等于用户验收通过。C：本轮候选。禁止因新图生成成功而自动更新 B。
- 固定雨夜基准的历史路径是 `assets/rain-night-v2-baseline.png`，本包不附原图。它是此前生成的虚构人物照片，不是真实实拍或合格作品。SHA-256：`40a5d138a4450e3a6c8080791b982556ade7ff5088a1405ce574e0f9ac1a65ad`；画幅 1086×1448。固定比较须在证据目录中提供获授权且哈希匹配的原文件；缺失或不匹配时比较记为 `hold`，不能用新生成图替代。仅用于本用例；不得将其身份带到无关任务。私人实拍照片不随包保存。
- 维度比较必须使用同一显示尺寸并提供可见证据；必要时局部放大。将保护项、整体摄影用途、主体、几何、光、材质、成像、色彩分别记为 improved / same / regressed / unknown / not_applicable。重要维度未知或缺证据时不晋级。
- G0–G6 仍负责绝对验收；G7 仅负责是否比 B 更值得继续使用。初始 B 可以未合格；新图超过 B 也可能仍未达发布要求。用户拒绝始终否决晋级。

## 决策顺序

1. 检查实际工具与输入。严格编辑无源图绑定/能力则 blocked；独立生成可以在有可用基准时按同条件比较，但不能假称严格编辑。
2. 有用户拒绝、保护项破坏、任何相关维度明确退步、G0–G6 任一明确失败时 reject；保留 B 和 O。局部改进不能抵消其他退步。
3. 未见图、缺基准、比较未知、无证据则 hold。目标未改善则 keep_baseline。用户未明确认可则 candidate，保持 B。
4. 绝对门禁无失败/未知、目标有可见改善、其他相关维度无退步、证据完整且用户认可则 promote，仅更新 B。G0–G5 均通过（不适用项合理）且有匹配实拍校准 G6 通过时，才可标该候选视觉验收；整版验收仍需独立生成与其他回归。
5. 后期/像素编辑即便通过其编辑任务，也永远不计入独立生图门槛。连续两个同根因失败，标 change_path，不再同路线盲试；用户明确要求更多时仍须改变可说明的执行变量。

## 记录示例与执行

将以下 JSON 结构填入当前工作目录的 comparison.json，实际字段由观察和用户反馈产生，不由脚本猜测。关键维度 protection、overall 必须适用。G0、G5 和 G6 不能用不适用规避。

```json
{
  "track": "edit",
  "baseline_available": true,
  "candidate_visible": true,
  "source_bound": true,
  "edit_supported": true,
  "user_feedback": "rejected",
  "target_improved": true,
  "same_root_failures": 2,
  "comparisons": {
    "protection": {"state": "regressed", "evidence": "脸和表情变了"},
    "overall": {"state": "regressed", "evidence": "普通自拍变成剧照"},
    "subject": {"state": "regressed", "evidence": "表情漂移"},
    "geometry": {"state": "same", "evidence": "店在左侧"},
    "light": {"state": "improved", "evidence": "阴影更有方向性"},
    "material": {"state": "same", "evidence": "织物反光相近"},
    "imaging": {"state": "same", "evidence": "暗部清晰度相近"},
    "color": {"state": "same", "evidence": "色温相近"}
  },
  "gates": {"G0": "fail", "G1": "pass", "G2": "pass", "G3": "unknown", "G4": "pass", "G5": "fail", "G6": "unknown"}
}
```

运行 `python scripts/regression_gate.py comparison.json`。运行 `python scripts/regression_gate.py --self-test` 可验证决策程序；不等于图片真实度测量。若无可执行环境，按同样的逻辑手动判定，注明脚本未运行。用户明确新建任务而没有前图时先建立 O；不得要求用户为每次普通生图填写表格。

### 自主验收与用户确认的独立状态
用户要求自主复测且只接收成功候选时，允许在 G0–G6 实际通过、G7 全项有证据且未退步、目标实质改善、无用户拒绝的条件下记录「内部技术候选通过」。仍保留 B，不将内部结论写成用户认可或正式晋级。脚本分别输出 technical_candidate_pass 和 visual_pass（用户认可）；独立生图亦分别记录，像素调整永不计入。整套回归均达到技术标准后方可送交成功候选包与证据，由用户确认是否正式发布。不得因无人值守而降低视觉门槛或绕过过去明确拒绝。

### 第二轮：执行来源与证据校验
旧记录保留原有字段，可复现拒绝，但缺少新证据不能晋级。新记录须额外填写：
- `case_id`（固定雨夜为 `rain-night-selfie`）、`target_dimension`（必须确实 improved）。
- `media_evidence`：`original`、`baseline`、`candidate` 各含实际 `id`、原文件 SHA-256 `sha256`、可见 `observation`。允许 O=B，但 C 不得复用 O/B 的 ID 或文件哈希。无法取得原文件时保留 hold，不编造哈希。
- `execution`：`tool`、`kind`（generated / generative_edit / pixel_adjustment）、`source_mode`（none / reference / strict_edit）、`output_evidence`；纯生成与参考生成要求 `postprocessed: false`。参考生成及编辑填真实 `source_id` 与 `binding_evidence`。参考来源按 `media_evidence.reference_source`、`identity_anchor`、旧 `baseline` 的顺序选择；编辑与像素调整使用显式 `edit_source`，未提供时兼容旧 B。显式来源均需真实 `id/path/sha256/observation` 并解码核验，不能用错误显式来源回退到 B。B 继续用于比较，不天然是本次输入。若有参考输入，`track: reference_generate`，不能充作纯独立生成；严格编辑用 edit；像素调整同样须记录确切源图，且 track 为 pixel_adjustment。仅凭文字要求或工具返回成功不证明绑定。
- `gate_evidence`：G0–G6 每项的实际观察与出处。`real_references`：每项含 `url`, `scope`, `observation`, `limitations`, `viewed: true`，必须确实看过媒体，不以网页标题替代。其他任务确有不适用项时逐项写入 `na_reasons`；固定雨夜全部适用。
- 明确失败或未知的绝对门禁不可晋级；即便用户接受也不得把失败候选作为 B。脚本仅检查记录结构及内部一致性，不能证明证据真实性、实际生成或图像质量。所有测试夹具都是虚构数据，禁止当作媒体验收记录。


### 第三轮：固定 O、双基准和实际文件校验
固定雨夜 O 必须保留已公布的 SHA-256；B 和 O 字节相同时可复用同一比较。B 已晋级、哈希不同后，另填 `original_comparisons`，使用与 `comparisons` 相同的八维结构独立比较 C 对 O；任一维退步即拒绝，未知/缺项不晋级。O/B 使用相同 ID 却不同哈希时记录无效。G-text 不得声明源图 ID 或绑定证据；严格生成式编辑不得混入后期像素调整。

新的实际候选晋级记录须为 `media_evidence.original/baseline/candidate` 各提供 `path`（相对于 comparison.json 所在目录的授权文件相对路径），与已声明 `sha256` 一致。CLI 实际重新读取文件并验证哈希；缺文件、路径逃逸或字节不一致均 hold。`media_files_verified` 仅表示文件字节匹配，不能证明是新生成、图像真实或视觉判断准确。自测使用纯虚构记录/临时字节夹具，不是图像测试；`decide_record` 是不做文件检查的内部逻辑，实际使用 `decide` 或 CLI。历史拒绝记录仍可直接复现，无须为拒绝虚构新证据。

## 第四轮：真实静态图文件检查
`regression_gate.py` 调用 `scripts/media_check.py`，要求授权证据目录下的 O/B/C 文件既匹配 SHA-256，又能用 Pillow 解码为单帧图片，拒绝非图像文件、重复像素重编码、固定雨夜横幅。摄影 G7 与 O、B 及本次绑定源判重时，不把完全透明处（alpha=0）的 RGB 差异算作可见变化。例如透明海报层只改了字外的透明底，就保留原基准待核对。alpha > 0 处的 RGB 差异和任何 alpha 差异仍照常保留，文件 SHA-256 仍逐字节核验。判重只是排除重复候选，不是感知相似度或编辑来源证明。仅检查经过明确允许的文件；Pillow 缺失、媒体不可访问时保持 hold，不用文字声明替代。自主测试必须额外记录 `autonomous_test: true` 及组合协议所述 `execution.test_isolation`；缺输入隔离、私下查看或免费资格证据时不得晋级。脚本自测使用合成色块，不计视觉测试。
