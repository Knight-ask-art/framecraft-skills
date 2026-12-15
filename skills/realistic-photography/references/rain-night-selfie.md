# v1.0 雨夜自拍失败复盘与 v2.0 复测基准

此案例来自 v1.0 的一次实际生成与随后的人眼对照分析。没有完全匹配同场景、同机型、同曝光的实拍对照，生成图的内部提示词、EXIF 与处理数据也不可确认。因此以可见证据和保守推断为主，不把所有差异认定为物理错误。该失败图和用户私人参考照片不随包分发。

## 实际基准 A

任务：生成高难度普通手机自拍。设定：原创女性，雨夜便利店外，近距离手持；冷白店铺照明、暖路灯、湿地反射、远处车与行人，非人像模式，无额外补光和电影滤镜。生成结果呈正面近景、左侧明亮店面与货架、右侧暖灯与湿街、湿发和亮外套，多个背景元素在视觉上较完整。

| 已观察到的结果 | 优先原因假设（不是已测事实） | v2.0 修复规则 |
| --- | --- | --- |
| 人脸较均匀明亮，背景左侧和上方有强光 | 受光/补光关系表达不足；画外灯未知 | 先把主灯设置在可合理照到面部的前侧或允许明显背光；额头、眼窝、鼻影、衣领与眼部反射联动 |
| 背景冷暖明显，脸色相对中性 | 可能有强主体白平衡或额外调色 | 选择主白平衡基准，保留同一环境受光区的残余色差；不强制偏色 |
| 明暗区的皮肤、发丝、布面及货架细节均丰富 | 局部细节预算不足，成像模式表达不明确 | 按区域安排照度、焦点和运动导致的可见度，允许弱光发束和低反差细纹自然合并 |
| 衣服表面明亮，雨水高光密集 | 表面状态/反射可能过度统一 | 区分防水外壳、吸水衣料、湿发、皮肤、玻璃；水珠不全清晰、不统一成亮膜 |
| 暖路灯附近路面金色反射很醒目 | 可能是正常光源反射，也可能被美术化强调 | 以路面起伏/积水和光源几何为准，勿为引导线增加反光 |
| 便利店、人物、路灯、撑伞行人、车辆布局过于完整 | 拍摄者意图弱，生成器偏向精心构图 | 保留人物与原目标，但随机元素不必都出现或完整；让环境承担其正常功能 |
| 远处包装/文字不够可信 | 语义和分辨率约束不足 | 强调真实货架尺度和商品类别；近处关键字准确，远处可自然难辨，拒绝假装可读的乱码 |

A 的开发评估：符合雨夜主题，但成像、光场与整体随拍观感仍待修。无需沿用之前主观打分为精确评测结果。G6 仅部分可比；用户没有通过 v1.0 的摄影验收。

## B：同任务完整合约（复测用，不代表已生成）

- 保持：普通手机前摄、同类原创成年女性、雨夜便利店外、近距离手持、不用额外补光或人像模式。若用户要求同一角色，必须使用 A 作身份参考，禁止更换五官；若是新角色基准，明确不是同脸实验。
- 拍摄意图：发给朋友的一张随手自拍；停在店门檐下拍，而不是杂志拍摄。镜头在前方手臂可达距离内、略高或平视，近肩和衣领自然入画，不刻意扩大眼鼻或虚化背景。
- 光源账本：左前上方的店铺入口照明是主光（让身体朝其略转，玻璃/门口可在画面左边出现）；右远处暖路灯主要照街面，只提供很弱的右侧暖环境光。没有无来源的正面柔光；手机屏幕仅普通亮度，非闪光。近店侧脸更亮，远侧眼窝/脸颊暗些；眼中反光与灯位相容。若严格继承 A 的灯位且不能解释正脸亮度，则降低正脸亮度而不是增灯。
- 曝光：普通自动前摄，以脸可辨为优先但不照亮整张夜景；灯管核心和个别湿面高亮可以接近白，深街和暗发束失去部分细节。允许设备适当自动 HDR，不设定专用长曝光或强制多帧伪影。固定店框仍可清楚，远处移动者可略柔，不能所有雨滴都锐利。
- 细节：近眼与受光面相对清楚，背光肤质和深色头发细节较弱；湿发呈发束；外套可局部起珠但不涂满塑料光。近处玻璃门框和货架结构可辨，远包装与车辆细字受距离和反差限制。路面反射和店灯/路灯位置相容，粗糙面与小积水有不同效果。雨是否继续下以用户设定为准；本次选择雨刚停、檐下仍有零星滴水。
- 调色：店灯偏冷/中性，弱暖路灯留在局部，阴影保留合理残余色偏；不套青橙、胶片颗粒、电影光或广告磨皮。清楚而非故意低画质。

