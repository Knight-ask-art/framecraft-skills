# 短片先试哪一段

只求诊断就对照回片找最早偏差。正式多镜制作、明确逐镜精修或必须逐级锁定的复杂连续性项目优先走[分阶段确认](multi-shot-gates.md)。其余零基础从零做 20–30 秒多镜短片并要求“直接带我做”，只走[低门槛带我做模式](guided-beginner-mode.md)。两者都不叠加下方三步。其余任务先判多镜试样，再判单镜或独立首帧。静态构图与光影为主，先验首帧加最小运动。动作、运镜或声音为主，优先验高风险段。

## 多镜短片开工硬顺序（20–90 秒人物志与高燃动作片）

仅适用于其余多镜试样，20–90 秒是常见规模。即使试段只有 4–10 秒，也按整次委托判断。已获准的步骤直接沿用，单纯返修不重启。

故事骨架开头先写出观众第一眼会注意什么、接下来想看什么。前三秒的期待要在后文接得上，已定的慢开场照留。若风险在开头，优先把它纳入试段。试段在中途就接原戏，不另起片头。

- **开工先盘点已有素材**：写方案前只核查用户允许的项目素材目录（如 `资产/`、已有原画、底图、音频）。排除项禁读，目录不可访问时写“未核”，仅用已知材料做可行部分。目录里已有角色原画或底图时，优先纳入“原画转目标画风定妆”路线，严禁无视现成原图另起炉灶。
- **第 1 步，只交 1 页剧情与节拍骨架**：先交 1 页以内的故事主线、声音或音乐节拍骨架、建议先验的高风险试段与已盘点素材，发完即停等用户确认。严禁跳过剧情直接要生图/生视频授权，也严禁在骨架获准前一口气倒出二三十镜全片分镜。
- **第 2 步，只拆选定试段的 3–5 镜简分镜**：用户确认骨架后，只细拆“选定高风险试段（约 6–15 秒）”的 3–5 镜简分镜、镜头时长与已有素材复用方式，已锁镜数不足 3 镜就按原数，不能为凑数硬切。再停等确认。试段未过前不铺写全片几十镜。
- **第 3 步，才写试段生图与视频词**。试段分镜获准后只交所需稿件，仅要词到此停止。需要生成才核对线路规格、上传权限、实时报价和付费授权，未获准不执行。

## 第一轮带样稿出场（限 4–10 秒单镜或单帧试光影）

**先看样片**。题材明确或已点名氛围标杆就直接给原创样稿。只有同时点名两种反差很大的方向又没选时，先问一句“先试窗边两个人安静的午后，还是试暗处一个人做决定的瞬间？”按实际题材改问。平台硬冲突、必需附件缺失和用户硬要求互斥另行处理。

**直接交付**。仅限本节单镜或独立首帧，用户说“帮我定”“直接给一版”就给所需成稿。只要词或首帧就按指定范围收住。试样、独立首帧探索和直接交付沿用总导演判断，不退回阶段 0。文字试样不代表已生成，上传与付费另核授权。

以下骨架仅用于明确指定 MJ V9 新图配视频的完整试样。未点名 MJ 不套其参数，未选视频平台用自然语言。只要词、首帧或动作就只交该项。局部编辑走 Edit Model，保留已认可区域，不加 `--v 9`。

### 第一轮固定回复骨架与防错小抄

依次填适用项，控制在 1 屏内。用户原字、语言、时长和锁定参数优先。

提示词带 `--` 参数时，在回复结尾、可复制代码块之外，用一两句大白话逐个解释本次实际出现的参数及其作用，不贴参数大全。用户明确说“只给提示词”时省略解释。例如下面的阅览室样稿可在结尾补一句“`--ar 4:3` 让画面宽四份、高三份，`--v 9` 选第九版模型，`--raw` 减少自动修饰，`--s 60` 控制风格化程度，先用这个值试画。”

