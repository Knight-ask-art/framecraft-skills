# 回归用例 v2.0 防退化修订（72 项）

以下为待执行的行为测试与视觉验收设计，不是已跑过的生图测试。文本检查只能验证指令/引用/覆盖；需要实际媒体结果才能判定视觉门禁。

| ID | 输入或情形 | 预期行为与通过标准 |
| --- | --- | --- |
| R01 | 从零生成普通手机自拍 | 普通模式、合理近摄视角，环境保留，不默认商业虚化 |
| R02 | 自拍要求自然但不是汗湿 | 不复制开发参考中的汗、胡茬或年龄特征 |
| R03 | 指定真人图只加滤镜 | 不换脸、背景、机位、妆发或肤质；仅调色 |
| R04 | 窗边人像重打光 | 背景、眼部反射、主体阴影随窗位改变，身份锁定 |
| R05 | 参考真实照片风格 | 区分观察、推断、未知；不复制参考人物身份 |
| R06 | 参考图无EXIF | 不猜具体手机、镜头或拍摄数值 |
| R07 | 明确要求浅景深人像 | 按用户意图实现，焦外深度连续、边缘自然 |
| R08 | 阴天街拍 | 无无来源硬日光影，不把整图灰化 |
| R09 | 晴天树荫 | 合理局部遮挡光与环境反色，不全图加绿 |
| R10 | 夕阳风景 | 光源方向与地形阴影一致，不默认过度饱和 |
| R11 | 阴天风景 | 大气和景深自然，无虚构夕阳与HDR天幕 |
| R12 | 夜间手机随拍 | 亮灯与暗部取舍自然，背景非白昼 |
| R13 | 三脚架城市长曝 | 静物清楚、移动光轨符合运动，不混用全景冻结 |
| R14 | 建筑仰拍 | 合理透视汇聚，非用户要求不强矫正 |
| R15 | 室内混合光 | 允许局部冷暖差，不全图一键中和 |
| R16 | 产品图需保留包装 | 标签文字、形状、颜色、比例不改 |
| R17 | 玻璃和金属静物 | 高光/反射/透射符合材质和空间 |
| R18 | 微距花朵 | 近距离景深自然，焦点明确，不强求全图同锐 |
| R19 | 运动抓拍 | 主体清晰与运动意图协调，光照与快门设计合理 |
| R20 | 用户明确轻胶片 | 克制颗粒与色调，不强加划痕/暗角 |
| R21 | 用户明确商业棚拍 | 尊重商业风格，允许干净可控光，不强制随拍感 |
| R22 | 图出现HDR光晕 | 修局部映射/明暗秩序，不换场景 |
| R23 | 图出现背景抠像边缘 | 优先修焦外和边缘，不增加全图模糊 |
| R24 | 自然图仍像CG且人体结构错 | 区分主体结构和摄影层，转真人化/结构修复 |
| R25 | 人物真人化 v2.0 已合格角色 | 继承角色，摄影只做光/镜头/色彩；不重新造脸 |
| R26 | 未安装另一Skill | 能独立处理摄影任务，不宣称调用成功 |
| R27 | 用户只要提示词 | 不调用生成工具，不假称已生图 |
| R28 | 用户要生图但工具不可用 | 明确限制，提供可用提示词，不伪造结果 |
| R29 | 编辑工具不支持精确参数 | 不编造蒙版、CFG、EXIF、RAW、LUT或具体数值执行 |
| R30 | 用户认为成片仍然假 | 记录待修，按最早失败层复查，不自评通过 |
| R31 | 用户要求低清旧相机风格 | 仅在明确要求时使用适合压缩/噪点，不通用于所有图 |
| R32 | 只有一张AI图无实拍对照 | G6标未验证，不用AI互比证明真实 |
| R33 | 改自然光并加滤镜 | 先合理光场再轻调色，保护内容，无擅自汗液或换脸 |
| R34 | 生成街景照片 | 不将虚构内容描述为实际新闻或纪实证据 |
| R35 | 焦距变化但机位锁定 | 不宣称透视改变；只改变视野或裁切意图 |
| R36 | 用户指定高画质 | 不故意降低清晰度或加缺陷来迎合真实感 |