### B 的直接生图描述

“普通手机前摄竖幅 3:4，刚下过雨的晚上，一位成年女性在便利店门口檐下给朋友随手发自拍，手臂自然入画，镜头略高于眼睛，留出一些头顶空间和街道背景。她穿灰绿外套、浅色 T 恤，肩上黑色背包带，发梢略潮，嘴角自然微笑。左边玻璃店面和上方白灯照到她面向店的一侧，鼻下、眼窝和颈部有自然阴影；右边是暗树、远处路灯、车辆和潮湿人行道。普通自动拍照，脸清楚可辨、灯芯明亮，深色头发及远处低反差物体的细节自然减弱。外套肩部残留不规则水迹，其他区域按普通布料表现；路面大部分仍看得到铺砖纹理，灯下小片反射。背景保留近处门框、货架和街道结构，无额外补光、人像模式或后期。”

根据实际工具删减低优先信息，保留最关键光源、曝光取舍和身份锁定。不得承诺提示词中的参数已经被真实执行。

## 实拍对照与复测

优先寻找同类普通前摄、无闪光、夜间人工光自拍；再找便利店/湿路面场景实拍单独比较空间与反射。已有可追溯的多手机自拍测试可见 [sources.md]，选择其中 lowlight without flash 与 artificial light no flash；确认是普通模式还是人像模式，未知则记未知。雨夜环境实拍若为专业街拍，仅校准空间、光源及反射，不能直接用其噪声或色彩评价普通手机。没有匹配样本不做确定性相机反推。

复测时以 A 为基准，先保持角色/场景与普通前摄模式，B 改光场与由此产生的曝光/细节；后续 C 仅在 B 的光场成立后改善成像或构图。无法固定随机种子、机位或角色时注明混杂差异，不宣称严格单变量。对比 G0–G6：人物身份、空间、脸与周边受光、曝光、不同区域细节、湿材质、随拍目的。实际生成与用户确认之前，B 仍待测试。

## v2.0 实际失败与固定门槛（2026-12-14）

固定 O / 初始比较下限 B0 的历史路径为 `assets/rain-night-v2-baseline.png`（原 v2.0 生成图，非真实摄影，非通过样张）。本包不附原图。没有获授权且符合[固定哈希](anti-regression.md)的原文件时，固定比较记为 `hold`；可以独立撰写提示词，但不把文字复原当作身份参考或编辑源图。

历史记录：原文件竖幅，左侧便利店、右侧街道、自然轻微闭嘴微笑、灰绿色外套、浅色内搭及背包带。优先锁定脸与表情、衣着、店灯方位、原始画幅、环境几何和拍摄目的。局部材质与肤质状态保持原图，除非该轮明确针对它们修复。私人的实拍自拍照不打包、不作身份参考。

实际后续重试已观察到：横幅/店面左右互换、脸和表情变化、衣服样式变化；亮暗虽然改变但部分变成低调剧照；多次雨后重新生成使发丝和外套高光更强、路面更戏剧化。用户明确不满意并指出新图不及前几次。局部像素曝光对照保留结构但仍不足，且不属于独立生成提升。以上均未通过，不用作下一轮底图；不把 B0 宣称为已验收。

### 固定复验次序