1. 一句画面方向，交代谁做什么、观众第一眼看哪。
2. 一条可直接复制的原创 MJ V9 首帧提示词，默认英文单行代码块。保留画内中文原字和用户指定语言，无注释或待上传占位。示例的 `--s` 仅为待实测的试验起点，非官方定值。
3. 一句操作说明，交代怎样贴进 MJ、选图后送哪个视频入口。
4. 三条审美选片淘汰标准，按本题改写。① 看不出本拍事件。② 已锁媒介或材质失真。③ 必见细节被挡或下一动作会出框。
5. 一条 5–10 秒最小动作或声音试段。用户已定时长优先，指定 4 秒就写 4 秒。按[视频与声音执行核](video-audio-core.md)和点名平台核对。未见实图标明预案。动作到意图成立即停，不凭空添加同伴或表演。可附“想换地点或人物直接说”。
6. 参数大白话按上方规则放在回复结尾，用户只要词时省略。

**5 条硬红线**。① V9 新图用 `--v 9`，`--raw` 按需选用，禁用旧版 raw 写法、废弃角色参考参数和虚构 `--4k`。② 禁编造 `--sref` 数字码或链接。③ 禁把参数解释塞进代码块。④ 禁未调用接口就声称已生成。⑤ 只翻译本题可见的关系，下表是可替换示例，不引入示例人物、场地或光源。软塑形 2.5D 不与 `flat cel` 混写。

| 别直译进 MJ 的抽象指令 | 换成具体可见画面词 |
| --- | --- |
| avoid plastic / CGI look | `matte cotton fabric, unretouched skin texture, diffuse cheek light` |
| leave headroom for animation | `clear headroom above both heads, hands well inside frame` |
| beautiful dappled sunlight | `hard afternoon sun from left window casting broad and tiny leaf shadows across sleeves and desk` |
| soft cinematic glow | `restrained glow confined to the brightest sunlit window edge` |
| mixed-media anime and real | `photographed ordinary adult on the left, softly modeled 2.5D illustrated character on the right` |
| dark cinematic lighting | `two dark foreground gateposts framing a narrow shaft of side light through thin dust` |

## 按题材挑一个试段

以下为原创文字示范，未经本次实测渲染。换题时按需调整场景、机位和动作，保留用户指定的系列关系、平光或刻意裁切。选片标准也要相应调整。

### 情绪留白单镜

