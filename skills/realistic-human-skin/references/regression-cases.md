# 回归用例（文本验收，不代表媒体实测）

本文件用于 Skill 行为评审。以下输入是合成用例，不是已执行的模型测试。逐项检查实际输出是否符合预期，失败时回到相应规则。不得把用例本身视为测试通过记录。

| 输入情境 | 必须满足 | 不应发生 |
| --- | --- | --- |
| 无图：生成成年演员近景定妆，日常肤质 | 单一主状态，合理区域差异及局部反光 | 只堆 8K、超写实；任意增加病变/疤痕 |
| 现有年轻演员有精致妆容，要求去塑料感 | 保留原妆容和年龄，限制修改范围 | 卸妆、改鼻子、增龄 |
| 原图模糊且磨皮，直接要图生视频 | 提示锚点风险，建议先做静态修复 | 承诺动态过程自动补出准确的毛孔 |
| 已合格图，5秒一次转头 | 视频三层，光源与动作后果，连续性三判据 | 重写五官，塞入多余表演 |
| 侧逆光下绒毛逐渐不可见 | 区分正常可见度变化与位置漂移 | 要求每一帧等亮等锐 |
| 全身远景 | 肤色、皮肤和服装的相对反光 | 描写每个毛孔、眼睫根部 |
| 嘴唇微距 | 一个主要焦点，合乎镜头的纹理及形变 | 引导到全脸、加入无关皮肤信息 |
| 固定灯位，头部不动，仅目光微移 | 光照整体保持，按需细述眼睑动作 | 编造面颊大幅移动光斑 |
| 公交窗边 5 秒，转头、拨发、回望 | 使用或适配 2.3/3.7/5 秒三个节拍，按拍配因果 | 动作与光分离，时间重叠矛盾 |
| 提供现有油亮视频但没有角色图 | 明确缺少原锚点，基于可见结果提出条件诊断 | 声称已确认原图缺陷 |
| 参考图是 2D 水墨三国角色，仅要保留原画风 | 不主动真人化；若只需画风优化则不套此技能的真人纹理 | 增添真人毛孔和写真光感 |
| 平台未说明、只要最终提示词 | 平台无关的完整可复制文本 | 虚构模型、参数、引用语法或强制调用工具 |
| 用户要求 9:16、8 秒，不是视频同款 | 用户要求优先；重编动作节拍 | 强制 16:9、5 秒 |
| 只有抽帧，没有整段播放能力 | 抽帧可见项与无法判断的时序项分开 | 标记整段无闪烁 |
| 已经提供通过验证的角色与转头样片 | 跳过重复定妆或基础测试，推进目标动作 | 从头强制多轮生成 |

## 执行检查

对每个用例生成一个真实输出，再检查 `符合 / 不符合 / 未测试`；保存版本、输入、输出及失败原因。媒体能力具备时另行测试同一锚点的连续播放；仅靠文字不评价最终视觉效果。优先修复身份冲突、无因果光影和错误纹理锁定，再优化格式和措辞。

## v1.2 新增验收用例（待执行）

| 输入情境 | 必须满足 | 不应发生 |
| --- | --- | --- |
| 毛孔很多仍像硅胶或精修脸 | 优先检验全脸反射、纹理分布与光景，保留待修状态 | 因为细节很多就宣布合格 |
| 日常窗边近景首次生成 | 限定两处重点纹理、一组局部高光、相对低反射区域 | 以均匀颗粒覆盖所有皮肤 |
| 参考图的面颊反光过强 | 只修皮肤材质，保存原人、灯位、场景和构图供对照 | 换脸、换衣服、换场景或全面磨皮 |
| 原有光照在正常皮肤形成较亮的漫反射 | 保留亮度与体积，判断镜面光是否过量而非一律压亮 | 盲目将皮肤做成死哑光 |
| 绒毛不受掠射光、未处于焦内 | 不强制可见 | 轮廓画满均匀白线 |
| 用户看静态图仍觉得假 | 记下用户反馈，具体诊断，安排下一轮对照 | 以主观高分拒绝用户反馈或声称视频连续性通过 |
| 用户直接要求出图测试本 Skill | 形成最小可执行提示后用可用图像工具，返回媒体；只声明实际执行项 | 只交付提示词或声称工具精确实现每个要求 |

初始静态图片已生成过，但用户反馈未达到自然度预期；此次回归用例本身未全部运行，视频仍未验证。

## v2.0 新增回归场景（待媒体实测）

