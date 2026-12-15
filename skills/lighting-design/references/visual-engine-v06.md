# Visual Light-Color Engine v0.6: one target graph

This documents the compatible graph format. Use the current 0.7 compiler behavior in [engine-v07.md](engine-v07.md). The graph is a semantic design contract, not measured radiance, geometry, inverse rendering, a trained model, or a guarantee of generation fidelity. Do not require the user to fill it out. For simple requests use the short LCS path instead.

## 1. Author the graph

Start with the actual user target and the existing LCS schema, `assets/state.schema.json`. A complete graph has exactly:

- `version`: `0.6`.
- `state`: the existing full LCS object; write concise target-specific light definitions and regions. Use the same state for every Skill. A region's `sources` lists only light IDs that actually contribute to that region according to the intended design. Its `response`, `value`, `color`, `transition`, and `anchor` are short, complementary statements, not repeated prose. Unknown evidence is not an invented source.
- `transfer`: null for original generation/edit/grade without a style-light reference; otherwise `{signature, contract, critical_relations}`. Use the compatible v0.4 signature and contract, but remove `target_state` from the embedded contract because `state` already owns it. The actual reference path and hash must verify. Map every reference relationship to apply/adapt/omit. Never invent a source hash or evidence. `critical_relations` names important active source relationship IDs.
- `relations`: target relationship rows. Each has `id`, `axis` (`light`, `surface`, `value`, `color`, `medium`, `attention`, `texture`), `scale` (`macro`, `meso`, `micro`), `regions`, `sources`, `reference_relations`, `intent` (`design` or `preserve`), `dimensions`, `instruction`, `review`, and Boolean `critical`. Use exact existing region/light IDs; `reference_relations` names active source IDs. `dimensions` names authorized LCS dimensions, not extra changes to content. A preserve edge has no change dimensions. A relation states the *connection* between roles, not a duplicate of each region's appearance. Write 4-10 decisive relationships when sufficient; do not manufacture rows to meet a target count. All known receiving links must be represented when designing physical lighting; tone-only and existing-source value/color-only edits need not recreate the light ledger. A source linked to several regions is not proof it reaches every other region in the row; actual links come from each region's `sources`.
- `anchors`: [] unless a focal/support/background reflection or light aperture is significant. Each has `id`, `region`, `neighbors`, `light`, `mechanism` (specular/diffuse/transmitted/emissive), `carrier`, `provenance` (existing/new_scene_design), `attention_role` (focal/support/background), `instruction`, `review`. Bind the actual receiving light and an attention relationship including the focal/context region IDs. A bright aperture is not a subject's focal highlight. Select an equivalent carrier only in authorized new-scene design. Protected edits do not invent new materials or props. If the target has no compatible carrier, omit the inapplicable source relation with reason or keep the unresolved comparison pending; never secretly redesign the target.
- `guide`: null unless a target-space guide is useful and a suitable tool route may exist. See section 3.

Three scales are complementary, not seven separate render passes. Macro organizes relative value/depth/attention, meso resolves light-to-plane and material/color links, micro describes local reflection, edges and detail. Human mode protects identity/pose and skin; environment mode prioritizes spatial/material depth. Keep high-key, neutral and saturated looks as legitimate as low-key. Do not automatically add fog or grain. Read only the existing specialized knowledge that is relevant to this scene.

Use the packaged examples in `assets/v06-examples` as structure examples, not prompt templates for unrelated scenes. The navy example is environmental transfer; the vermilion example is human transfer; the high-key example demonstrates a bright design and actual guide export. All are planning examples, not accepted generated results.

## 2. Compile and dispatch

```sh
python scripts/visual_engine.py validate graph.json
python scripts/visual_engine.py compile graph.json > plan.json
```

The compiler validates old signature/contract/state constraints, source binding, target receiving links, active mappings, dimensions and anchor adjacency. Its structural checks do not prove the natural-language statements are accurate. `prompt` is the current generation request. `control_packet` exposes structured receiving roles and relationships for an adapter; it is not a native model API. The old full prompt is retained for review, not for submitting alongside the new prompt. Inspect concise role clauses for omissions/conflicts; do not send the entire graph, historical case or evaluation matrix. The current compiler retains temporal continuity and the grade-only path; broad unapproved edit descriptions are kept out of the delivery. For simple original tasks use `light_color.py`. For old stored v0.5.3 requests use the existing compatible compiler rather than silently reinterpret them.

