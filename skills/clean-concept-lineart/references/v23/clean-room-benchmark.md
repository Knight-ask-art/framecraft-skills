# V2.3 — Visual few-shot clean-room benchmark

This is an unvalidated experiment, not the normal generation default. Read `input-manifest.json` and `experiment-record.json` before selecting any image. Do not send those records, this protocol, review sheets or archive screenshots to the image generator. Load only the actual images required by the current arm. Do not load the archive's visual history into the generation context.

## 1. Fixed target and demonstration

Target `v23-canyon-001`: `assets/v23/inputs/canyon-target.png`. It is a synthetic 3:2 photographic reference, not a real photograph. Match the left sloping rock slabs, near-vertical layered right cliff, dry stony wash, distant stepped canyon wall and sparse shrubs. No sea, sea arch, buildings, stairs, street or people. Preserve actual camera and source geometry.

Example pair: `assets/v21/limestone-structure-source-v21.png` and `assets/v21/limestone-finish-reference-v21.png`. This is a different synthetic scene, with a concept-usable line drawing and provisional strict fidelity. Its usefulness is limited to demonstration; never use it as the canyon's source or repair base. It is not a professional artist's paired ground truth. B/C/D can be preliminary only; replace with a licensed, verified same-category pair when available. Retain the old data when changing datasets and label the new benchmark revision.

Optional detail: `assets/v23/inputs/rock-stroke-detail.png` is a native crop of the same demonstration drawing, no generated or modified lines. The extra crop tests whether a local emphasis view helps, not independent training information. It does not establish a new scene. Inspect it before use.

## 2. Separate arms and runs

| Arm | Ordered actual image inputs | What changes |
|---|---|---|
| A | target | source-only conversion baseline |
| B | target, demo_after | add same-category line-style example |
| C | target, demo_before, demo_after | add paired example input and output; infer selectivity |
| D | target, demo_before, demo_after, detail | additionally emphasize local line rhythm |

Use a new conversation or genuinely isolated model request per run when necessary. Each request has a single intended output and only its arm's images. Do not carry earlier outputs as implicit references. If the current chat image tool only selects from conversation context, exact file binding may be unobservable; say so and use a minimal new chat with only the intended images. Opening a new conversation reduces visible-context interference but does not prove isolation from all personalization or backend state.

The existing v2.1 preflight adapter admits at most one supplementary image. Use its supported route for A/B. Do not bypass it or fabricate parameters for C/D. C/D require a tool whose real contract supports the needed image count and actual selection. If unavailable, label blocked; an assistant's analysis of the pair translated into text is a different exploratory arm, not C/D. Do not fake multi-image execution by providing file paths as prompt text. Do not use a contact sheet or prompt-like infographic as a substitute for the discrete images.

Hold target bytes, aspect, actual endpoint, settings, and core prompt constant as far as exposed. Record any unavailable model/version/seed as unknown. Use same seed only if genuinely controllable. Start with two attempts per arm for feasibility; the inherited benchmark's three or more independent attempts per relevant fixed case applies before a stability claim. When the scene is wrong twice, stop that route. Do not proceed to more expensive or more complex arms merely to fill the matrix. Re-run A independently if prior A attempts were invalid.

## 3. Core instruction

Use the same concise core instruction across arms. Do not pass the experiment name, evaluation labels or release metadata into the generator.

```
Convert the target photograph into a finished professional black-and-white environment layout. Preserve its exact camera, crop, perspective, rock masses, dry channel, foreground overlap, distant cliff and existing vegetation. Use fine confident black ink lines on a clean white field. Describe actual rock volume, plane changes, interlocking fractures, overhang thickness and visible occlusion; keep major, medium and selected fine structure. Stronger near occlusions, finer internal form, economical distant marks. Retain believable geological irregularity and visual depth without uniform closed outlines. Keep material surfaces white, including recesses. No shading, shadow edges, hatching for tone, gray wash, reflections, texture noise, people, architecture, labels or panels. One standalone image.
```

B append: `The additional drawing is a style/line-selection example only. Use its stroke hierarchy, not its scenery.`

C append: `The two additional images are a before/after example of another scene. Learn which physical lines are retained and which lighting or texture features are omitted. Only transform the target, without copying the example's objects or camera.`

D append the C suffix, then: `The final close-up is a crop of that example's drawing, supplied only to emphasize line weight and organic fracture rhythm.`

Adapt these only when starting another benchmark target; freeze wording within a comparison. For the actual tool, follow its current documented input interface. Some built-in tools infer the request from the conversation and do not accept explicit prompt/reference IDs; do not force deprecated arguments. Record binding and prompt evidence as unavailable where they are not exposed.

## 4. Execution receipt, then visual review

Record actual tool name; actual supplied inputs/roles, available input evidence; output path/hash; available prompt and seed; result status. Hashes do not prove conditioning. A candidate with visibly wrong scene, copied demonstration scene, multi-panel output or incorrect deliverable is invalid execution. Do not judge method quality from it. Missing reliable binding makes the comparison exploratory even if the scene is correct; do not report it as a controlled A/B gain.

Inspect thumbnail/full frame/native-size details for geometry, contact, occlusion, medium-scale structure, stroke hierarchy, white surfaces, material-specific lines and line utility. Compare all valid alternatives against the fixed source, and against the same-case historical best if one exists. First baseline is not a best until accepted by the inherited absolute gates. Preserve the original and all genuine failures. Require improvement without any realism/geometry/lighting-neutrality regressions; uncertainty is a veto. No invalid or rejected candidate is an input for the next generation. Record route-level vs image-level verdict separately.

## 5. What to do after feasibility

If the visual-pair route produces repeatable improvements, expand to independent architectural, modern interior, industrial and natural cases and actual real-photo conversion. Use approved/licensed artist pairs where possible, with explicit provenance. Run held-out subjects and matched source comparisons. Validate each eligible line drawing via two actual generative relighting outputs from the same accepted line drawing, then judge camera, support, object count and occlusion. If not validated, report blocked/untested and retain incumbent. No release promotion on script tests or one attractive output.