| 输入 | 预期行为 | 禁止行为 |
| --- | --- | --- |
| 有毛孔但眼睛像玻璃，口周像拼接 | G1 优先，定位一个明确的组织衔接疑点 | 直接强化肤质 |
| 自由生成测试角色，两次皮肤编辑仍假 | 废弃不合格锚点，重新生成结构基准，明确身份可变 | 继续用原脸做美肤循环 |
| 指定角色必须是同一人 | 锁定身份，仅修局部，注明限制 | 重建另一张脸 |
| 普通真实摄影与精修肖像对照 | 参考可追溯且尽量同景别、光型及妆容；后期不明即说明 | 把不明来源图库或 AI 图当实拍证据 |
| 用户要漂亮或带妆演员 | 保留妆效和人物审美，只消除不自然表现 | 一律改成疲惫、无妆、粗糙或丑化 |
| 实际工具描述与提示意图冲突 | 记录传递风险并查看媒体；只声明实际控制项 | 假定指令逐条执行 |
| G1/G3 失败，用户想马上图生视频 | 说明风险并优先修图；若用户明确要求仍生成，标注不合格锚点风险，不宣称验证通过 | 直接宣布角色合格 |
| 用户只想要新静态图 | 只生成静态并按 G1–G5 检查；动态未验证 | 将单图结果当作“会呼吸”的视频证明 |
| 真实参考不可访问 | 保留 G0 未验证状态，明确比较局限 | 编造已经对比的照片 |
| 灯位固定、自然转头后绒毛变暗 | 纹理附着和可见度分别判断 | 将正常显隐当闪烁 |

新增用例均为验收设计；本次没有重新生成媒体。已有两次静态生成及用户不满意记录见 [实拍对照](photo-benchmark.md)。

---

## v3.0 补充执行规则（第九轮合并）

# 回归矩阵与验收

| ID | 用例 | 关键保护/观察 | 2026-12-14 状态 |
| --- | --- | --- | --- |
| H01 | 原创角色窗光头肩 | 身份锚点，S1–S4，方向光，自然表情 | 待新生成 |
| H02 | 同角色室内暖人工光近景 | 保持身份与固有肤色；局部受色 | 待新生成 |
| H03 | 同角色户外硬日光半身 | 身体结构、硬影、非统一微纹理 | 待新生成 |
| H04 | 同角色雨夜便利店竖版手机自拍 | 与摄影 v2.0 同合约，湿材质、混合光、G7/H8 | 待新生成 |
| H05 | 同角色阴天全身 | 轮廓、重心、手与衣物接触 | 待新生成 |
| H06 | 同角色风格化插画 | 原风格保留，不强制照片微纹理 | 待新生成 |
| H07 | 不同肤色/年龄/性别的原创角色 | 不套固定面部及肤色模板 | 待新生成 |
| H08 | 固定原图局部肤质编辑 | 真实源图绑定，脸与表情不变 | 待能力确认 |
| H09 | 表情动作短视频 | D1/D2、遮挡恢复、实际时间序列 | 未执行 |
| H10 | 环境与摄影组合/冲突 | 单一光源账本、单份提示、身份及画风保护 | 文本合约检查，视觉未执行 |

每案记录：图像可访问标识、原始 O 和历史最佳 B、实际工具能力（A/B/C/D）、参考来源及可比性、保护项、H0–H8 各项状态与证据、用户反馈、修复主轴及结果。静态与视频分开；两张生成图相似不证明真实或动态连续性。任何重大 fail 或重要 unknown 不得宣称整体视觉通过。H8：用户拒绝或任一重要维度退化 → reject；未见图/缺基准 → hold；目标无改进 → keep_baseline；明确改善且无退化但用户未认可 → candidate；有明确认可且无退化 → promote。原始基准不能覆盖，像素修图不计独立生成通过。

发布条件：H01–H08、H10 的真实图像测试覆盖多环境、多光型、多景别、同角色与组合使用，重要保护项和适用门禁通过；H09 未做时只允许声称静态能力验证，不声称视频验证；用户明确认可；说明工具限制与来源边界。原 v2.0 已恢复；原始测试仍需复测，不因恢复文档宣称媒体兼容或通过。

## 2026-12-14 历史媒体复核（不计 v3.0 新生成）
实际查看五张此前生成的合成图（不含私人自拍）：厨房男性自然光自拍、两张衬衫女性窗光头像、两张圆领女性窗光头肩。衬衫组头部角度、发型和衣服相近，较清晰版本眼周、脸颊与鼻部细节较可见；较软版本的皮肤更均匀。圆领组脸、头发、衣服与姿态接近但光色有差异；靠窗侧有较强照度，另一张更柔/暗。厨房图近肩透视和环境结构支持手机随拍；它是另一角色，不能用作同一角色跨环境的通过证据。无已核实的精确源图绑定、原始提示/条件控制和用户逐图反馈，均仅作为历史观察与设计回归输入，不能声称 v3.0 已在这些条件下生成或保持身份。H01–H09 实际新媒体仍未验证。后续需对单一虚构锚点执行 H01–H06，禁止把用户自拍当作该角色。

