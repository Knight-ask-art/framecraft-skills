---
name: clean-concept-lineart
description: >-
  Generate, convert, refine, and evaluate high-quality black-and-white structural line art for unoccupied environments, architecture, interiors, industrial spaces, and natural landscapes. Use for 黑白线稿, 场景线稿, 建筑线稿, 环境线稿, 照片转线稿, 图转线稿, 线稿优化, line-art prompts, background layout, or scene drawings intended for coloring, relighting, and ControlNet. Support both original generation and source-preserving conversion. Use a generative image model for finished artwork; choose an executable hybrid workflow with visual references and verified inputs, keep linework independent of lighting, and reject any revision that reduces realism or fidelity to the source or same-case historical best. Do not use as a character-illustration skill.
---

# Clean Concept Lineart V2.4 Research Preview — Visual Knowledge Engine

Produce a believable environment drawing with deliberate structural lines, confident strokes, and white surfaces available for later lighting. Judge the actual picture. A more elaborate workflow or higher test count is not a visual improvement.


## Research preview and generation boundary

This version preserves the V2.3 research archive and adds a curated, role-separated visual knowledge catalog and deterministic semantic retrieval. It is not a validated production release. Four prior canyon trials returned the wrong scene; two follow-up attempts hit the canyon category but failed fidelity and neutrality. No new drawing was accepted. A/B/C/D visual comparison remains unvalidated. Read [V2.4 research handoff](../v24/handoff.md) for current results and [V2.3 synthesis](../v23/research-summary-zh.md) for history.

Use an actual generative image model for final line art. Traditional edge detectors, OpenCV cleanup, CAD, 3D edge rendering, SVG tracing and other deterministic drawings are optional evidence or diagnosis only, never a substitute for a requested professional finished image. Code may organize images, compare outputs, check source identity or permission masks, and support the gate. Do not auto-create or execute external paid routes or LoRA without the user's authorization. Do not claim visual prompting trains model weights.

For ordinary work, choose the simplest supported generative route. Use actual current target image attachments for conversion, or create a synthetic structural reference when a complex original design genuinely benefits from it. Maintain the separation of scene, evidence and drawing. Use only an approved same-case base for repair; use finish references solely for technique, not geometry. Historical concept-usable but fidelity-provisional examples may be used only as explicitly labeled research demonstrations; never as a repair base or a production-quality gold standard.

When continuing research, read [V2.4 handoff](../v24/handoff.md), [visual KB protocol](../v24/knowledge-engine.md), [clean-room benchmark](../v23/clean-room-benchmark.md), [exact input manifest](../v23/input-manifest.json), and [follow-up result](../v24/v23-followup-run.json). Do not repeat the failed canyon route with an unchanged, unverifiable adapter. Resume controlled A only after actual target binding and isolated requests become possible. B/C/D require real discrete image selection at the documented capacity. Never attach rejected images, contact sheets, old scenes or report pages. Keep failures ineligible for reuse and promotion.

The previous [reconstruction-core protocol](../v22/reconstruction-core.md) is retained as a research route; its geometric guides are not final art. Apply the existing v2.1 strict gate unchanged to any actual promotion.

## Start with the deliverable

- Generate an image when asked to draw, show an effect, test a scene, or optimize an image. Provide prompts only when requested or when no image tool can execute the task.
- Default to an unoccupied environment. Do not add people, silhouettes, mannequins, or figures for scale. If a supplied original contains occupants, do not invent the geometry they occlude; resolve removal scope before claiming faithful conversion.
- Deliver one standalone scene per generation, without labels, report panels, grids, or comparison boards. Keep evaluation instructions out of the image request.
- Support both create-from-brief and convert-from-image. Treat optimization of existing line art as a revision of that same case, even if it is called conversion, refinement, or a new version.
- Use black linework on a visually clean white field; allow antialiasing. Never erase useful fine lines or simplify solid forms merely to increase the white-pixel count.

## 1. Lock the scene

Infer the operation and use existing preferences without unnecessary questions. Record a compact contract:

1. Case, operation, scene category, output aspect, and intended use.
2. Camera/viewpoint, major masses, and three to six recognizable landmarks.
3. Essential support, contact, opening thickness, and occlusion relationships.
4. Actual source and same-case historical best when present, with file identities.
5. For a revision, one defect or coherent region to change, plus invariants.

For original generation, choose a coherent camera and plausible construction. For conversion or repair, inherit the source's crop, camera, landmarks, and visible geometry. A descriptive prompt alone does not preserve an image.

Keep cases independent. Do not silently inherit earlier canal, palace, workshop, landscape, or style references. Include a past image only when it is explicitly selected and role-bound for the current task. Rejected outputs are ineligible as a base or finish reference. A new filename or case ID does not reset rejection history.

## 1a. Retrieve visual knowledge only when it serves the current scene

