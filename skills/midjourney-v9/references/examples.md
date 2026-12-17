# Worked prompts and attachment conditions

All prompts below are independently authored examples. They have not been rendered in Midjourney or scored for visual quality. Values such as Stylize 40 or 180 are task heuristics, not official optimum settings. Web attachment counts in lint metadata describe the stated example setup; never claim these images are actually attached in a live task merely because a sample says so. Metadata can expect `review` for a documented feature with an unestablished limit; examples are not all assertions of a local pass.

## Contents

- [1. 空城线稿：保持媒介](#1-空城线稿保持媒介)
- [2. 日常人像：按距离决定肤质](#2-日常人像按距离决定肤质)
- [3. 雨夜环境：让反光服从光源](#3-雨夜环境让反光服从光源)
- [4. 产品：材质和几何优先](#4-产品材质和几何优先)
- [5. 概念画：主动保留绘画感](#5-概念画主动保留绘画感)
- [6. 空间关系：复杂度需要时才用 Thinking](#6-空间关系复杂度需要时才用-thinking)
- [7. 中文字：保留字面内容](#7-中文字保留字面内容)
- [8. 横向纹样：检查实际接缝](#8-横向纹样检查实际接缝)
- [9. 只借画风：Web 附件条件](#9-只借画风web-附件条件)
- [10. 局部编辑：允许必要反光联动](#10-局部编辑允许必要反光联动)
- [11. 三视图：保留画风与身份](#11-三视图保留画风与身份)
- [12. 裸 Personalization：修复旧校验误拒](#12-裸-personalization修复旧校验误拒)
- [Controlled refinement](#controlled-refinement)
- [Unsupported input is a migration task](#unsupported-input-is-a-migration-task)

## 1. 空城线稿：保持媒介

无人江南街巷，结构清楚的黑白线稿，16:9。

<!-- lint: {"mode": "v9"} -->
```text
Empty old Chinese water-town lane beside a narrow canal, eye-level architectural ink line drawing on white paper, foreground stone steps, midground timber houses with clearly constructed eaves, a small bridge in the distance, coherent perspective, heavier foreground contours and fine distant lines, clear white spaces and restrained detail --v 9 --ar 16:9 --s 50 --no people, color
```

## 2. 日常人像：按距离决定肤质

窗边阅读的人像，生活感，不做夸张美颜。

<!-- lint: {"mode": "v9"} -->
```text
Candid waist-up photograph of an adult woman reading by a cafe window, relaxed posture and gaze lowered toward an open book, broad overcast window light from camera left, subtle regional skin tones with restrained highlights, natural fabric folds and a softly readable cafe background --v 9 --ar 3:4 --raw --s 60
```

## 3. 雨夜环境：让反光服从光源

夜雨后的安静街道，没有人物。

<!-- lint: {"mode": "v9"} -->
```text
An unoccupied neighborhood street after rain at night, eye-level documentary photograph, warm shop-window light reflected in irregular patches on wet asphalt, cool dim sky fill, darker pavement beneath awnings, a clear receding street perspective, restrained contrast and natural exposure --v 9 --ar 16:9 --raw --no people
```

## 4. 产品：材质和几何优先

奶白色陶瓷香水瓶商业图，不添加品牌文字。

<!-- lint: {"mode": "v9"} -->
```text
A single matte ivory ceramic perfume bottle with a short dark wooden cap standing on warm limestone, close product photograph, soft lateral illumination revealing the bottle volume, subtle edge sheen and a grounded contact shadow, warm neutral backdrop, clear negative space above the product --v 9 --ar 4:5 --raw --no lettering
```

## 5. 概念画：主动保留绘画感

冰川上方气象站，电影概念绘画。

<!-- lint: {"mode": "v9"} -->
```text
A remote weather station above a glacial valley, panoramic cinematic concept painting, small amber windows against muted blue-gray rock, low clouds flowing between layered ridgelines, wind-driven snow, clear foreground silhouette and broad atmospheric depth, textured painterly brushwork --v 9 --ar 21:9 --s 180
```

## 6. 空间关系：复杂度需要时才用 Thinking

一层架子，左高蓝花瓶、中白碗、右矮红陶壶。

<!-- lint: {"mode": "v9"} -->
```text
Three ceramic objects on one level shelf: a tall cobalt vase on the left, a small round white bowl in the center, and a low terracotta pitcher on the right. All three are fully visible with equal gaps, straight-on view, soft diffused daylight and a plain pale wall --v 9 --ar 3:2 --raw --s 40 --thinking
```

## 7. 中文字：保留字面内容

展览海报，标题必须是光影之间，下方写2026。

<!-- lint: {"mode": "v9"} -->
```text
Minimal design exhibition poster, large centered headline "光影之间", smaller line "2026" directly below, clean geometric typography, warm ivory background, one small cobalt rectangle near the lower right, generous margins and clear text hierarchy --v 9 --ar 2:3 --raw --s 40 --thinking
```

必须查看真实回图才能验收字形和字序；本例尚未渲染。

## 8. 横向纹样：检查实际接缝

靛蓝植物横向边饰。

<!-- lint: {"mode": "v9"} -->
```text
Indigo botanical border pattern, fine white leaves and flowers flowing horizontally in a continuous decorative band, even motif spacing and clean navy background, balanced margins above and below the band --v 9 --ar 3:1 --tile x --s 100
```

生成后平铺检查；放大后重新检查接缝。

## 9. 只借画风：Web 附件条件

用户已有一张风格参考，希望画另一只鸟。

**使用前提：** 先把实际参考图放进 Styles；不把它作为 Edit with prompt。本例假设该步骤已完成。

<!-- lint: {"mode": "v9", "platform": "web", "style_count": 1} -->
```text
A kingfisher resting on a slender branch, quiet side view, simple open composition with delicate natural shapes --v 9 --ar 3:4 --sw 120
```

不编造风格代码或 URL；实际参考图的画风须先观察。

## 10. 局部编辑：允许必要反光联动

已有照片，仅将夹克从红色改为深蓝。

**使用前提：** 打开实际编辑源，在编辑界面选择夹克区域。本例把该源计为1张编辑参考。

<!-- lint: {"mode": "edit", "platform": "web", "edit_count": 1} -->
```text
Change only the jacket fabric to deep navy blue. Preserve the person's identity, pose, garment seams, framing and the existing lighting direction. Adjust only the nearby reflected color that must change with the fabric. --raw
```

## 11. 三视图：保留画风与身份

已上传水墨角色正面；侧面和背面根据同一服装合理延伸。

**使用前提：** 将实际角色原图设为 Edit with prompt；本例只使用1张真实身份参考。

<!-- lint: {"mode": "edit", "platform": "web", "edit_count": 1, "expected_status": "review", "expected_issue": "ratio_range_unverified"} -->
```text
Create a character turnaround sheet showing this same character from the front, left side and back, arranged in three separated views at matching scale with aligned feet. Preserve the facial structure, hairstyle, silhouette, garment construction, accessories, palette and ink illustration medium of the source. Infer the unseen rear garment details consistently from the front design. Use a plain background. --ar 3:2 --raw
```

背面是设计推断；真实回图需逐视角核对，不承诺一图解决所有一致性问题。官方确认 Edit Model 可用 `--ar`，但未查明其独立数值上限，因此本例保留所需的 `3:2`，离线结果预期为 `review`；这不表示官方拒绝此比例，也不通过删除比例来掩盖证据缺口。

## 12. 裸 Personalization：修复旧校验误拒

用户明确希望用其默认个性化风格画茶壶。

<!-- lint: {"mode": "v9"} -->
```text
A small ceramic teapot on a linen-covered table, quiet morning composition with ample negative space --v 9 --ar 4:3 --p
```

裸 --p 语法有效；账号须有可用默认配置。离线校验不证明配置存在。

## Controlled refinement

Keep the actual model, prompt, references, personalization code, seed and relevant settings fixed while changing one chosen variable. Compare only real returned images. For a local defect, edit the accepted source rather than rerolling the entire composition. For a style-only reference, avoid taking on its identity or scene layout.

## Unsupported input is a migration task

For an old prompt containing body `::` weights, `--q`, `--cref` or `--oref`, recover the intended visual emphasis and reference role before writing the replacement. Do not silently discard identity references. V9 Draft is a Web resolution, not a legacy parameter. The same text on Discord is blocked; when the interface is unspecified, confirm it first.

<!-- lint: {"mode": "v9", "platform": "web"} -->
```text
Moonlit quay, a single ferry under a pale sky, quiet blue reflections --v 9 --draft
```