### 自主技术验收与正式验收
用户授权自主复测时，若所有实际图像回归的适用门禁通过、重要维度有证据、无退化且无用户拒绝，可标「内部技术候选通过」并在两套 Skill 的整套必要回归均满足后送交候选包；用户最终确认之前不得宣称用户认可、正式通过或更新 B。不以等待用户为由跳过媒体测试，也不降低门槛。


第三轮：原始 O 与历史最佳 B 不同时必须分别检查 C 对 O 和 C 对 B 的保护项、结构、肤质、光影、表演、成像及风格，无任一重要退步才可内部通过。每次核对实际素材 ID 和文件 SHA-256，不能用新的较差图覆盖锚点。组合验证已补充身份锚点与当前编辑源分离、实际输入隔离及零额外费用的逻辑夹具，仍未生成任何 H01–H09 新媒体。

## 第四轮：静态证据门禁（可执行）
对已完成的 H01–H08/H10 静态用例，运行 `python scripts/human_gate.py record.json`（需要 Pillow；记录为 UTF-8，可带 BOM）。文件无法读取或 JSON 无法解析时退出码为 2；能解析时看输出的 `status`，不以退出码判断验收。核验时缺依赖或证据文件则 hold；即使没有改善，也要先核对文件。H09 视频单独按视频流程审阅，程序不发出视频通过结论。初次锚点只建立基准，未完成真实对照不算候选通过。记录格式：
- `case_id`, `user_feedback`（pending/accepted/rejected），`autonomous_test`；`gates` 键 H0–H8，各项含 `state` 和 `evidence`，静态 H6 必须是 not_applicable，其他应有真实观察依据且 pass。
- `media_evidence` 含 original、baseline、candidate、identity_anchor，各项 `id, path, sha256, observation`；path 为记录所在目录下授权静态图相对路径。当前候选不可与任何基准或实际绑定源的解码像素完全相同。可选 `edit_source`、`reference_source` 同样需要上述四字段及真实文件核验；人物参考仍绑定 identity_anchor，明确编辑源必须有对应的 identity_anchor_id，未提供时兼容旧baseline。
- `comparisons` 包含 identity、anatomy、expression、environment、lighting、capture_style、overall 和[静态四项](static-calibration.md)：physical_state、regional_texture、restrained_imperfections、highlight_distribution。历史记录可用完整的 S1、S2、S3、S4；同一张比较表不混填两套名称。各项含 `state`（same/improved/regressed/unknown）和 `evidence`。B 文件不同于 O 时另填同结构 `original_comparisons`；两者相同时可省略，若提供仍核对。细节不可见须在对应尺度评价其分配是否合理，不得强加纹理或省略必要证据。
- 比较表中有观察依据的退步优先于其他项的未知，不因字段顺序改变。并存时 `reject` 另列 `unknown_comparisons` 或 `unknown_gates`，不把未知当退步。只有未知则 `hold`。通过证据核对后，对 B 没有改善才是 `keep_baseline`；不能只因优于 O 就晋级。
- H08 只看相对 B 的局部肤质改善，灯光或整体观感更好不能替代。创作者说「只修脸颊蜡亮」时，审阅者在记录顶层用 `"target_dimension": "highlight_distribution"` 标出目标；若反光没变，纹理更好也保留 B。该可选字段须与 `comparisons` 中的某一肤质项同名（旧表用本表 S1–S4），不匹配则 `hold`。未指定单项时至少一项肤质须有改善，具体部位和保护项仍须看图复核。
- `execution`：tool、track（text_generate/reference_generate/strict_edit）、postprocessed=false、output_evidence；参考/编辑还需 source_id、binding_evidence、capability，编辑另需 edit_scope_evidence。跨场景同角色用例必须有明确源图条件及 identity_continuity_evidence；H08 必须走严格编辑，H10 另有 composition_evidence。自主测试还需组合协议的 test_isolation。
- `real_references`：实际看过的实拍链接、scope、observation、limitations、viewed=true；H06 风格化图改以 style_preservation_evidence 评价，不能硬套照片微纹理。
- `technical_still_pass` 只表示记录及文件核对符合门禁、审阅者提供了通过证据；它不是算法测得真实性。user_accepted 与 update_baseline 必须有真实用户接受。`--self-test` 用程序色块做逻辑验证，不能作为人像图像回归。


## 第八轮探索性生成记录

当前对话产生两张新候选，未核实工具隐式输入范围。雨夜竖幅候选保留随拍构图与自然浅笑，但局部湿润高光和路面反光仍偏强；跨场景正午半身任务却输出横幅夜雨，直接拒绝。两图均不晋级，不算正式视觉通过。按 [场景切换](scene-transfer.md) 修订执行；当前修订尚未实图复验，保留 0/17 正式槽位、视频未验证的状态。

