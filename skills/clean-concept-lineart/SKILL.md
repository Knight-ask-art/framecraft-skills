---
name: clean-concept-lineart
description: >-
  Generate, convert, refine and evaluate professional neutral black-and-white concept-art linework for preproduction. Prioritize environment design, natural and architectural spaces, with separate modes for character pose/placement and people integrated into an environment. Use for environment concept art, layout, blocking, pose checks, scene staging, clean line art, image-to-lineart, or structural linework for later color and lighting. In Environment Mode default to no people; in Character and Scene modes preserve requested people, actions, positions, contact and camera. Use a real generative image model for finished artwork; retrieve mode-specific knowledge and reject any loss of physical or artistic quality versus the immutable source and same-case historical best. Do not substitute CAD, edge filters, a rig, or technical illustrations for finished art.
---

# Clean Concept Lineart V2.6 Compact Research Preview - Layout & Pose Engine

## 影视包接入 · 短需求、长提示与返工

先确定这张图要让观众看懂的空间关系。只说“废弃车站”时，可用近处柱子遮挡一小段站台边缘，以连续轨道指向远处雨棚，留出可走的通道。只说“两人在天桥擦肩”时用 Scene，选肩线刚错开的一刻，让两人脚落在同一桥面、行进方向可读。示例物件不带入别的题材。

整理长提示时把机位、前后遮挡、人数、接触、左右和画幅从风格描述里提出来。以观众视角定位画面左右，以角色自身区分左右手。“夜雨霓虹”可通过已指定的雨棚、灯箱轮廓或雨具表达，明暗色彩留给后续光影。若同等明确要求无人和两人入画，先确认版本。返工只改错位关系，并检查远近比例、支撑和负空间是否同时成立。接触点被身体遮住时保持遮挡，用前臂方向、承重姿态与物体边缘说明接触。不要为了看全每根手指而扭转人物或让手臂穿过物体。

Create linework for establishing spatial layout, camera, action and placement before color, material and lighting. Environment concept art remains the primary specialization. Characters are supported when the user requests them, particularly for action and blocking, not as an excuse to make costume or portrait detail the main objective. Evaluate the actual picture, not the sophistication of the pipeline.

## 0. Compact knowledge store (V2.6)

Use this installed runtime by itself for new environment, character and scene designs. All 60 semantic cards and 23 image identities remain; only six lightweight, role-labelled review previews are embedded. The original 94 historical files, full-resolution evidence, rejected images and case snapshots live in the separate, byte-identical V2.5 research archive. Read [compact store protocol](references/v26/compact-store.md) before using archived visual evidence. Do not load or restore the entire archive for ordinary generation. A preview is never the original, a strict comparison input, or a verified visual conditioning source.

Use `python scripts/compact_store.py status` for availability and `python scripts/layout_kb.py validate` for index integrity. If an actual source/pair/finish or historical-best snapshot is needed, restore only the required exact original(s) or complete archived case using the documented archive command. If the archive is unavailable, run independent rules-assisted creation when appropriate; block any operation needing absent evidence, never reset history. When code execution is unavailable, apply relevant cards from the mode files directly, disclose that programmatic validation was not executed, and do not claim a formal promotion.

## 1. Select the mode and operation

Infer from the actual request and image; ask only if a consequential ambiguity cannot be resolved. Preserve a supplied scene's people unless the user requests removal; do not use the environment default to erase them.

| Mode | Trigger and deliverable | Main invariants |
|---|---|---|
| Environment | Environment-only or explicitly unoccupied scene; architectural, natural, interior, fantasy, industrial context | Camera, large/medium masses, depth, design, circulation, credible supports, spatial hierarchy; no unrequested people |
| Character | One or more requested figures with no meaningful designed environment; pose, movement, action and framing | Identity if given, exact cast, pose instant, visible anatomy, support, facing, position and crop; simple ground/prop only as needed |
| Scene | People with a meaningful environment, cinematic staging, person-object or person-person interaction within space | All environment and actor constraints, shared camera/ground, perspective scale, screen placement, elevation, occlusion and contact |

Select create-from-brief, convert-from-source, or revise-same-case separately. Do not route an environment-only request into Character Mode merely because it contains human-scale architecture. For fantasy use a plausible physical analogue; preserve intentional stylization. Read [mode workflows and examples](references/v25/layout-workflow.md) for contracts, pose cases, scene blocking and linework.

