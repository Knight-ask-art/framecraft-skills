# 一张卡是否合适：先看证据，后看颜色

不给创作者填表。先从已有简报、原图或获准参照提取一件最重要的配色任务、交付媒介及不可改项；把不明确的现场事实留空，不把描述成真的灯、雪地、品牌色或肤色当成已确认事实。只有当缺少的一个事实会改变方案时，才问一句。能安全地只给文字关系，就不要要求上传参考。

1. **把目标放到一个区域。** 对人物，先锁肤色、妆面、衣服和脸上受光，再选择背景、非身份反射或既有道具承载卡色。对商品，先锁品牌、标签、产品本体和材质，再给台面、包裹外的背景和既有反射层分色。不要用色卡替产品色、肤色或材质定数值。
2. **逐项排除，别只看匹配词。** 同一个冷暖词可能是原本存在的双色光区，也可能只是背景情绪。夜间琥珀街灯与室内冷窗、钨灯是不同光场；未确认两区，不套多光卡。只给衣料轮廓时，不拿“逆光”卡重新补脸。对白线稿、商品严格白底或禁止暖调，任何冲突直接不用。
3. **解释一处关键取舍。** 交付一张主要卡和一条“为什么更近候选不合适”。如果两张都成立，例如同时有逆光和暗衣，先决定应解决的是面部轮廓还是衣脸边界；不把两张一起发，也不从列表顺序猜。邻居本身仍通过时，只报告它也行，别编一个拒绝理由。
4. **辨别比例与图像。** `ratio_diagnostic` 说明面积卡上每色色号、设计权重、1000 列中的名义宽度、相对亮度极值和主/小面积色。里边的 sRGB Y 只描述参考板，不给是否“好看”、监看亮度、肤色色值、品牌色误差、字幕通过或成片像素面积评分。渐变边界动了像素的统计阈值；人数、景别和画面分区都不由色卡条宽规定。无可承接对象就减弱或放弃点色。
5. **没有安全匹配不凑卡。** 保留原方案，或给限定到可调整区域的一句文字。严格黑白成片可借灰阶关系，二值黑白线稿不套渐变。

## 用户要求惊喜画风或几版视觉方向时

只在用户明确要开放风格探索、随机试一个方向或比较不同视觉语言时使用。先保留已定的题材、身份、构图、原字和交付媒介；从实际可访问且获准的参考中，把要迁移的色光、边缘、纹理、明暗和留白关系与参考中的人、地点和物件分开。不确定是光场还是后期色彩的属性标待核，没见图不能说已提取。参考若已有锁定风格，不为求新奇改掉其标志性关系。

按用户留出的空间选一个可以比较的主要变量：媒介允许变化才比较媒介；媒介已定就比较表现方式（如边缘硬软与疏密、材质的笔触或明暗组织），不能拿不兼容的随机搭配充数。每版写明画面会有什么可辨的差别、仍保留什么，以及对交付用途的影响。只要一个惊喜方向就只给一个文字建议；若用户确实要随机抽取但没有可用抽取工具，明示当前是导演建议，不冒充抽签结果。明确要多版才交多版，不按默认选卡流程硬塞卡，也不自动调用随机脚本或生成接口。

原创示例（文字探索，未生成）：同一张桌面上的折纸船，保持主体造型、右侧占幅和左侧留白，媒介未锁，用户要两种画风。可比 A 的真实纸张纤维与窗边淡影、B 的平面剪纸硬边与分层色块；后者用层片遮叠表达形体，不再要求摄影散景。若用户已锁真实摄影，则只在获准的光色或材质表现上给可比差别。严格参考复刻、局部编辑或指定同系列不要主动探索。确认了候选才沿用到后续镜头，未见生成结果不能宣称胜出；没有授权不生成、不上传、不付费。仅需文字方案时可不选任何内置卡。

## 给助手或工具的可执行入口

模块目录运行：

```powershell
python scripts/catalog.py terms
python scripts/catalog.py pick --task commercial --medium photo --intent product-color-control --fact brand-approved --fact specular-pack --lock product --lock brand --lock white-bg --reject dark-background
```

示例里镜面包装卡虽然贴近题材，但需要暗侧幕，不支持严格白底，白底商品优先用中性底台。输入少时让助手先帮提取，CLI 不做自由文本关键词猜测。

也可用 `python scripts/catalog.py pick --brief brief.json`。结构化 UTF-8 JSON 字段：

```json
{"task":"commercial","medium":"photo","intent":"product-color-control","locks":["product","brand","white-bg"],"facts":["brand-approved","specular-pack"],"without":[],"reject":["dark-background"]}
```