Use [visual knowledge engine](../v24/knowledge-engine.md). For a normal task, identify the scene and 3–8 concrete structure/finish tags from the actual target or brief; retrieve rules without enabling research examples. Run `python scripts/visual_kb.py retrieve --scene natural --case NEW --family NEW --tags rock strata fracture`. Read relevant records, not the entire image archive. Convert the selected structural rules into a concise current-scene instruction. Retrieval is metadata/tag matching, not embedding search or model training.

- The user source remains the only source of conversion geometry. Review unrelated real/synthetic structure photos only for analysis, never replace the target or attach them by default.
- Research-only finish drawings and provisional pairs need an explicitly requested research experiment. No production-grade artist pair has been certified in the seed collection. Select at most one example of each supported role. Preserve held-out families, and never attach a failure image or diagnosis record to the generator.
- For an experimental A/B/C/D route, use the planner as a **preflight plan**, not evidence that images were bound. Check the actual adapter capability and independent request. `--explicit-binding` and `--isolated` must describe real observed capabilities, never assume them. A blocked arm stays blocked; a text-based extraction of principles is a separate research condition, not visual conditioning.
- Archive actual output and source/adapter receipts; review full frame and native crops using the existing strict gate. The KB does not promote pictures. Only add a candidate as a positive reference after the documented intake review. Keep old best and reject identities immutable.

## 2. Choose the least complex executable route

Separate three responsibilities. They can be handled in one supported image call; three layers do not require three model calls.

| Layer | Decide | Limitation |
|---|---|---|
| Scene | What exists, where it is, how it connects, and what the camera sees | An invented blockout is not source truth |
| Evidence | Why a line belongs: silhouette, occlusion, plane break, joint, selected material boundary | Predicted depth, masks, and generic edges are proposals |
| Drawing | Which supported lines to draw, with what hierarchy, density, and finish | More edges do not mean better drawing |

| Inputs and task | Execute | Record honestly |
|---|---|---|
| Text brief only | Scene contract → direct structural drawing → visual review | Designed geometry |
| Text brief; direct drawing repeatedly loses form or adds tone | Generate and review a synthetic structural reference → attach it for line conversion → compare | Two real calls; synthetic reference, not a real-photo benchmark |
| Source image and editing capability | Actual source attachment → semantic line conversion → source comparison | Source-bound editing, not depth/normal fusion |
| Source plus a reviewed line-finish reference | Attach source first and finish reference second → source-bound drawing → compare | Borrow stroke hierarchy only; reference contributes no scene geometry |
| Aligned maps and compatible control model | Validate maps → select necessary controls → conditioned drawing → review | Exact executed controls and conventions |
| Trusted 3D and matching camera | Visible selected geometry edges → deliberate line finish → review | Actual geometry and camera |
| Existing line art | Same-case historical best → one bounded revision → comparison gate | Candidate until accepted |

Read [routing and executable preflight](../v21-routing.md) and, when controls exist, [evidence rules](../v21-evidence.md). Do not run a stack of models merely because the subject is architectural or natural. Select controls to resolve an observed problem.

For source-first design, inspect and approve the intermediate reference's scene, geometry, and camera before conversion. Keep its role separate from an accepted line-art best. Use this only when creating an original design; never replace a user's actual source with a synthetic substitute. The planner covers the subsequent conversion call; record the source-creation call separately. A change of subject or geometry makes a new exploratory case, not a controlled A/B win.

Keep a structure guide and a finish reference distinct. A guide must be registered to the source; a finish reference supplies only stroke quality, hierarchy, and detail rhythm. Use at most one supplementary reference per call in the legacy v2.1 adapter. The V2.3 multi-example experiment is separate; run it only when the active tool supports the required count and actual role selection. Inspect it and document its role before attachment. Reject scene leakage, source redesign, new tonal shading, or loss of realism even if the strokes look better.

### Verify the actual call

Read [tool adapters](../v21-adapters.md). Before invoking a generator:

- Supply the current-scene instruction through the actual supported interface. If the live tool infers its instruction or image selection from conversation and does not expose explicit prompt or reference fields, minimize the current context, do not invent parameters, and record unavailable evidence. Do not claim an explicit prompt or binding that was not exposed.
- Attach the original or approved base through a documented image-input field. Inspect local images first. A path mentioned in prose is not an attachment.
- Make new-image calls independent. For edits, state the image role and repeat invariants.
- Use mask, seed, size, depth, normal, or ControlNet parameters only when actually exposed and supported. A verbal request to preserve pixels does not prove a pixel lock.
- Record prompt, source/base hashes, actual arguments, output identity, and executed controls. Unknown model/seed/settings remain unknown.

If the interface cannot bind the source, stop that conversion route. If exact local editing is unavailable, label the output a full-frame edit candidate; never certify strict local preservation. Do not silently substitute an unrelated image.

## 3. Construct and finish the drawing

Use [prompts and scene examples](../v21-prompts.md). Order the prompt: task/input role → scene/camera → physical relationships → line language → one requested change → concise exclusions. Prefer concrete structure to strings of quality adjectives.

### Select lines by purpose