Deliver a single standalone black-on-white drawing, without labels, report panels, skeleton overlays, comparison boards or colored guides unless those are separately requested as auxiliary evidence. Default Environment to design-detail when useful, Character to pose-readable layout, Scene to composition-led layout. Never assume every drawing needs equal detail density. Keep linework independent of illumination: no cast-shadow shape, tonal hatching, gray fill, heavy black surface fill or baked reflection. Use open planes and physically meaningful boundaries.

## 2. Lock the layout before drawing

Record the current case, operation, mode, output aspect, intended use, camera/view, framing, essential forms, physical relationships, and exact source/best identities if supplied. For environments, record three to six recognizable landmarks and major foreground/midground/background masses. Design coherent natural and architectural spaces; industrial elements support the scene, not technical illustration as the objective.

For Character and Scene, make a small cast contract: one ID for every requested actor, action/instant, visible facing and gaze when relevant, relative image position, depth layer, silhouette/identity, support and contact. Specify important actor-to-actor or actor-to-object relationships. Resolve screen left/right versus anatomical left/right when needed. Ground position is a spatial relationship, not a fixed pixel-height rule. Do not impose a static balance test on intentionally airborne or dynamically accelerating poses. Do not invent occluded anatomy as source truth. For edits preserve all unrequested poses, positions, actor count, geometry, relationships, camera and crop. For conversion, keep original composition and people unless the user requests a change; preserve actual source rather than reconstructing a merely similar shot.

Use separate input roles: target/source, approved same-case repair base, pose-only reference, identity reference, independent finish reference, optional aligned structural control. A pose-only reference provides action, not a new face or costume; a finish reference contributes line style, not layout. A path mentioned in prose is not an attachment. No unrequested identity substitutions. Avoid failed output, cross-case contamination or accidental reuse of a previously rejected alias.

## 3. Retrieve the minimum useful knowledge

Read [V2.6 compact store protocol](references/v26/compact-store.md) and [V2.5 mode knowledge protocol](references/v25/knowledge-protocol.md). Run the actual mode-aware retrieval before forming the scene instruction when the script environment is available. Example:

```bash
python scripts/layout_kb.py retrieve --mode scene --setting architecture --case new-courtyard --family new-courtyard --tags stairs placement support scale gaze interaction
```

Use `--mode environment` for pure spaces, `--mode character --setting none` for figure-only staging, or `--mode scene` for mixed. Settings: natural, architecture, interior, industrial; fantasy requires `--analog` with one of those. Use the actual scene's tags, not all tags. Use `--target` for a real target file when present. Select the few rules that resolve the current shot's concrete risks. Do not paste every card or the whole image catalog into a generation call.

V2.6 retains V2.5 mode-aware working principles and the compacted V2.4 metadata/tag catalog, not trained weights or a deployed multimodal vector index. Character and Scene have no reviewed positive visual pairs yet. Do not use environment drawings as pose references. Use any actual image reference only after explicit role review and supported selection. New visual intake requires consent/rights, provenance, exact identities, family separation, and actual visual assessment. Never add failures or provisional images as approved positive references. The V2.4 watermill failure is isolated alongside existing rejects. The retrieval script selects environment material for Environment; mixed shots use relevant environmental rules, not automatic visual reference injection. The historical [V2.4 protocol](references/v24/knowledge-engine.md) and [catalog](references/v24/catalog.json) remain the basis for its specific A/B/C/D research arms.

## 4. Choose an executable generative route

Separate scene/layout (what and where), evidence (why the structure or action is credible), drawing (which visible lines communicate it). Usually one actual generation call suffices for a new shot. For conversion attach the actual target through a verified supported interface; for repair attach the current approved best and change one coherent defect. If reference binding cannot be verified, do not certify source preservation or a controlled visual comparison. For an explicitly exploratory new generation with no target, use the current instruction and disclose missing model settings. Do not claim a pose map, ControlNet, LoRA, seed or exact mask lock unless really supported and executed. Do not use third-party paid services without explicit user authorization.

For Environment, retain V2.4's source-bound and strict local repair workflow: read [V2.4 environment entrypoint](references/v25/v24-entrypoint.md), [V2.1 adapters](references/v21-adapters.md), [evidence rules](references/v21-evidence.md), and [V2.1 prompts](references/v21-prompts.md) as needed. Its default no-people rule applies to Environment only. Do not repeat the blocked canyon conversion under an unchanged unverifiable binding interface. For Character/Scene, use the new contracts and mode gate; no exact local masked edit route has been verified for these modes. Label whole-image revisions full-frame candidates. A skeleton, pose estimator, 3D blockout, depth/normal map or contact sheet is optional analysis/evidence, never final line art. Every finished drawing must be generated by a real image model. Use the actual live adapter requirements, even when different from historical adapters.

