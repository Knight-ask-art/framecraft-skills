# 影视参考：剧照、环境与拍法

仅在用户要求找参考、比较拍法，或当前方案有具体未解的可见问题时查。用户只说一种情绪，先从这场戏独有的关系出发。决定已经明确就跳过。参考图、用户要求的复现、同系列连续性均按其指定用途保留。

## 怎么借

1. 先想出不查库也成立的处理，再说清哪里拿不准。换个角色、场所或叙事阶段，先前的办法还合适吗？看不出具体缺口就不搜。沿用现有镜头的后续帧不为了求变化另选机位。
2. 查与缺口直接相关的一类。场地可查动线与光源，剧照可查视线和遮挡，意图或表演只提供内部思考问题，不把问题抛给用户。查术语时按名称找，条目中的效果是可能性，用户可以刻意反用。禁止按情绪词给整套镜头、打光、服装或规定动作。
3. 查看图片后再取舍。次序、热门程度、画面漂亮都不构成采用理由。只带回本镜获准且有帮助的关系。单看画面不能确认灯具功率、焦段、动作先后、角色动机或对白。全景环境图有展开形变，借局部空间和光源关系时保留目标透视。只调色保留现场光向。
4. 删掉借来的安排再读一遍。若叙事和可读性没有损失，保留原解。若连续几题自行选了相同动作或打光，回查是否每次都有现场依据。必要时比较[其他方案](candidate-selection.md)。不要掷骰子换风格，不给创作者增加选择题。
5. 用户只查参考时给少量有理由的候选或原图链接，标明来源。继续创作时只交一份合并稿，来源说明与画面文字分开。没有看过图片要说是目录候选。不可将图库链接当作已上传的附件。

## 按需查找

从帧造总导演目录运行 [cinema.py](../scripts/cinema.py)，Python 3.10+，标准库。命令互相独立，选对应的一条。检索本地快照，不上传任何内容。每个关键词都要命中，默认最多三条，可用 `--limit 5 --offset 3` 翻页。若没有匹配，换同义词或按现场独立设计，不能擅自放宽硬条件。没有脚本环境仍可按上面的取舍方法处理已有素材。

```text
python scripts/cinema.py 环境 森林 阴天
python scripts/cinema.py 剧照 双人
python scripts/cinema.py 意图 压迫感
python scripts/cinema.py 表演 听者
python scripts/cinema.py 机位 过肩
python scripts/cinema.py 构图 视线留白
python scripts/cinema.py 布光 窗光
python scripts/cinema.py 运镜 后拉揭示
python scripts/cinema.py 运镜 视差
python scripts/cinema.py 运镜 首尾帧
```

环境查中文常用词、英文地点或编号。时段缺失就保留未知，不用“室内”猜夜晚。剧照查可见关系。运镜可查术语名或物理运动与交付关键词（如 `揭示`、`视差`、`越障`、`穿越`、`复合运镜`、`首尾帧`、`后期`），返回可能效果、落地路径（`execution`）、结构写法（`prompt_cue`）与避坑（`watch_out`），仍不按情绪词反向推荐；系统运镜编排见 `skills/storyboard-director/references/camera-movement.md`。其余术语查标题，意图和表演查主题。结果中的 observed 为入库读图笔记，labels 为目录标签，preview 为公开预览链接，只有实际访问链接才需联网。链接失效时不要猜图。

## 来源与适用范围

- [Poly Haven](https://polyhaven.com/hdris) 提供环境素材。[API 条款](https://github.com/Poly-Haven/Public-API/blob/master/ToS.md)与[素材许可](https://polyhaven.com/license)分开。索引采用 2026-12-19 获取的 1,004 条环境元数据及帧造补充的中文检索词。展示来源时注明 Poly Haven。仅素材本身按 CC0，目录与预览不额外宣称为 CC0。
- [Tears of Steel](https://mango.blender.org/) · Blender Foundation，[项目说明](https://mango.blender.org/about/)。8 条剧照为帧造读图笔记和原站链接。用于研究画面关系，不将演员肖像用作新角色身份或广告代言。未收录电影文件或剧照原件。
- [Ethan 的 film-creation](https://github.com/ksamwang/film-creation/tree/02d00c04777a1fadac68eee3c8596d141ad3e1fc)，Copyright (c) 2026 Ethan，保留 [MIT 全文](../assets/cinema/film-creation-LICENSE.txt)。提取 camera 下四份 lexicon 的术语和作用，形成 174 条查询记录，并对其 52 条运镜另用结构化中文补充落地路径、运动句写法与避坑条件。取 intent 主题另写 22 个问题，参考双人对话与互动章节另写 6 个表演问题。未引入上游的情绪推荐组合、固定镜头时长或故事示例提示。
