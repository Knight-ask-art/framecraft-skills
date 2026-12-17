# V9 新图：先决定第一眼看见什么

[Prompt Basics](https://docs.midjourney.com/hc/en-us/articles/32023408776205-Prompt-Basics) 支持具体描述、构图与精简措辞，V9 的 4,096 字符是长度提示。这里把 **25 词作为空间叙事的开头预算，40 词作为回读点**。未查到官方对这两处权重断点、注意力坍塌或必然居中的确认。下面验证的是文本改动，不是出图胜率。[Version](https://docs.midjourney.com/hc/en-us/articles/32199405667853-Version) 区分新图和编辑；[Resolution](https://docs.midjourney.com/hc/en-us/articles/35577175650957-Resolution) 区分 Web 和 Discord 的 Draft 支持。

## 按画面意图选开头

| 具体问题 | 先写什么 | 该保留什么 / 怎么验 |
| --- | --- | --- |
| 两人都站中间、齐刷刷看镜头 | 从门左侧看，近柱掩住矮个朋友的肩；高个朋友正挥手，矮个朋友的目光已停在街口 | 谁遮谁、动作属于谁；不要把遮挡转到脸上，也不要换人 |
| 渡轮甲板像平面贴图 | 紧靠右舷向船尾看；近处栏杆压过远处行李箱底边；箱带被风抬起一角 | 保留地平线与左右舷，避免只写“有纵深”或凭空加人 |
| 工坊空景要留作二次上色 | 门口平视，左墙工作台挡住凳面一角，后墙窗框完整 | 没有动作就停在空间关系；不加人物、灯效、灰面 |
| 正面瓶标或轴对称立面 | 正面、轴线、无遮挡的文字或入口 | 不纠偏；先验字面、垂直线与两侧间距，不强塞近景 |
| 产品字样只要求局部改色 | 进入 Edit；写改色范围和保留的字形、位置 | 不重写成一张 V9 新图 |

先按真实需求组织自然语言。三件事都重要却放不下时，先删“震撼、极致”等空泛评价；仍放不下就保留完整关系，别切半句。对手写稿中的“masterpiece”先判断是不是标题、模仿的媒介或故意重复的语气。**只把冗余词当冗余词**。没有回图，不断言哪种偏差已经出现。

## 可复跑的文本对照（不是用户填写的模板）

同一份英文原稿，先跑 `lint_prompt.py`，语法通过不代表第一眼读到了重点：

```text
outside an old shop on a summer afternoon; two friends in white shirts wait for a third; a folded green umbrella leans against the wall; pale chalk marks cross the brick step; dry cotton creases catch side light; masterpiece; masterpiece; camera left of the doorway; a nearby post hides the shorter friend's shoulder; the taller friend stops mid-wave; the sign reads "夏日  冰室; OPEN" --ar 3:2 --seed 42 --v 9
```

保存为 UTF-8 的 `shop.txt`。在本 Skill 目录由代理运行：

```sh
python3 scripts/lint_prompt.py --file shop.txt --platform discord
python3 scripts/compile_prompt.py --file shop.txt --platform discord --front "camera left of the doorway" "a nearby post hides the shorter friend's shoulder" "the taller friend stops mid-wave"
```

只换句序，不增删词的候选：

```text
camera left of the doorway; a nearby post hides the shorter friend's shoulder; the taller friend stops mid-wave; outside an old shop on a summer afternoon; two friends in white shirts wait for a third; a folded green umbrella leans against the wall; pale chalk marks cross the brick step; dry cotton creases catch side light; masterpiece; masterpiece; the sign reads "夏日  冰室; OPEN" --ar 3:2 --seed 42 --v 9
```

机位 **41–45 → 1–5**，遮挡 **46–53 → 6–13**，动作 **54–58 → 14–18**。代价是老店、季节、两人等待的缘由后移；若老店外观才是主角，不选这一版。末尾两个 `masterpiece` 故意没删，避免把次序与删词混成一次实验。单独追加 `--trim-repeat masterpiece` 可去掉第二个，独立的 `best quality` 同理。新稿不必主动添加这些词。

- 只供**明确可独立移动**的英文新图子句使用。代理逐项确认语义和角色后，以 `--front` 传三个原文片段，按机位、遮挡、动作排列。片段须唯一、完整，用英文分号加一空格分隔；不要用逗号或关键词猜边界。开头并非空间动作重点时不调用。没有安全边界的自然语言由代理直接改写，不能为过检查强拆原句。
- 只数描述正文，从 1 开始，英文或数字连续串计一词，内部直撇号或连字符不拆；前导图片 URL 和参数后缀不计。不是模型分词。非英文正文、需跨越双引号字样、常见指代/顺序依赖、明确居中对称、三个片段合计超过 25 词时不输出候选。保留英文双引号内原文（含空格、分号、非英文）。规则不能理解所有依赖，仍须人工读一遍。
- 用与 lint 相同的实际设置。V9 Draft 只走 Web；未知平台不猜。仅在实际存在时声明附件数；原附件、次序与角色在界面核对，脚本不读取图片。只用随包参数表，Edit 不重排。退出码 0 的 `prompt` 只是候选；1 为阻塞，2 为待核，均不改文件。检查 `source_lint` 与候选的 `candidate_lint`，不把日志交给普通创作者。
- 真图对照另算：有授权及预算才跑，固定同一平台、附件、设置与 seed，先只换句序，再独立去重。记录两组中的机位、遮挡归属、动作读点与文字错误；新图错人、错字、伤及主体或破坏原意就保留旧稿。相同 seed 不是画面锁。未实跑不可写成已验证提升。
