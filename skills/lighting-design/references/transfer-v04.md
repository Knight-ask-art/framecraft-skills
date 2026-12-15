# 光色指纹到目标 LCS：迁移合约

## 数据模型（v0.3 LCS 保持兼容）

`signature.json`:
- `version`: "0.4"; `signature_id`: 唯一任务标识; `source_mode`: environment/human（可跨模式迁移）;
- `source`: {path, sha256}（相对 signature 文件目录或绝对路径）；`profile`: embedded_srgb / embedded_converted_to_srgb / assumed_srgb / unknown_display / known_other（据实际证据）;
- `evidence`: {id, region, observation, status, confidence, alternative?}[]。status=observed/inferred/unknown；inferred 必填 alternative；unknown 不得支持可执行关系。confidence 为人工定性判断，不是假装统计概率;
- `relations`: {id, aspect, relationship, evidence_ids, confidence, origin, recompute}[]；aspect=light/value/color/material/medium/transition/perception/output；origin=lighting/material/medium/grade/mixed/unknown；每条与证据关联，明确新场景必须重新确定的属性;
- `uncertainties`: 不能确定的原因/条件；`excluded_content`: 不应继承的源图独有主体、道具、地点等短语。不是负面提示词；不列通用材质或用户新场景要求。

`contract.json`:
- `version`, `signature_id` 与签名一致；`reference_ids` 对应目标 LCS 中真实 lighting/tone 参考 ID 和文件 locator（相对 contract 目录）；`scope`: joint / lighting / tone；joint 要明确 lighting 与 tone 两个角色，可指向同一图;
- `delivery`: signature_only（参考仅用于分析，执行输入排除该图的光色角色）或 image_guided（实际支持图像参考才用，明确只取光色）；grade 只能 signature_only + tone；原路径/执行路径分别输出;
- `target_state`: 完整 v0.3 LCS（state.schema.json），新建或从当前编辑源建立，不从源参考复制主体。目标生成的 `path=transfer`；只调色用 grade 并锁住 light_field/shadow_geometry/geometry。有源图时必须明确 allowed changes 和保护项。没有 source 即新图生成，不宣称编辑。引用 ID/文件与源签名一致；同图其他身份/结构/源角色需用户明确授权;
- `mappings`: {relation_id, action, regions, lights, dimensions, instruction, reason}[]。每条关系都要处理：apply=保留相对关系、adapt=在新几何/材质中重新表达、omit=有理由不取用。active 每条绑定实际目标 region/light ID，明确允许变化维度，instruction 只写重映射后的目标指令。reason 属于评审而非提示词。omit 的 regions/lights/dimensions 为空、instruction 为空；低置信度不得直接 apply。joint 至少保留 light/value/color 各一条。tone 不得移动灯或阴影几何，grade 不绑定目标灯作编辑动作;
- `allowed_source_content`: 用户明确授权保留的源图特有短语（必须属于 excluded_content）；`reuse_reason`: 授权依据，无则空字符串。词匹配只是可疑项提示，不是语义/视觉检测，不许把换同义词当通过。

### 双模式映射
环境：光从哪里进入目标、穿过何种开口/遮挡，哪类面被照亮、反弹、透射、反射或保持暗；重建前中后景明度和材质相对色比。环境中人物不自动成为焦点；无人场景不得添人。人类：目标脸与身体实际朝向、主/辅光覆盖、皮肤相对其本色的受光，眼窝/鼻/下颌遮挡、毛发/衣料响应；不要将参考人的肤色、年龄、妆发、身份或姿态带入。允许遮暗和剪影。一个签名可跨两模式：人脸局部暖亮可以重映射为物体局部暖亮，但不能把人体或其肤色强塞进环境；反之，建筑红漆可用目标红衣/红道具作为彩色材质锚（若用户允许），不能染红皮肤冒充同款。保留目标材质本色时，改用合法的光色或其他目标已存在色彩承载点，不新增未授权物体。

### 光色不变量 vs 目标变量
保留：主光相对视觉方向、软硬关系、光比趋势、注意力明度次序、颜色角色和对比、密度、过渡、对固有色的保护。重算：窗影形状、投影长度/位置、每个表面高光、不同肤色的响应、空气光路、镜面与透射、目标几何/材质关联。不相容时选择 adapt/omit 并记录，不以“同款”强行加入雾或更换材质。不要把整体风格、媒介、拍摄设备、色温数值从光色参考自动继承。

## 执行命令（从 Skill 根目录）

```
python scripts/reference_transfer.py validate-signature signature.json
python scripts/reference_transfer.py validate-contract signature.json contract.json
python scripts/reference_transfer.py plan signature.json contract.json
python scripts/reference_transfer.py compile signature.json contract.json
python scripts/reference_transfer.py compile signature.json contract.json --detail full
python scripts/reference_transfer.py gate signature.json contract.json review.json
```

plan 返回 analysis_references 与 input_references（真实执行需要的绑定）及 comparison_references，logical_path/execution_path，capability_check，当前 prompt（grade 则 grade_actions 与 grade_order）。默认 compact 仅输出当前目标与6–10条改写后的 active 指令，复杂任务可用 --detail full 加入完整 LCS；核对 compact 是否覆盖必要状态，不能为缩短而丢失关键条件。编译仅输出目标状态及改写后的 active 指令，不输出参考原始内容、观察、分析路径、排除词、评审或省略原因。不能保证编译的自然语言语义无矛盾，调用前人工复核。每次独立运行只加载当前签名和一个目标合约。若实际工具不支持所需能力，保持 plan_only，不虚称执行；对 grade 使用 plan 的节点/操作方案，不把 compile 文本当成已执行调色。

样例 `assets/reference-examples/`：两张本对话历史 AI 生成图的缩小副本，各含独立签名及三个可执行合约；仅用来示范反解与编译，不是实拍图、不代表视觉合格。用 `python scripts/reference_transfer.py plan assets/reference-examples/vermilion-signature.json assets/reference-examples/vermilion-target-press.json` 查看第一案。另有区域选框供数值辅助。各样例来源、范围及局限见 reference-atlas.md。
