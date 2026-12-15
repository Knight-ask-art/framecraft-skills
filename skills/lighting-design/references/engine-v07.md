# 光色引擎 v0.7 · 兼容式升级

保持 v0.6 graph 数据格式、两主模式、LCS、光色指纹、区域关系、多尺度证据和历史知识。`visual_engine.py` 新输出 `engine_version=0.7`；历史 `detail=visual_engine_v06` 是兼容标识。新编译后的实际文本哈希会变化，旧 0.6 版本已记录的结果须用旧版执行记录对照，不重写历史。该引擎是语义光色设计与显示值分析工具，不是求解辐照度、三维几何、BRDF 或逆渲染的模型。

## 1. 有效光源和受光链接

从已知受光关系选择有效灯源，补齐其已知间接光祖先；未绑定的光源保留在完整 ledger，不能直接生成一盏新灯。`active_lights`、`withheld_lights`、`pending_light_evidence` 分别记录可执行候选、待分配、未知证据。每条 source→receiver 以 target regions 为准；光源描述包含实际受光语义，而非笼统列灯。未知不是零光照，也不是已知灯位。

改变一条灯光之前：

```sh
python scripts/visual_engine.py impact graph.json LIGHT_ID
```

`affected_lights` 追踪间接光后代，`direct_receivers` 来自 LCS，`context_review_regions` 为关系或高光邻接引出的比较区域。`relations`、`anchors`、`guide_regions_to_recheck` 列出下游需要重查的项目。这不是物理传播结果或额外的编辑授权。协调其他 Skill 后修改获准字段，再重新编译；若布局、灯源或媒介变更，重新验证 guide 与目标区域对应关系。

## 2. 编辑与跨媒介编译

既有源图按 `changes` 允许维度过滤输出，色调-only 不发新的灯位、材质塑形或阴影几何命令；色彩锁、明度锁、成像锁各自生效。保留关系显式标为 existing preservation，不能成为新编辑指令。跨内容参考迁移按 tone/lighting/joint scope 限制目标维度。宽泛 look 可能同时含明度、彩度、成像，不在局部改色时自动输出。必要的媒介表现由主任务定义；光色要用墨色、色块、笔触、3D 受光或摄影成像中适用的方式表达。任何自然语言仍需语义复核，不能用字段校验代替权限检查。

## 3. 可选彩色引导

明度引导继续按真实设计图层导出中性 display OKLab L 和可见区域 masks。只有明确允许彩色、且为新的静态场景时，增加目标 OKLCH 配置：

```json
{"version":"0.7","graph_sha256":"<graph hash>","color_intent":"explicitly_authorized_color","regions":{"linen":{"chroma":0.07,"hue_degrees":52,"reason":"target apricot fabric"}}}
```

配置中只填已经存在的 guide region ID。C 为 0–0.4、色相角为 0–360 度（不含360），是目标显示值设计，不是从原图直接搬来的固定色值。允许部分区域留空，未提供颜色的区域 alpha=0，不当作黑色目标。明确黑白线稿或色彩锁定任务禁用；明确授权的新彩色线条作品可使用；既有源图/grade/video/lighting-only 迁移不使用此导出器。

```sh
python scripts/color_guide.py graph.json palette.json new_empty_directory
```

实际产生原 value-guide.png、known-mask.png、可见区域 masks、manifest.json，以及 color-guide.png 和 color-manifest.json。保持已有 8-bit neutral guide 的近似 L，对每个像素在 sRGB 线性空间进行 OKLCH 色域内彩度搜索压缩，尽量保留 hue/L；没有全局饱和度硬裁剪。报告彩度实际中位数与压缩占比。仅是显示引导，不是实测光能、HDR、调色 LUT、深度/法线或已分离的材质图，也不证明任何 AI 工具已接受。

不要直接用引导图替代最终用户图像。真实适配器需要核对目标构图、输入语义、透明区域、模型支持和实际绑定。旧 standalone `guide_execution` 可选 `color_manifest`（实际文件 path/sha256），必须与 neutral manifest 同目录、graph hash 一致并指向真实 color-guide.png；绑定只记录实际提交文件。联合任务记录同等真实证据，比较联合 prompt 而非原 standalone hash。

## 4. 开放协作

任意主 Skill 用当前图和任务确定构图、主体、媒介、授权修改与工具；光色提供一份共享 graph/区域关系、保护项及评审。`collaborate.py` 仅合并已协商字段，保留完整 ledger 用于核对，将有效灯单独列出，防止 canonical state 被宿主新字段覆写；合并后再次检查迁移内容泄漏。实际工具无法核对输入时，标记探索性测试。既有写实摄影只是一个可选 adapter，不是必装项。用户无需手写 JSON，默认可用简短自然语言路径。