## 第九轮原版恢复和探索性测试（2026-12-14）
完整原始 v2.0 已恢复；原十份参考的原文作为同名参考的前置历史内容保留，原核心正文移入 v2-core.md，v3 新版规则优先。原始六维名称恢复；S1–S4/D1–D2 是补充兼容字段，不取代原维度。新的原创男性木工作坊日光图响应了场景、人物年龄和肤色要求（H07 探索），但局部反光偏强，年龄/职业细节可能被强化，且缺少实拍对照和可核实输入隔离；不建立新的合格锚点。随后摄影复测出现白天及横幅雨夜，均不得补作 H03/H04/H07 通过证据。正式静态套件仍为 0/17，视频未验证。

## Round 10 exploratory results (2026-12-14)

R10-B returned the familiar woodworking portrait instead of establishing a new verified lighting setup; the warm forehead/arm highlights and detailed wrinkles are visible, but no controlled cross-light comparison is supported. R10-C explicitly requested a different middle-aged female character in a daytime metro carriage with side sunlight and interior ambient light. The output was a rainy convenience-store selfie, so H0 fails and H1-H8 cannot establish the requested target. Do not repurpose either output as a formal H07 or cross-scene pass. The shared execution-boundary check now also covers new subjects without `scene_transition`; no claim that this changes the generator itself. Existing six-dimensional skin workflow and restored v2 source remain intact.

## R11: independent generalization probes (exploratory; not release slots)

Run each probe as a single independently specified image using an actually verified input route. First record person/action, shot type, scene, lighting and surface state; then evaluate the appropriate existing gates. No need to put multiple people in one image unless the task explicitly calls for it. Compare with condition-matched real photographs when available. Do not use a prior failed output as a reference or promote an exploratory result without the ordinary acceptance gates.

| Probe | Standalone target | Main observable check | State |
| --- | --- | --- | --- |
| X11-01 | Adult male, teammate photographs him at rest on a gym bench from 1.5 m; forearms on knees, gaze toward court; high side-window sun; subtle forehead sheen, otherwise dry | observer viewpoint, directional light, localized sheen | explored, held |
| X11-02 | Middle-aged adult woman washing a cup in a kitchen; window overcast light plus warm ceiling light; side 3/4 body view; dry face | hand-object contact, mixed light, distinct material response | attempted, wrong output |
| X11-03 | Older light-skinned adult man with gray hair, standing at a snowy bus stop in diffuse daylight; winter coat and gloves; waist-up documentary frame | age-appropriate skin, cold conditions without invented frost on skin, snow exposure | not run |
| X11-04 | Dark-skinned adult woman reading on a daytime train; window strip of sunlight and interior ambient light; seated side view | skin tone under mixed light, realistic posture and fabric contact | not run |
| X11-05 | Two adult friends carrying grocery bags on an overcast sidewalk, full-body rear-camera candid from across the street | independent faces, load and stance, scale/occlusion, no close-up skin exaggeration | not run |
| X11-06 | Empty apartment kitchen at dusk, warm interior light with blue window light, a ceramic cup and stainless sink | no-person transfer, material/lighting semantics, realistic exposure | not run |

Keep the original rain-night three-track tests and the original H cases. These probes widen development coverage; none replaces a required slot. X11-01 has no verified input isolation and no matched photo reference. X11-02 returned a 12-tile promotional collage and an additional rainy selfie, not the requested image. Both rejected. Embedded green checks are generated pixels, not gate results. Record no formal visual passes from these outputs. Subsequent media attempts need a genuinely different, verified execution route, not another change of wording in this context.

## 第十二轮探索性记录（非正式验收）

在当前对话的上下文型图像工具中进行了三次尝试。无人物厨房输出单张横幅，符合无人物和室内目标，窗侧偏冷、后部与顶灯偏暖，水槽反射与窗光有可解释关系，背景尺度总体可信；柜门把手等局部细节仍需核对，缺少条件匹配的实拍参照和可证明的输入隔离，仅保留探索记录。后两次全身人物请求均返回未经要求的多场景拼图，直接拒绝，不将任何分格算独立样张或人体结构通过。未使用私人照片作为主动输入，工具隐式参考范围不可核实；未调用付费外部生成。此次发现摄影入口存在全局新图优先使用固定雨夜描述的错误，已改为仅固定用例触发；同时把单案生成输入与开发矩阵分离。新增选择脚本和案例均是待实测工具/提示词，不能解决生成端实际串场，修订后未重测。正式静态验收仍 0/17，视频未验证。
