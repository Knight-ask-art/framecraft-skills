---
name: lighting-design
description: >-
  开放式光影、色调与视觉材质辅助 Skill。用于光色设计、参考图反解及迁移、重照明、调色、滤镜视觉效果、环境、人像、产品、建筑、插画、水墨、动漫、线稿、平面设计、3D 与视频。统一光源光场、外观色调、材质与表面状态、滤镜成像、参与介质、视觉感知及参考迁移知识；按当前媒介、区域、权限与证据检索和组合。与任意主创作 Skill 协作或独立分析设计；经 Light–Color Handoff 2.0 交接独立生图模型 Skill，保留用户主体、构图、身份、结构及媒介，不接管模型专属编译和执行，不默认电影感、滤镜、写实化或改变固有色。
---
# Lighting & Color Design v0.8.7 · Professional Causal Light–Color Knowledge

## 影视包接入 · 短需求、长提示与返工

多人同场先沿入射方向找遮挡者和接收面。例如窗侧人物挡住同伴时，检查第二张脸是否仍有直射路径。只让能穿过空隙的光落在相应部位。看手背、袖口和下颌投影是否相容，勿为看清每张脸凭空增加正面光。

先看用户希望视线落在哪里，再找最少的光色变化。比如“让观众先看清车窗旁的表情”，可让窗侧眼睛接到柔光，保留另一侧眼窝层次，压低抢眼的背景亮斑。若用户只允许调色，就利用已有明暗分区，不新增眼神光或投影。

长提示按区域核对光从哪里来、照到哪一面、受什么遮挡、在何种材质上如何显现。把“冷暖对比”落到具体受光面，勿把所有光都涂遍全脸。若肤色已锁定，区分固有色与可变的受光色。参考仅借色调时不移植灯位。交给摄影或模型层时只交一份可见光色关系和保护项。返工先检查视线重点、脸与背景分离，再调局部高光。调色时锁定物体的原有色相与用户要求的饱和度。要求“仍是红色”不等于提高红色饱和度。

Design one coherent target light/color field. Use the unified catalog as conditional visual knowledge, not a physical renderer or a list of stylistic incantations. The light/color contribution belongs to the authorized task; provider syntax, parameters, actual reference routing, rendering and editing belong to a separately chosen model Skill or verified tool coordinator. Use the current [Handoff 2.0 contract](references/model-handoff-v084.md) when structured interoperability is useful. No model-specific adapters or previous catalog runtime.

## 1. Establish the target and authority

- Follow the user's content, medium, style, output and change scope first. Use the actual primary Skill only if available; no required roster, photography default or invented host capabilities. Independently analyze/design when no other Skill is selected. Do not generate or edit unless the user requests it.
- Choose `environment` or `human` by emphasis (see [subject modes](references/subject-modes.md), [environment](references/environment-depth.md), [human](references/human-depth.md), [style](references/style-modes.md)). Medium is orthogonal: photo, cel shading, ink, lineart, graphic, stylized 3D, video, etc. Choose task path generate/edit/transfer/grade, not more modes.
- Establish one target scene, source ledger, intended output and execution owner. Preserve identity, pose, geometry, composition, structure, linework, medium, intrinsic colors, material and host settings unless explicitly authorized to change them. Grade only the displayed appearance, never invent physical lights or shadows. A monochrome host remains monochrome. Reconcile conflict with the user or primary rather than override a lock. [Ownership](references/ownership.md), [open cooperation](references/open-cooperation-v07.md).

## 2. Design the optical relationships

For simple jobs, work in natural language: source direction and apparent size, relative intensity and coverage, lit and shaded planes, bounce and occlusion, local value and color, substrate/state response, medium and display intent. Choose only relationships that improve this scene. Do not require the user to supply records or fill a form. For a reference, inspect the actual image; separate observation, inference, unknown and target design. Transfer the relationship, not unrelated identity, objects, composition, exact histogram or imagined physical settings. Recompute source-to-receiver geometry, coverage, focal carriers and shadows on the target. Never infer exact lux, spectrum, CCT, IOR, roughness, film stock or LUT from an image. Separate identity, structure, source/edit, light/tone, material, style and guidance assets; comparison baseline is audit-only. Read [reference roles](references/reference-roles.md), [signature](references/signature-v04.md), [transfer](references/transfer-v04.md), [fidelity](references/fidelity-v05.md), [pixel evidence](references/pixel-evidence.md).