- Keep visible silhouettes, occlusion boundaries, meaningful plane changes, construction joins, and important openings.
- Add material/design lines that aid later rendering: selected stone joints, timber connections, panel seams, geological fractures, or distinctive ornament.
- Use selected interior contour indications to describe curved forms; not every useful line creates a depth discontinuity.
- Omit shading strokes, cast-shadow borders, reflected scenery, highlights, surface noise, and duplicate contours. Preserve a structural edge even when a shadow coincides with it.
- Do not delete a line solely because it is short, faint, isolated, or missing from a predicted map.

### Balance structure and white space

Use modestly stronger primary occlusions, finer structural lines, selective fine details, and sparse distant indications. Preserve clean joins and physical thickness. Maintain large, medium, and fine structural scales, especially in focal foreground objects.

White space is the area between meaningful lines. It is not permission to remove medium-scale geometry, merge rock planes into flat puzzle pieces, omit rail connections, or replace an intricate machine with a silhouette. If a simplification loses volume or realism, reject it.

Avoid thick coloring-book outlines, uniform CAD tracing, all-over microtexture, decorative jitter, and repeated equal-weight distant details. Keep important local information while reducing repetition with distance.

Choose a profile:

- **Structural:** prioritize credible masses, joints, and open material surfaces for flexible relighting.
- **Design-detail:** preserve characteristic architecture, functional machinery, and intentional ornament. Added detail must explain structure or identity, not simulate tone.

### Adapt to the scene

- **Architecture:** preserve wall/opening thickness, roof assembly, column/beam contact, receding modules, and connected stairs. Keep perspective rather than replacing it with parallel orthographic edges.
- **Interiors/industrial:** preserve floor contacts, machinery scale, rail joints, ceiling supports, windows, and circulation. Do not invent clutter to imply quality.
- **Natural terrain:** establish landform masses, medium geological planes, shoreline, overlap, and selected finer branching fractures. Keep recesses and arch undersides white while showing their thickness. Reduce distant detail; do not globally reduce all crack detail.
- **Water/glass/foliage:** preserve physical bounds and frames; leave reflections for Pass 2. Group foliage into believable connected volumes instead of tracing every leaf.

## 4. Revise from the historical best

Use the current same-case incumbent, never the last generated candidate by default. Retain the immutable original where available. Compare every revision to both, including full-frame style changes and conversions with an existing best.

Identify one actionable defect. If a precise editor exists, apply a small reviewed permission mask and protect adjacent correct structure. Otherwise label the operation a source-bound candidate without a pixel-preservation guarantee. Use the supported image editor; do not silently substitute raster surgery. Legacy cleanup utilities are archived experiments, not the default creative workflow.

Strict local repair requires identical dimensions, a meaningful change inside the permission mask, zero changed pixels outside it, intact protected structure, and a continuous seam. A mask audit alone cannot establish geometry or realism. Do not rescale, auto-align, threshold, or add metric tolerance to conceal a global redraw.

After two consecutive failures of the same route, change the method or retain the best. Do not run an indefinite correction chain. Keep failed images for diagnosis only.

## 5. Accept the actual picture

Read [acceptance criteria](../v21-acceptance.md) and [enforced gate commands](../v21-gate-integration.md). Use the v2.1 strict entry point; archived legacy APIs are not an acceptance shortcut. Experimental V2.3 inputs do not weaken this gate.

Inspect thumbnail composition, the full image, and at least three native-resolution regions covering structural risk and quiet-surface finish. For revisions compare the actual source, best, candidate, mask boundary, and protected joints at matching coordinates.

Evaluate eight dimensions separately: scene fidelity, camera fidelity, geometry, occlusion, realism, line utility, illumination neutrality, and detail discipline. Record observable evidence. Any worse or uncertain dimension rejects the candidate. Require at least one actual improvement before promotion. Never demote a passed best to provisional. Rejected file/pixel identities are ineligible as a base.

Keep these results separate:

- **Execution valid:** correct scene, actual inputs, supported route.
- **Picture accepted:** absolute visual requirements and case comparison pass.
- **Route validated:** repeated independent benchmark cases pass.

Do not infer visual quality from script tests, self-traced anchors, absence of errors, or one attractive sample. A technical edge guide is not a finished professional drawing. Failed or uncertain evidence leaves the best unchanged.

## 6. Show the result and hand off

When the user wants evidence, show actual pictures first. Identify the source or historical best, the concrete gain, remaining defects, and acceptance outcome. Keep the exact prompt and run evidence available without burying the picture in architecture prose.

For Pass 2, attach accepted line art, preserve camera/layout/geometry, and specify materials, palette, light direction, atmosphere, and finish separately. Remove raw ink outlines for photorealistic results. Use the same accepted layout for two different lighting directions before claiming relighting robustness. Keep color renders separate from line-art history.

For version acceptance use [benchmark protocol](../v21-benchmark.md). Report executed, blocked, and untested routes separately. Preserve all original RC7 assets and case states; [baseline integrity](../baseline-integrity.json) records their identities. Historical RC notes document earlier experiments, not default instructions. See [primary sources](../v21-sources.md) for the research basis.
