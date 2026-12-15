# Environment absolute quality gate and regression cases

## Review order: scope and structure before aesthetic finish

Use the actual output, current shot contract, and source (if applicable). If pixels cannot be inspected, mark unverified. Do not give invented numerical artistry scores. Report specific visible evidence and locations.

| Gate | Required observation | Failure examples |
|---|---|---|
| G0 Scope and identity | One standalone scene image (not a report or collage), exactly the requested environment; no occupants, added figures, unrelated architecture or scene | Person silhouettes, mannequin, incorrect scene, inherited palace in a workshop |
| G1 Shot fidelity | Correct shot, aspect, camera family, scale, protected landmarks and actual conditioning for edits | New viewpoint, missing bridge, crop change, text-only recreation |
| G2 Physical credibility | Spatially coherent large forms, consistent perspective, reliable occlusion, plausible support, contact and dimensions | Floating furniture, disconnected steps, inconsistent bridge or floor plane |
| G3 Line semantics | Physical boundaries and useful material divisions; no ambiguous duplicate/hidden edges or extensive false edges | Reflections, cast-shadow contours, noisy traces, duplicated outlines |
| G4 Line organization | Readable composition at thumbnail; selective silhouettes, structural strokes and details; usable native-scale detail | Coloring-book perimeter emphasis, uniform density, excessive grain, missing essential joints |
| G5 Lighting neutrality | Neutral black-on-white, no lighting-dependent marks or large dark masses, no color/gray wash; antialiasing allowed | Tonal hatch, dark water reflections, gray sky, baked AO, paper texture |
| G6 Production handoff | Sufficient visible geometry and legible material boundaries for later coloring/relighting; no required information sacrificed | Muddy, under-specified or over-traced forms; unexplained occlusion reconstruction |

Pass only when all applicable gates pass with evidence. G0/G1 failure invalidates a matched experiment; major structural or tonal failures reject the candidate. An appropriate scene with unresolved, nonfatal defects may be the provisional best, but cannot be labeled a passed sample. If any requirement is unknown, do not claim final validation. A successful actual second-pass render is a separate test, not implied by G6 visual inspection.

## Three-scale inspection

1. Thumbnail: shot and landmarks, occupancy, perspective flow, depth, focal balance and broad open areas.
2. Full frame: verify actual aspect, source/brief, horizon and vanishing families, scale anchors, support and overlap, camera and object placement. Inspect the entire frame including distant silhouettes.
3. Native resolution: inspect at least three scene-specific locations (e.g. bridge springing, stair landing, beam joint; or pipe junction, railing, furniture contact). Inspect endpoints, seams, doubled strokes, texture, lighting remnants and distant simplification. Compare identical regions for a repair. Do not rely on a thumbnail alone.

When available, run `scripts/raster_diagnostics.py` as a secondary diagnostic; exact dimensions, neutrality and dark-area indicators can help find issues. They do not assess scene identity, human presence, geometry, line meaning, or quality. Treat metric flags as prompts to inspect, not automatic artistic scores or pass claims.

## Anti-regression

In addition to the absolute gate, apply [the guard procedure](regression-guard.md). Assess the five protected dimensions against the actual historical best: realism, fidelity, geometry, line utility, neutrality. Overall realism regression is an unconditional veto. Any worse/uncertain protected dimension, failed scope, wrong repair base, missing reference conditioning, failed gate, or no improvement means no promotion. Never use the rejected result as the repair base. Keep separate per-scene cases and keep the original source protected.

## Test suite (planned unless explicitly recorded as executed)

Use these examples as case definitions; do not include them in unrelated prompts. Fix the brief before running any candidates. Do not rank outputs from different cases.

| ID | Test | Critical invariants |
|---|---|---|
| ENV-01 | Unoccupied Jiangnan canal town | 3:2; left bank tea-shop veranda/stone steps; single arch bridge; right-bank white-walled tiled houses; distant roofs/ridge; no figures or reflections |
| ENV-02 | Unoccupied mechanical workshop | 3:2; interior door viewpoint, steel posts, stair/mezzanine, machine bench, attached piping, no outdoor or historic town geometry |
| ENV-03 | Modern urban street | Rectilinear camera, consistent curb/building/road modules, no people; no lighting-dependent glass reflections |
| ENV-04 | Natural rocky coast | Shoreline, cliff layers, coherent rock and water geometry; no buildings or people unless specified; no tonal water markings |
| ENV-05 | Complex residential interior | Room shell, floor/ceiling, stairs, furniture, consistent camera; no occupants |
| ENV-06 | Supplied photograph -> line art | Actual source attachment; exact crop and landmarks; retain geometry, remove shadow/reflection/noise; unoccupied output as requested |
| ENV-07 | Existing line art repair | Actual historical-best attachment; localized defect and fixed passed regions; strict anti-regression |
| ENV-08 | Coloring/relighting | Accepted line art as input; preserve shot/geometry; actual output inspected, no new figures or drift |

Record date, tool, inputs/hashes, exact brief, architecture, actual output dimensions, gate observations, decision and known limits. Multiple independent shots across environments are required before claiming generality. Use repeated same-brief trials with known fixed settings before declaring one architecture superior. A sample is not a universal benchmark. See [experiment-log.md](experiment-log.md) for what was actually attempted in V1.5.

## V1.6 evidence receipt

Use the current mode-specific shot contract and the actual image output. Verify the hash-bound receipt using [shot-contract.md](shot-contract.md) where available. A mismatched aspect, scene, occupancy or composition, or unconfirmed reference input, invalidates the run. Review conversion source fidelity, targeted repair preservation and relight output separately. Do not promote a rendered output as line art. Preserve the historical-best anti-regression guard and distinguish actual generation tests from synthetic code tests.

## RC2 precedence
Use the eight-dimensional schema-3 local gate described in rc2-local-repair.md rather than the legacy five-dimensional promotion procedure. The seven receipt gates include a standalone-deliverable check. Current results and authoritative case states are in rc2-release.md and assets/rc2/case-workspace/.

## RC6 regional finish gate

Use [RC6](rc6-release.md) to bind reviewed native-coordinate crops and their explicit finish verdicts to the actual output hash. A failed or uncertain region blocks final acceptance even if the global image looks good. Check scene match first; never compare an invalid scene as a valid A/B sample. All existing anti-regression and separate relighting requirements remain.