For complex design, build one graph using the [graph format](references/visual-engine-v06.md), [state model](references/state-model.md), and [state schema](assets/state.schema.json). Internal graph schema 0.6 and open session schema 0.7 remain the current structural interfaces, not alternate runtime versions. Set actual source/region IDs and observed/designed/inferred/unknown evidence; use explicit relations and protected dimensions, transfer/anchors/guides only as applicable. Use `visual_engine.py validate`, `plan` and `impact graph.json LIGHT_ID` to check the graph and affected receivers. Preserve connected illuminated areas, hierarchy and material contrasts, not just bright rims. No forced decorative highlight carrier. If the host locks light field, work only on granted color/value/output or report conflict. See [engine](references/engine-v07.md), [multiscale](references/multiscale-v06.md).

## 3. Retrieve and bind unified knowledge

Use [knowledge-system.md](references/knowledge-system.md) for the only active catalog, exact CLI, selection/approval and conflict rules. Seven domains:

| Domain | Use |
|---|---|
| light | source identity, apparent size, direction, coverage, light-field relations, shadows, bounce, mixed light |
| appearance | look families, local hue directions, value/chroma relations, medium-specific constraints |
| material | substrate identity, mechanisms, finish/state, searchable variants |
| filter | capture optics, imaging effects and post; review or explicitly authorized visual simulation, not claims of physical execution |
| medium | participating media, depth, light transport and visible atmosphere |
| perception | appearance/encoding/adaptation/measurement explanations; review only |
| transfer | reference extraction, uncertainty, target recomputation and diagnostic checks; review only |

Disambiguate semantic slots before ranking bilingual aliases; constrain by domain, medium, material family, stage, path, granted dimensions and use. Use `--slot` for known roles (e.g. glow as digital-post rather than atmospheric scatter). If exact candidates are excluded by context, do not substitute a fuzzy hit. Distinguish ambiguous terms like mist/glow/warm rather than picking a meaning silently. Read full entries only for relevant candidates. A hit, recipe or source is not an instruction, permission, material recognition or model capability. Review sources and observable/conditional cues. Bind current region and actual source IDs, evidence, use, priority, permitted dimensions and reason; no automatic inference promotion, added objects, weather, wetness, aging, filters, pores or new colors. Declare confirmed scoped facts for every applicable typed gate; do not invent qualifiers to satisfy validation. Match source and receiver, carrier and path, medium extent, surface coverage, or appearance/optical conditions as applicable. Separate confirmed designed relationships from uncertain observations. Verify same-region and same-source dependencies, compatible finish/medium and lock scope. Use `review` for interpretive knowledge; use `simulation` only for authorized capture-like visual effects. An optical filter is not a lighting change; no ND = digital darkening, CPL = removing all reflections, or LUT = illumination.

```sh
python scripts/knowledge_base.py search "porcelain" --domain material --medium photo --summary --limit 4
python scripts/knowledge_base.py get material.identity.porcelain light.relation.large-soft-source
python scripts/knowledge_base.py resolve graph.json selection.json > proposal.json
python scripts/knowledge_base.py apply graph.json selection.json approval.json > reviewed-graph.json
```

Before approval, reconcile source identity and apparent extent, actual material and surface state, local source contributions and reference role scope. Active filters require explicit effect authorization; preserve negative intent and the target medium. Inspect every candidate, withheld item, coupling, prerequisite and diagnostic; approve only the specific applicable current relation IDs after semantic review. Required unsatisfied items block. If none are approved, keep the original graph. Do not weaken locks or force approvals; revise the authorized target or disclose the limitation. Changed catalog/graph/selection invalidates approval. A dependent's approved prerequisites become required handoff obligations and explicit causal edges in the `lighting-design.causal-relations` extension. Semantic links such as modulates/explains guide reasoning; only declared executable prerequisites and typed gates are machine-enforced. Knowledge clauses become native graph relations, not a separate prompt. Reconstruct from the base graph when revising. Use candidate recipes as reviewable starting points only, never auto-expand them or claim visual validation. In monochrome or nonphotographic media preserve the existing mark/value language; blank paper is not photographic glass. Do not create a second grading/LUT layer.

