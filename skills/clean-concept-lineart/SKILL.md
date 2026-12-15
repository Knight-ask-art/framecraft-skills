---
name: clean-concept-lineart
description: >-
  Generate, convert, refine and evaluate professional neutral black-and-white concept-art linework for preproduction. Prioritize environment design, natural and architectural spaces, with separate modes for character pose/placement and people integrated into an environment. Use for environment concept art, layout, blocking, pose checks, scene staging, clean line art, image-to-lineart, or structural linework for later color and lighting. In Environment Mode default to no people; in Character and Scene modes preserve requested people, actions, positions, contact and camera. Use a real generative image model for finished artwork; retrieve mode-specific knowledge and reject any loss of physical or artistic quality versus the immutable source and same-case historical best. Do not substitute CAD, edge filters, a rig, or technical illustrations for finished art.
---

# 中性概念线稿

根据任务选择 environment（无人环境）、character（人物姿态）或 scene（人物与环境）。用户要求的人物、站位、动作、交互及相机必须保留。保持黑白中性线条，光影另行设计。

先看场面是否成立，再安排主次线重和材质差异。检查脚与地面、手与物体的接触，身体重心、远近比例、遮挡和空间纵深。已有图只修指定处。

用文本知识库检索相关规则。预览和历史原图未随包分发，文本检索不要求它们存在。脚本不会生成图片，成图仍需实际图像工具。

在本技能目录运行以下命令。

~~~sh
python scripts/layout_kb.py validate
python scripts/layout_kb.py retrieve --mode scene --setting architecture --case new-courtyard --family new-courtyard --tags stairs placement support scale gaze interaction
python scripts/compact_store.py status
~~~

[规则来源](references/v25/sources.md)。脚本校验元数据与现存素材，不评审画面美感。