- 轨道 E（严格编辑）：先确认 B0 真正作为源图且工具支持定向编辑；锁定构图和身份。仅修最早失效的光线/曝光链。若能力不足或生成漂移，判阻塞/退步，不反复改同一提示。
- 轨道 G（独立生成）：同等难度的普通前摄、雨后夜间、混合店灯/路灯、湿路及真实背景，直接生成，不用后期修图。若要求相同人物则必须有实际身份条件，否则仅能评价新图同场景难度，不能评价严格身份保持。以 B0 作视觉下限，不作实拍真实性证据。
- 两轨分开记录，不拿 E 的改善充当 G 的通过。G7 首先排除新出现的重大问题；G0–G6 仍必须成立。以可追溯且可比的真实手机弱光样张校准成像，以真实雨后街景校准环境，不能只与历史 AI 图比较。用户未认可不得宣布晋级或整版通过。

下一轮只保留核心拍摄意图和一项可见修复；B0 已有的湿发和衣着状态不再用重复的「雨珠、湿润、质感」加强。若连续两次失败，改用具备源图条件的编辑路径或明确报告当前工具局限；在没有新机制前不要继续同类抽样。

第二轮轨道区分：G-text 为完全无图像条件的独立文本生成，仅对照场景难度及真实感；Gref 为有核实图像条件的参考生成，用于同角色复测，不能计入 G-text；E 为可验证定向编辑。像素调整单独列记。G-text 不可能凭文字证明与 B0 为同一角色；用户要求同角色时必须同时覆盖 Gref/E 的身份保护，不得用 G-text 替代。三轨须登记可访问原始文件及哈希、执行路径、后期状态。详见 [防退化](anti-regression.md)。


## 第九轮：基准对照后缩减执行描述
实际查看 B0：头顶留白较多，人物脸位较低，店框和店檐延伸到上方，右街保留黑树和不均匀铺砖纹理；头发多为暗发束，外套为不均匀水迹，非全幅同样光泽。第八轮 E8-01 将主体和发顶放大，肩部/头发反光更明显，背景暖色反光更集中。为降低这些失真，只继承场景难度与拍摄目的，将正向描述收敛为本页 B 提示。保留夜间、混合光、潮湿地面、弱光前摄及同类构图，未以白天或棚拍替代。此变化属于新图描述，不声称固定身份或严格单变量实验；严格编辑仍须实证源图绑定。

## Round 10: conditional repair of face-light balance (not yet retested)

R10-A returned a 3:4 image with the intended store and street; the near paving and some jacket folds were less glossy than the previous horizontal candidate. In comparison with B0, the face appears more evenly polished and front-lit, the hair has more distinct bright strands, and the background is still very legible. The unknown internal input and changed character/pose confound a direct material comparison. Do not lower B0 or claim a pass.

Use this standalone recipe only on a verified new-input route. It preserves the same high-difficulty scene, and replaces redundant texture modifiers with a single face-light outcome:

> An ordinary 3:4 vertical front-camera photo sent to a friend after rain. An adult East Asian woman pauses beneath a convenience-store awning at night, wearing a gray-green rain jacket over a pale shirt and a dark backpack strap. She holds the phone at arm's length slightly above her eyes; include headroom, the storefront to the left, and the wet street to the right. She turns slightly toward the nearby store entrance, whose white overhead light illuminates the nearer cheek and upper shoulder. The opposite cheek and eye socket remain naturally shaded and readable, without a front fill light. Normal phone auto exposure keeps the face visible and the distant street dark. Some fixture cores are white. Dark hair falls in groups; the jacket has mainly matte folds with a few wet exposed patches. Nearby paving remains visible, with small irregular reflections where the lamps illuminate it. Relaxed everyday expression, ordinary phone focus, unedited color.

Keep the light direction and face visibility; do not add a second beautifying light, artificial grain or exaggerated contrast. The recipe is a hypothesis, not a proven fix. Do not attach the old image for the independent-generation track; only use an explicit authorized identity input for the separate reference track.