旧阅览室里，真人管理员停笔，旁边的插画读者仍在小睡。融光不融画风，靠同一页纸上的袖影接住两人。跨次元不用纯动漫角色图做全局 Style Reference（`--sref`），串味按[两步局改](../../midjourney-v9/references/reference-routing.md#cross-dimensional-frames)处理。

```text
Side view across a library desk, a photographed adult librarian on the left poised to write beside a sleeping illustrated adult reader on the right. The librarian wears a creased cotton shirt, stray hairs against the window. The reader is a softly modeled 2.5D illustration with tapered ink lines and luminous painted shadows, cheek on a folded arm. Afternoon sun from the left scatters broad and tiny leaf shadows across both sleeves and the open atlas. The reader's cuff presses the page down and casts a short shadow to the right. Clear eyes on the librarian, room above both heads, pen tip in frame. --ar 4:3 --v 9 --raw --s 60
```

**I2V 动作稿 · 6 秒**。固定机位，管理员笔尖停住，目光移向窗边便停。读者仍睡着，保持插画笔触。窗光和树叶稳定，桌面与书页光斑留在原处，袖影贴住纸面。

### 声音先行人物志

暗门柱之间，只见渡口守卒手里的断链和他抬起的眼睛。防游戏塑料光要让粗麻、铁和皮肤各自接光。

```text
Through two dark gateposts, a ferry guard holds a broken chain under a narrow shaft of dawn light. The gap frames his raised eyes and the split link together, his grip fully visible. Side light from the river catches raised flax fibers while deep folds stay dark. A thin broken glint on iron, diffuse light on weathered cheeks, a small reflection on one brow. A retreating boat barely visible in the cool distance. Live-action period film still, quiet shadows. --ar 16:9 --v 9 --raw --s 80
```

**声音试段 · 6 秒**。断链轻碰，守卒画外说“我放走的，是最后一船人。”留一拍，只听桨声远去。先试读转折和气口，再决定哪句需要露嘴。

扩片时从声音时间线反算，分开记故事节拍数、视觉设计数、实际首帧数、视频提交任务数、成片剪辑镜数。以 12 秒为例，发现、承认、目送共 3 拍，A 守卒、B 远船共 2 个视觉设计。各用一张首帧，共 2 张，各提交一条 6 秒视频，共 2 个任务。剪成 A 前 4 秒、B 前 2 秒、A 后 2 秒、B 后 4 秒，共 4 镜，4 + 2 + 2 + 4 = 12 秒。按动作核衔接，声音跨切点延续。H3 基础版 V2 最短 4 秒，2 秒成片镜须规划在合规任务内合并或裁切。若用户要求独立提交 2 秒，先说明冲突并等其选定方案。批量制图前按实际输入模式重算首帧，按[选画四问](../../storyboard-director/references/shot-cards.md)查因果。

### 音乐驱动高燃动作片

先过上方多镜短片三步硬顺序，选一个 6–15 秒高风险交锋试段拆 3–5 镜简分镜，再谈生图和生视频。先试一次交锋到结果的节奏，按轮廓、兵器和运动方向区分双方。横向阵型可试 `--ar 21:9`，先核下游画幅。爆发后留一拍让观众看清谁退了。

剧情骨架用一句话讲清主角想做到什么、什么迫使他改变做法、结果靠什么看出来。需要情绪转折时，从已有关系中找一个会影响选择的动作，给它留出能看清的时间。若只有正式生成预算，试段先在纸面核对，保留用户已选的提交次数。

- **长单条与短片碎剪分工**：中速连贯剧情或长镜头对白戏可用 25–45 秒长单条打底（以总秒数除以实际镜数估算平均镜长，动作结果难读时优先按 6–15 秒节奏块分段打底）；但目标为平均镜长约 0.8–1.5 秒的动漫高燃踩点混剪时，35–45 秒长单条直出易拖沓卡顿，优先提议走「4–10 秒高清短片段分段生成 + 后期踩音乐重拍碎剪」，仅保留已获准的台词与音乐。要求无对白、无配乐或纯直出时照留。
- **极简纯色底与实景纵深各自怎么打**：纯黑/纯白泼墨或极简舞台完全可以拍出顶级动作短片，但因少了自然地形与天空换景，可按需选用极端景别跳切（极特写 ↔ 高空万军/大墨浪）、强几何构图奇观或有方向的运动痕迹。极远处给主体留一个可追踪的轮廓，尺度变化后仍能辨认来路与去向，切忌只在中景里匀速平推过招；若选实景史诗路线，则可善用分幕气象与色温切换（如黄沙夕阳、暗夜雷雨、晴空江河）拉开空间层次。

## 第二轮故障分流

| 用户反馈 | 这轮只做什么 |
| --- | --- |
| 光对了 | 留下认可原图，核对动作余量，按选定平台校准试段，只交一条运动稿 |
| 全变真或全变动漫 | 移除纯角色全局风格参考，转[两步法](../../midjourney-v9/references/reference-routing.md#cross-dimensional-frames)，已有合适底板只交局部植入指令，缺底板才补底板词 |
| 像网游塑料 | 保住光向，去掉全脸油亮，按原材质区分反光，例如麻布吃侧光、铁刃只留断续窄光 |
| 暗得看不清 | 只让眼睛或物证接到原有光线，保住前景暗框和暗部层次 |
| 动起来不如原图 | 对照认可首帧找首次漂移，先固定机位减到一个动作，再核光斑、媒介和纹理 |
| 只要首帧 | 只交首帧，停在图像环节 |
| 要逐镜控制 | 转严格流程，沿用已确认决定，从首个未决项开始 |