- `one_match`：唯一卡通过现有约束，输出依据、比例诊断与近邻对照（含实际触发的冲突代码）。
- `needs_evidence`：缺任务、媒介或意图，或原本可行但缺必要事实；不推荐卡。不把未知当不存在。
- `no_safe_match`：所给制作要求互不相容，或没有卡能守住它们；不推荐其他意图的卡。可直接交原方案或文字。
- `needs_choice`：多张通过，但没有证据支持自动择一。用用户已说的首要视觉问题继续做决定，而不是要用户填全部字段。
- `facts` 是确认存在，`without` 是确认不存在；没有证据的事实不填任何一边。`reject` 禁止特定色彩动作，和 `locks` 保护既有属性是两回事。资料不足不是美学失败。

旧 `list` 仍只做任务/媒介浏览，`show` 仍可按已选 ID 取资产。图册每卡可展开核对所需事实和近邻，不替你下结论。

### 横版改竖版：保原字与保字底配色是两件事

“标题一字不改”用 `--lock text` 保护原字与版位，不据此推断字底配色已定。如果标题专色和衬底已成对签样、明确不许重配，再加 `--reject label-pairing`。即使原文槽足够稳定，「墨字浅底」和「竖版留字」也都要求深字配浅底，这时不套卡，不改原字、字色或衬底。只核对获准调整的外围图形；不要用插画卡替代排字方案。

### 访谈人名条：深底是字槽要求，不是把整幅压暗

> 采访对象走过亮窗。左下已有不透明深色人名条，姓名、职务、位置都别改，只理清主次。

选「深底信息层」。只在原条内让姓名与深底的明暗差最大，职务用次一级浅色并保留分行。窗、人脸和现场光不动。「墨字浅底」和「竖版留字」都靠浅底托深字，与这个字槽要求冲突（`conflicting_fact: dark-info-plate`）。不要为了保深底把全片禁用浅色。成片仍须在亮窗经过时核对最小字和字边。

```sh
python scripts/catalog.py pick --task graphic --medium film --intent graphics-readability --fact dark-info-plate --fact stable-type-zone --fact opaque-background --lock text --lock geometry
```

深色要求、稳定字区和不透明底分别核实。仅知道要深底，不等于已有不透明条；底不明时只问“人名条是否已有可用的不透明底？”（`needs_evidence`）。明确是透底浮字（`--without opaque-background`）就保留原版，不擅自加条。若同时禁止深底（`--reject dark-background`），先指出冲突。竖版广告还要守安全区（`--lock vertical`）或锁品牌时，没有同时满足要求的卡就不套（`no_safe_match`），不换浅底。

### 浅灰底的黑色镜头盖：黑的是商品，不是背景

> 商品页主图用浅中性灰底。黑色镜头盖的正面与侧边已有明暗差，别改品牌色、材质和轮廓。

保留浅底与现有明暗坡度，在原光线下检查正侧面能否分清；不加镜面高光，也不为了套「黑物分面」把底压暗。浅灰不是严格纯白，确认交付要求后记作 `white-background`，不必虚构更强的 `white-bg` 锁。单有一块白色参照物不能推定交付底色。

```sh
python scripts/catalog.py pick --task value --medium photo --intent matte-black-volume --fact black-object --fact light-falloff --fact white-background --lock product --lock brand --lock material --lock geometry
```

明度任务中依赖暗底的卡与这一交付事实冲突（`conflicting_fact: white-background`），本例为 `no_safe_match`。保留原稿，不改用其他意图的卡。浅底商品片上另有独立的深色标注条时，字条按自己的区域判断，不必把暗色全禁掉。

### 透色玻璃：有玻璃，不一定能动背衬

> 瓶身透青，标签和品牌色已定，瓶子与字都不改。只把已获准的背衬调成低彩绿灰。

先确认背衬在画内且允许着色，才记作 `colored-background`。仅看见彩色玻璃、透射亮边或后面有墙都不算授权。背衬调色后须复看透射边缘与标签，不靠重染瓶子来补色。

```sh
python scripts/catalog.py pick --task commercial --medium photo --intent product-transmission --fact colored-glass --fact brand-approved --fact colored-background --lock product --lock material --lock brand --lock text
```

本例选「透色玻璃」。未确认可调背衬时去掉最后一项事实（`needs_evidence`），只问背衬是否可调。没有背衬或明确禁止调色时改用 `--without colored-background`（`no_safe_match`），保留原色，不加布景。

### 镜面铁茶罐：只借暗侧幕，不重画反光

> 铁茶罐的品牌色和印字已定，正面那道窗形高光要原样保留。只把旁边已有的侧幕压成暗灰，罐身、光位、构图不动。

先确认产品和包装没有透明或半透明部分，再用「光泽包装侧幕」的材质锁定方案。只调获准的侧幕，原有反射不加亮带。没有可调的侧幕就不套卡。这里的 `--without translucent-pack` 是已核实不透明，不是“没提透明”或“不想要透明”。只确认没有彩色玻璃也不够，透明薄膜同样可能影响反射。