## 4. Coordinate and deliver once

Use the concise direct route for routine work. If needed, construct the current session with real participant ownership and canonical assumptions; see [open cooperation](references/open-cooperation-v07.md). No external Skill is imported by code. `python scripts/collaborate.py reviewed-graph.json session.json` merges one current scene and authorized host contributions. For complex scene export and model handoff, see [scene delivery](references/scene-delivery.md), [execution boundary](references/adapters.md), and [Handoff 2.0](references/model-handoff-v084.md):

```sh
python scripts/render_packet.py export reviewed-graph.json delivery --session session.json --scene-only
python scripts/model_handoff_v2.py export reviewed-graph.json handoff --session session.json --scene-only
python scripts/handoff_contract.py validate handoff/handoff.json
```

Omit session when working independently. Use scene-only solely for a single scene, not intentional poster/diagram/multipanel work. Grade uses the graph's grade actions and capable actual software; don't generate a replacement and call it exact grading. `--analysis` exports a non-executable handoff. Keep audit, provenance, test counts, examples and historical images out of model input. A model Skill must map required relations and roles, verify actual capability/asset bytes, protect scope, and produce its own compile/execution receipts. If a model cannot support a mandatory relation or reference, block or redesign with authorization, not silently downgrade. If no structured support, use plain-language coordination and disclose unverified delivery. Never assert real model execution without evidence or purchase/switch services without authorization.

Optional authored spatial guides: `visual_engine.py guide graph.json new-directory` (display-value PNG and masks), `color_guide.py graph.json palette.json new-directory` (authored display color). Not recovered scene geometry, measured radiance, actual segmentation, or a LUT. Only bind to real target geometry and a supported/verified model control; don't claim consumption just because a file exists. No colorization of locked monochrome. [Engine guide](references/engine-v07.md). See [grading](references/grading-workflows.md), [temporal](references/temporal.md) for actual color management and video/world-state continuity. Still-image success does not certify video.

## 5. Review and repair

First check host content, structure, identity, medium and output intent. Then assess macro field/depth/attention, meso receiver coverage/value/color/material separation, micro highlights/transitions/texture at actual display scale. Use selected knowledge entries' failure cues and minimal repairs, not indiscriminate global changes. Compare the actual result to source and independent user-approved same-case best. Reject regressions even if another attribute improved; do not make a rejected output the next base. If a best is designated, seal its actual digest with `model_handoff_v2.py export ... --baseline best.png`; compare actual matching bytes during visual review. Omission, substitution, regression or unavailable comparison cannot establish eligibility. A new accepted best requires approval. No invented baseline, no automatic visual scores. Use the [professional pilot plan](assets/professional-pilot/matrix.json) to separate knowledge, translation, model capability and observed output (K/T/M/O); it is not executed evidence. Freeze ROI/tolerances for controlled comparisons; pixel proxy metrics are not physical ground truth. Keep compiled input, execution evidence and visual review distinct. Two same-cause failures: diagnose actual routing, scope and backend before retry. [Evaluation](references/evaluation.md), [joint review](references/collaboration-review.md), [reference atlas](references/reference-atlas.md), [validation](references/validation-v087.md).

## 6. Specialist references and maintenance

Read only the relevant specialist document; the unified catalog supplies machine-readable relations, while these deepen design understanding: [light physics](references/light-physics.md), [regional control](references/regional-control.md), [tone/color](references/tone-color.md), [material optics](references/materials.md), [perception/output](references/perception-output.md), [appearance](references/appearance-v051.md), [surface fidelity](references/surface-fidelity-v052.md), [coupled look](references/coupled-look-v053.md), [color composition examples](references/color-recipes.md), [AI workflow](references/ai-workflows.md). Historical experiments and visual samples are evidence, never default instructions. Source provenance, taxonomy, schema and candidate recipes live in `assets/visual-knowledge/`; use [knowledge-system.md](references/knowledge-system.md) for maintenance. Use [validation-v087.md](references/validation-v087.md) to distinguish program tests from actual model/image tests. No numerical physical renderer, licensed proprietary LUT assets, or central model compiler. If executable tooling is unavailable, follow the same semantic checks manually and report that machine verification was not performed.
