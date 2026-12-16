# 光影与色调知识库：检索、选用与复核

先确定用户要的是现场光、画面观感、材质条件还是交付技术问题。以原任务和授权为边界；只借色调不搬光位，只调色不新增投影，线稿不默认填色。当前独立包提供本地词表、分类、条目、候选配方，以及单独的语义规划器。没有运行外部模型、识别材质、操作图像或测量摄影参数。

## 先检索，再打开条目

从技能目录运行；其他工作目录请使用脚本路径。下面都是本包实际提供的入口：

```sh
python scripts/knowledge_base.py validate-catalog
python scripts/knowledge_base.py search "mist" --domain filter --stage capture --medium photo --summary
python scripts/knowledge_base.py search "光晕" --slot digital-post --summary
python scripts/knowledge_base.py search "brushed steel" --domain material --summary
python scripts/knowledge_base.py search "对色" --use review --limit 1 --summary
python scripts/knowledge_base.py get material.variant.brushed-steel light.relation.mixed-source-separation
python scripts/knowledge_base.py recipe recipe.rain-mixed-light
```

- 用 `--domain` 区分光场、外观、材质、滤镜、参与介质、感知解释和参考迁移；用 `--slot` 约束作用位置，例如 `digital-post`、`interpretation`；也可按媒介、阶段、用途等筛选。用 `--help` 查看对应子命令选项。场景、拍摄、成像、外观和数字后期不是一个索引槽位。
- `ambiguous_candidates_only` 表示可解释成多个方向，即使 `--limit 1` 也不选默认项；看 `exact_matches`，用真实用途补上下文。若返回 `context_excluded_exact`，不在其他域捏造替代项。自然语言匹配是候选查找，不能理解所有边界或否定。
- `get` 返回观察点、条件、避错、如何返工、相关条目和来源声明范围，重点看 `conditions` 与 `avoid`。`use: review` 只提供判断，不生成功能参数；`recipe` 只列候选组合，不展开执行或授权。依据不足时只交解释/可见目标，待素材或规格到齐再判。
- 源级机制、作者的设计选择、任务中的观察证据与视觉验收是四回事。`verification.structure` 不是视觉认证；当前 `visual` 为 `not_performed`。一般用户不用填写内部表单或接收整本词表。

典型生产问题可用 [只读诊断](production-diagnostics.md) 的 `diagnose`，它用相关词定位工作卡并根据授权、证据和当前工序阻止不适用的行动建议。诊断不会打开或改变文件。

## 容易混淆的知识边界

- **材质**先定基底，再谈表面状态和受光关系。检索到“拉丝钢”是候选，不证明图里存在钢或拉丝；实际基材不同，同样叫“亮”也可能是不同反射机制。色值记录、屏幕截样和实体本色不能混称。
- **滤镜**区分拍摄、成像和后期。ND 描述入射光衰减，不等于把成片压暗；偏振对部分合适视角的界面反射有效，不等于删光滑表面所有反光；光学扩散、胶片光晕和数字泛光亦不互相证明。
- **参与介质**要看路径与深度；烟雾/体积光不是附在物体表面的湿润高光。要求无烟时不因“看得见光束”擅自加入烟。明确保护结构、配色或文字时，优先复查原画幅或最终投放尺寸。
- **颜色**分别判断光源覆盖、拍摄白平衡、输入解释、创作外观和输出呈现。调色不能移动现场光源，LUT 也不是通用的色偏修正。见[色彩工作流](color-workflows.md)。

## 规划、交接与验证

`light_color.py` 支持基于已填写状态的 `validate`、`plan`、`compile`、`affected`、`gate`；可先运行 `python scripts/light_color.py --help`。计划是文字和声明能力检查；调色路径只返回计划，不编译成生图提示。影响路径依赖已填光源和实际受光区，不会从照片测量。审查门禁只核对记录与文件哈希，不自动判断图片好坏或更新基准。同包另有 [Handoff 示例](../assets/handoff-v2/examples/README.md)，用于独立结构化交接；没有自动把检索结果变成 Handoff 的转换器。普通联合创作交给下游的是一份获准的自然语言光色说明，而不是重复执行的提示词。

**旧脚本迁移**：图谱编译和审核入口已停用。旧调用只向标准错误输出 `E_GRAPH_ENGINE_UNAVAILABLE` 并以状态码 1 退出，不读取传入文件。查知识条目用 `search` 与 `get`，检查生产问题用 `diagnose`。这些结果都不能代替图谱审核；需要可核验的图谱批准时，直说本包不能提供。

维护时保留稳定 ID、检索词与适用媒介；优先补操作和验收缺口，不为同义词复制条目。同步别名、分类和修订审计；显式区分外部来源的原理范围与作者创作建议。给自然语言正反例和已有条目对照，不以程序检查或历史素材代替真实视觉测试。