```sh
python scripts/catalog.py pick --task commercial --medium photo --intent gloss-label --fact brand-approved --fact specular-pack --without translucent-pack --lock product --lock brand --lock text --lock lighting --lock geometry --lock material
```

回执的 `confirmed_absences` 记录了这次判断所依赖的缺席事实。若改成有色玻璃罐，取消不透明声明，重新核实透射和可调背衬，不能沿用这张锁材质的镜面卡。白底、禁暗幕或未确认是否透明时也不用它。只给配色方案，不证明实拍反射或字色已经合格。

### 信使改道：情节转折不等于情绪转折

信使出站、遇到封路改道、到北门交件。这是三个剧情节点（`story-beats`）。如果信使一路平静，只是路段要分色，保留原有分区，不为最后一镜加上“松口气”的暖色。

```sh
python scripts/catalog.py pick --task sequence --medium animation --intent narrative-stage-progression --fact story-beats --fact fixed-series-identity --without changing-mood --lock anchor --lock fashion --lock time --lock lighting --lock geometry
```

明确没有情绪节点时，结果为 `no_safe_match`；仅未说明时去掉 `--without changing-mood`，结果为 `needs_evidence`。两种情况都不套「三幕色阶」。只需维持邮包与制服的共同色阶时，确认跨镜锚点后另查 `same-anchor`，不自动换卡。

### 同一段戏，心情与用色可以反着走

> 他担心误点，发现近路，准时送达才松口气。三镜只调背景：站台墙面冷灰，巷墙中性，北门一小块旧木板暖土色。按已定的信使和邮包拍，人物、衣服、光线、机位和时间都不变。

「三幕色阶」只适合这类**两个方向都符合、承色区域也获准**的设计。先松后紧的戏也可以用暖色收尾；先紧后松也可以从琥珀转冷。两种拍法都成立，但都不套这张固定走向的卡，更不改戏来配卡。

助手从已确认的简报和分镜分别核对下列事实，不能用剧情、表情、情绪或色词替另一项作证。不要求创作者填表。

- `changing-mood` 只表示有情绪变化。`tension-to-release` 另指已确定先收紧、经转折再释放。
- `cool-neutral-local-warm` 要求已确定冷灰 → 中性 → **局部**暖土色，不能从人物放松推断。
- `arc-background-approved` 要求每镜已有可见、获准按此方向调色的背景。`colored-background`、上一镜获准或只同意试色都不够。若明确没有可着色背景（`--without colored-background`），与授权记录冲突时也不选。

```sh
python scripts/catalog.py pick --task sequence --medium animation --intent narrative-stage-progression --fact story-beats --fact changing-mood --fact fixed-series-identity --fact tension-to-release --fact cool-neutral-local-warm --fact arc-background-approved --lock anchor --lock skin --lock fashion --lock lighting --lock time --lock geometry
```

若明确要求从暖转冷，把 `--fact cool-neutral-local-warm` **换成** `--without cool-neutral-local-warm`；若要求越来越紧张，同理改用 `--without tension-to-release`。未说明就留空，保留原方案。禁止逐段变色时 `--reject stage-progression` 优先。`cool-cast`、`amber-cast` 的禁令是连可调区也不许进对应颜色；只保人物中性、光源或白平衡，不等于禁止局部背景冷暖。脚本只核对已声明的事实，换稿、重剪或改承色区后须重新核对。

改稿先对照上一版的实际镜头，不只看镜号和背景名称。例如收尾原本让门内地板一角带暖土色，改拍推门的手指特写后，地板已经出画。保留手、琴盒和门把的原色，不为了凑暖色把许可挪给别处。重新核实本镜能否承色，再判断整段还适不适合这张卡。只更正简报里的人名，不要求创作者重填选项。

### 放映室切到观众席：同一个红点不一定还在画内

“全片只留放映机刻度上的一点红。”先锁灯位、时相与构图。近景里刻度可见且获准承色，选「暗场朱红」。切到观众席，刻度已出画，椅背只保暗部层次，不另染一点红来维持连续。

```sh
python scripts/catalog.py pick --task night --medium film --intent red-signal --lock lighting --lock time --lock geometry --fact red-receiver
```

逐镜核实 `red-receiver`，不要把上一镜的确认沿用到下一镜。刻度出画且无其他获准对象时，把 `--fact red-receiver` 换成 `--without red-receiver`，结果是 `no_safe_match`；不知道刻度是否入画时去掉这项证据，结果是 `needs_evidence`。两者都不套卡。「沉面微光」只解决暗面轮廓，不承担红色信号；明确只要暗部分层时才另查 `--task value --intent low-key-read`。

在源码版跨镜检查中，逐镜确认后把 `red-receiver` 写入本镜的 `variant.facts`，不能写入全片 `look.facts`。若 `look.without` 已明确全片没有可用对象，单镜也不能覆盖它。