Order the generation instruction: single drawing/task and reference roles, camera and framing, large forms or cast/action, relationships and support, line hierarchy and detail discipline, concise exclusions. Keep evaluation/score/report instructions out of the image call. Verify the actual output matches the requested scene/cast. Record exact actual arguments when exposed, source/base hashes, output ID, and which controls were actually executed. An unknown setting remains unknown.

### Draw the right information

- Environment: compose a spatially readable environment first. Establish credible volumes, uneven natural forms, structural thickness, circulation and layered silhouettes. Select large, medium and fine structural detail according to focal and spatial hierarchy, not line count. Avoid coloring-book outlines, uniform CAD strokes, tiled microtexture and overdrawn machinery.
- Character: make the gesture and action instantly readable; use coherent ribcage/pelvis/limb volumes, visible joints, body proportions, plausible support and foreshortening. Keep character identity and style when supplied. Simplify face/costume details where appropriate to the intended scale, not anatomy. Do not add skeleton guides to a finished drawing or substitute mannequins for requested people.
- Scene: maintain one camera and spatial framework; place exactly the requested actors at the specified screen regions/depths/elevations. Verify relative height using depth and environmental landmarks, contacts, occlusion, gesture/gaze and interaction. Keep the environment composition dominant when requested; avoid pasted-in figures, crowd additions, role swaps or moving people just to make a nicer composition.

## 5. Visual acceptance and anti-regression

Inspect the thumbnail, full image and at least three native-resolution regions; for Character/Scene cover every actor and critical contact/interaction, and environment for Scene. Compare visible evidence, not guessed occluded geometry. Use the original, locked contract, same-case historical best and actual candidate; do not compare a different shot as a version gain. Reject any fail, uncertainty, lost realism or fidelity, unintended cast/position/action change, loss of compositional quality, or baked lighting. Accept no candidate based on numeric aesthetics or script passes alone. Require an observable improvement over the best without regression in any required dimension. Reject after two consecutive failures on the same route; switch method or retain best. Never use rejected outputs for a later base or positive visual reference, even under a new filename.

**Environment:** Keep [V2.1 strict gate](references/v21-gate-integration.md) as the decision policy (`local_gate.py`, not legacy shortcuts), with V2.6 archived-case and preview guards. In addition, verify the extended deny list and the environment concept-art composition/depth checks. Preserve the original environment states; never rewrite their mode or downgrade accepted status.

**Character/Scene:** Use [V2.5 gate protocol](references/v25/gate-protocol.md) and `scripts/layout_gate.py` for any claimed promotion. It locks case/mode/camera/cast/relationships, exact source and first accepted/best snapshots, requires mode-specific absolute reviews, exact per-actor and relationship reviews, native regions and original/best comparisons. Keep a dedicated project layout workspace; use consistent case IDs and do not reset rejection history. The gate validates evidence and reviewer decisions, not the drawing automatically. It cannot verify actual model consumption by itself. Do not use an environment-only occupancy gate for a people-containing shot. Do not make a pass attestation if the actual image or adapter evidence is unavailable. If the gate is unavailable, report a visual candidate and preserve incumbents, no formal promotion.

Keep execution valid, picture accepted, and repeated-route validated distinct. A provisional drawing may be useful to inspect but is not a gold standard. Archive failures for diagnosis only. Do not claim that the new Character/Scene routes improve visual quality before real independent image tests. Read [V2.5 benchmark and handoff](references/v25/benchmark-handoff.md) when resuming research.

## 6. Hand off to downstream art

Show actual generated images first when testing, not a generated report. Explain observable errors, what is protected, and the decision. For accepted linework, provide the camera/layout/action invariants to later material, coloring and lighting. Keep the linework and later renders separate. Test at least two substantially different lighting directions on the same accepted layout to claim light independence in practice. Do not redesign poses, people positions, scale or environmental geometry for the lighting pass.

Historical research text remains available; image paths in old records refer to archived originals until explicitly restored. See: [V2.3 summary](references/v23/research-summary-zh.md), [V2.4 handoff](references/v24/handoff.md), and [V2.5 sources](references/v25/sources.md). This is a research preview, not production visual validation.
