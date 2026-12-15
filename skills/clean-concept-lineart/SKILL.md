---
name: clean-concept-lineart
description: >-
  Create or review neutral black-and-white structural line art for later coloring
  and relighting. 用于无人环境、透视与遮挡、线重、图转线稿和已明确要求的人物动作或场面调度。
  Default to unoccupied environments. Keep requested people only in character or scene
  mode. Provides text retrieval and manual source/baseline review, not automatic
  visual grading or an image model. Not a generic composition or rendering preset.
---

# 中性概念线稿

只在用户要线稿或黑白结构底图时采用。不把构图建议、调色、单纯换光改成出线稿。默认环境无人；有明确人物要求才选人物或人景模式。参考里的人是否要保留与“无人”冲突时，先确定取舍。用户只要提示词时不生成。

1. 用[分模式工作流](references/layout-workflow.md)确定原画幅、主体、相机、动作和必须保住的遮挡。新画可以设计；转换和修补不能偷偷重构空间。
2. 对照[线条语法](references/visual-grammar.md)区分真实边、遮挡、接触与光影。先看缩略结构，再处理近处的关键连接，不用边缘滤镜、CAD 或骨架冒充成图。
3. 需要具体规则时按下列方式从本技能目录检索；同一标签单独列出，不把整句塞进一个参数。只采用与目标对应的规则。文本检索不会自动附图或出图。实际成图需要能接收所需素材的图像工具。
4. 对实际返图按[分项复核](references/layout-workflow.md)分别看物理与画面质量；任一关键项退步就保留原稿。证据不足时说明什么没验，不自动更新历史最佳。

~~~sh
python scripts/layout_kb.py validate
python scripts/layout_kb.py retrieve --mode environment --setting interior --case studio-a --family studio --tags 玻璃 地板 天花板
python scripts/layout_kb.py retrieve --mode scene --setting architecture --case new-courtyard --family new-courtyard --tags stairs placement support scale gaze interaction
python scripts/compact_store.py status
~~~

[规则来源](references/v25/sources.md)。运行检索脚本需要 Pillow。发布包不含历史原图、视觉评审代理图或研究档案；[预检范围](references/layout-workflow.md)不同于生成与验收。
