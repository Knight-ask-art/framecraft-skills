# 一张卡是否合适：先看证据，后看颜色

不给创作者填表。先从已有简报、原图或获准参照提取一件最重要的配色任务、交付媒介及不可改项；把不明确的现场事实留空，不把描述成真的灯、雪地、品牌色或肤色当成已确认事实。只有当缺少的一个事实会改变方案时，才问一句。能安全地只给文字关系，就不要要求上传参考。

1. **把目标放到一个区域。** 对人物，先锁肤色、妆面、衣服和脸上受光，再选择背景、非身份反射或既有道具承载卡色。对商品，先锁品牌、标签、产品本体和材质，再给台面、包裹外的背景和既有反射层分色。不要用色卡替产品色、肤色或材质定数值。
2. **逐项排除，别只看匹配词。** 同一个冷暖词可能是原本存在的双色光区，也可能只是背景情绪。夜间琥珀街灯与室内冷窗、钨灯是不同光场；未确认两区，不套多光卡。只给衣料轮廓时，不拿“逆光”卡重新补脸。对白线稿、商品严格白底或禁止暖调，任何冲突直接不用。
3. **解释一处关键取舍。** 交付一张主要卡和一条“为什么更近候选不合适”。如果两张都成立，例如同时有逆光和暗衣，先决定应解决的是面部轮廓还是衣脸边界；不把两张一起发，也不从列表顺序猜。邻居本身仍通过时，只报告它也行，别编一个拒绝理由。
4. **辨别比例与图像。** `ratio_diagnostic` 说明面积卡上每色色号、设计权重、1000 列中的名义宽度、相对亮度极值和主/小面积色。里边的 sRGB Y 只描述参考板，不给是否“好看”、监看亮度、肤色色值、品牌色误差、字幕通过或成片像素面积评分。渐变边界动了像素的统计阈值；人数、景别和画面分区都不由色卡条宽规定。无可承接对象就减弱或放弃点色。
5. **没有安全匹配不凑卡。** 保留原方案，或给限定到可调整区域的一句文字。严格黑白成片可借灰阶关系，二值黑白线稿不套渐变。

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

### 信使改道：情节转折不等于情绪转折

信使出站、遇到封路改道、到北门交件。这是三个剧情节点（`story-beats`）。如果信使一路平静，只是路段要分色，保留原有分区，不为最后一镜加上“松口气”的暖色。

```sh
python scripts/catalog.py pick --task sequence --medium animation --intent narrative-stage-progression --fact story-beats --fact fixed-series-identity --without changing-mood --lock anchor --lock fashion --lock time --lock lighting --lock geometry
```

明确没有情绪节点时，结果为 `no_safe_match`；仅未说明时去掉 `--without changing-mood`，结果为 `needs_evidence`。两种情况都不套「三幕色阶」。若剧本写明“担心误点、发现近路、准时送达后放松”，改用 `--fact changing-mood`。脚本只核对已声明的事实，仍要核对情绪方向是否符合这张卡的先紧后松；若明确禁止逐段变色，`--reject stage-progression` 仍优先。只需维持邮包与制服的共同色阶时，确认跨镜锚点后另查 `same-anchor`，不自动换卡。

### 放映室切到观众席：同一个红点不一定还在画内

“全片只留放映机刻度上的一点红。”先锁灯位、时相与构图。近景里刻度可见且获准承色，选「暗场朱红」。切到观众席，刻度已出画，椅背只保暗部层次，不另染一点红来维持连续。

```sh
python scripts/catalog.py pick --task night --medium film --intent red-signal --lock lighting --lock time --lock geometry --fact red-receiver
```

逐镜核实 `red-receiver`，不要把上一镜的确认沿用到下一镜。刻度出画且无其他获准对象时，把 `--fact red-receiver` 换成 `--without red-receiver`，结果是 `no_safe_match`；不知道刻度是否入画时去掉这项证据，结果是 `needs_evidence`。两者都不套卡。「沉面微光」只解决暗面轮廓，不承担红色信号；明确只要暗部分层时才另查 `--task value --intent low-key-read`。

在源码版跨镜检查中，逐镜确认后把 `red-receiver` 写入本镜的 `variant.facts`，不能写入全片 `look.facts`。若 `look.without` 已明确全片没有可用对象，单镜也不能覆盖它。