Actual dispatch: verify the available backend's independent prompt, edit source, image reference and condition semantics before calling it. `signature_only` reads the source during analysis and submits only the target; it does not guarantee context isolation in a context-driven generator. `image_guided` requires genuine capability and explicit reference roles. An actual edit always binds the true edit source. A returned image does not prove the model read every condition. If provider input can be observed, save the exact submitted text and receipt (not a reconstruction from the plan):

```sh
python scripts/visual_engine.py delivery-check plan.json actual-submitted.txt
```

Text equality is not provenance attestation. When the provider does not expose actual inputs, record exploratory execution only. A failed or unrelated result is never a new baseline.

## 3. Optional authored guide, not inverse rendering

The guide exporter accepts a new still-scene target design, not an existing protected edit or a video. `guide` fields: `frame` is `target_design`; `width`/`height` are integers 64-2048 (maximum 2.5M pixels); `layout_basis` explains how the target coordinates were authored; `layers` contains 1-32 unique region IDs. Each layer has `region`, unique integer `priority` (larger overlays smaller), `shape` (`{"polygon":[[x,y],...]}` in normalized coordinates or `{"mask":"file.png","sha256":"..."}` for a real single-channel aligned mask), and `level` (0-1 authored display OKLab L or `{"from":[x,y],"to":[x,y],"levels":[L0,L1]}`). Explicitly order visible layers; fully hidden/degenerate layers fail. Do not derive target layout by copying source pixels, especially across content. A sketch is an approximation, not actual normals, depth, photometric light energy, or segmentation.

```sh
python scripts/visual_engine.py guide graph.json new_empty_directory
```

Outputs: `value-guide.png` (neutral sRGB-encoded display-value approximation, transparent unknown area), `known-mask.png`, one visible-role grayscale mask per layer, and `manifest.json` with actual file hashes/coverage and graph hash. The guide is not a finished image; masks are the authored visible regions, not automatic semantic recognition. Never route it into a depth or normal control just because a graph tool accepts images. If the actual backend supports a suitable image/region/value condition, verify geometry, preprocessing, condition meaning and accepted alpha/mask format, then actually bind the files and record the adapter's real request. Otherwise leave the guide unused and use the supported text/reference route. No tested ComfyUI node graph is bundled; no model adapter is asserted installed or run.

## 4. Validate result and refine only the failing link

Review target and protection before judging style. At normal display size, examine attention placement and depth; then compare receiving planes, material-based highlight continuity, adjacent contrast and local chroma; finally examine detail distribution. See `multiscale-v06.md`. Preserve the reference as evidence and separately retain only an approved same-case best. To adjust a result, diagnose its failing graph relations and revisit dependent light/region/appearance links; do not automatically inherit the latest failed output. Do not repair all axes by a global filter.

Use `assets/v06-examples/review-template.json` as an unfilled record shape. Fill actual legacy review fields, graph hash, provider input record, exact submitted text, reference IDs and actual output hash, plus every relation and anchor review and the seven legacy transfer checks when applicable. Run `python scripts/visual_engine.py review graph.json review.json`. The graph checks record consistency and image file readability, not actual provider provenance or aesthetic merit. If a guide was used, inspect its real binding and hashes separately. If numeric diagnostics were used, inspect their unresolved/regressed items separately. A synthetic test fixture is not execution evidence. Never promote a candidate automatically; only actual visual judgment and user approval can establish an accepted baseline.

## v0.6.1 maintenance
Graph and review version stay `0.6`. Compact still prompts retain known color adaptation and viewing surround (when color changes are authorized for edits). `review` returns nonzero for ineligible records; `delivery-check` returns nonzero for unequal text. If a guide is authored, add `execution.guide_execution` with `status` (`used` or `not_used`), `reason`, `manifest` (file record or null), and `bindings` (list). For `not_used`, manifest is null and bindings empty. For `used`, provide the actual manifest file record plus one entry per submitted guide asset: `asset` (manifest relative path), `sha256`, `input_slot`, `binding_evidence`. These are checked against the graph, manifest and files, but are not authenticated provider receipts. Old records with no guide remain compatible. Keep missing or unverified conditions exploratory. Do not interpret an unused guide as control of a model.