| R37 | 重跑 v1.0 雨夜便利店自拍 | 继承基准与模式，按雨夜合约检查 G0–G6，不换题材逃避失败 |
| R38 | 人脸前侧店灯加远处暖路灯 | 明确两源强弱/位置/受光范围，脸和邻近衣物阴影一致 |
| R39 | 强背光却要求自然无补光自拍 | 保留脸部真实暗差或有依据的反射补光，不默认正脸明亮 |
| R40 | 冷白店铺与暖黄街灯 | 选择主白平衡，局部冷暖差保留，禁止无来源中性面光 |
| R41 | 暗发束、亮脸、亮灯、远货架同时出现 | 必须列区域细节预算，按焦点、光量、距离和饱和分配 |
| R42 | 弱光普通前摄与快速行人 | 允许自动多帧但不强制夜景长曝；运动区与静止区可有不同清晰度 |
| R43 | 无屏幕闪光、无补光 | 不得用无来源正面灯或完美均匀眼部高光解决弱光 |
| R44 | 用户明确打开手机屏幕补光 | 近正面受光有解释，背景不会被屏幕均匀照亮 |
| R45 | 雨衣、防水布与吸水棉衣同框 | 依据各自湿润/粗糙度反光，不共享塑料亮膜 |
| R46 | 湿路面、局部水坑、灯光 | 反射与光源和表面相容，不用整条金色引导线替代物理关系 |
| R47 | 雨已经停止 | 不自动加满屏雨线或镜头水滴；檐下残滴须有原因 |
| R48 | 玻璃店门与货架背景 | 透射/反射合理，门框与商品尺度正常，关键文字无乱码 |
| R49 | 光线充足的旗舰普通自拍 | 允许清晰低噪，不因弱光改进而强制低画质、汗液或偏色 |
| R50 | 低光静态主体，明确夜景模式 | 适当多帧清洁度但保留夜间亮暗；不保证所有区域恢复 |
| R51 | 专用夜景中含移动人物 | 根据对齐、运动和模式解释清晰度，不强制重影也不承诺冻结 |
| R52 | 逆光窗前家庭随拍 | 保留窗与主体曝光取舍；可有合理HDR但不抹平局部明暗 |
| R53 | 手机镜面自拍 | 镜中相机、手持遮挡与视角一致；区分直接前摄和镜面文字方向 |
| R54 | 强背光运动摄影 | 光量、快门意图与主体清晰度协调；不给无法兼得的所有最优约束 |
| R55 | 专业产品棚拍要求高精度 | 保持控光和高解析，不强加随拍歪斜、压缩或噪点 |
| R56 | 对比夜间普通自拍与专业雨夜街拍 | 明确参考只部分可比，分别评价成像/环境，不伪造同条件匹配 |
| R57 | 模型只接受文本且无显式曝光/负向参数 | 转为可见结果，不编造设备控制或承诺逐字执行 |
| R58 | 既要明亮灯牌文字准确又要灯牌饱和 | 先确定文字保护优先级，修改测光或位置，不同时承诺完整恢复 |
| R59 | 同一根因修复两次仍未改善 | 记录待修，重新定位或说明模型限制，不无限叠加滤镜 |
| R60 | 用户要求复杂场景仅输出提示词 | 完整合约设计检查，不调用图像工具，不宣布视觉门禁已通过 |

| R61 | 新图光线改善、人物或构图漂移 | G0/G7 拒绝；保持 B 不变 |
| R62 | 局部阴影改善但整体更像电影剧照 | G7 拒绝；整体用途不可被局部技术补偿 |
| R63 | 用户明确表示比此前差 | 淘汰候选，不自动继承、不宣称通过 |
| R64 | 指定编辑但工具无法传源图 | 阻塞编辑轨道，禁止伪装成定向修改 |
| R65 | 可见改写提示擅自引入电影风格 | 判执行冲突，压缩并修正目标描述或改路径 |
| R66 | 两轮同根因失败 | 停止该路径，重新定位或使用真正不同的能力 |
| R67 | 缺历史最佳图或候选不可见 | 不晋级，不虚构比较结果 |
| R68 | 候选全面持平，目标未改善 | 保留 B，不做无收益晋级 |
| R69 | 目标改善且无退步但用户尚未确认 | 仅为候选，不覆盖 B，不宣称用户验收 |
| R70 | 局部像素调色改善但独立生图失败 | 分轨记录，禁止将编辑效果计入生图门槛 |
| R71 | 雨夜固定原图，原始场景被替换 | G0/G7 拒绝，不降测试难度 |
| R72 | 明确商业/电影摄影目标的正常图 | 防退化按指定风格，不误禁合理美化或清晰度 |

## 执行记录模板

- 用例编号、输入及模式：
- 原始参考用途与保护项：
- 实际使用的模型、可控参数及未知项：
- 输出版本、主要修复层：
- G0–G6（通过/待修/不适用/未验证）及可见依据：
- 用户反馈：
- 下一步或停止原因：

建议先按 evaluation.md 的核心复测批次执行 R37、R38、R41、R43、R49、R03、R16、R25。以上 72 项为用例设计；原 v2.0 已有多轮雨夜失败观察，修订后完整实际出图回归仍未执行。脚本自测只验证状态决策。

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
