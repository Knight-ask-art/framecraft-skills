# V2.0 RC7 — preserve meaningful fine strokes

## Problem and change
RC6 exposed a recurring finish defect: dense marks can compete with form, but indiscriminate thinning or erasing can also destroy genuine geological fractures and plane changes. RC7 adds a conservative optional proposal-and-review route, not a new renderer. It does not relax scene specificity, no-occupants, no-baked-light, source binding, regional inspection or the eight-axis historical-best veto.

`isolated_stroke.py` proposes small dark connected components only inside explicitly reviewed native-coordinate rectangles, totaling at most 25% of the image. A second, lighter threshold follows each component's faint support. Reject proposals if that support joins another ink core, is too extensive, reaches outside the permission region, or approaches other detected support. The thresholds and size limits are recorded and are diagnostic settings, not universal aesthetic rules. A connected component is not necessarily a semantic stroke; the reviewer must determine whether it represents a physical fracture, contour, occlusion, seam or another necessary cue. Retain uncertain marks.

To apply a proposed deletion, bind the exact source and proposal SHA-256, select individual component IDs, provide an explicit `erase` decision and concrete semantic evidence for each, then write a new image and masks. The utility verifies the proposal by recomputation, protects non-selected support and its neighborhood, and checks exact outside-mask preservation. It does not automatically determine realism or protect an unrecognized line lighter than the configured support threshold. A full visual comparison remains compulsory. A retained mark, or a no-edit decision, is a valid outcome. Never use this route to redraw structures or clean an entire photograph. Do not treat rejected proposals, annotated overlays or historical assets as inputs for new unrelated scenes.

## Reproduce
From the skill root, with Python, Pillow, NumPy and OpenCV installed:

```bash
BASE=assets/rc2/case-workspace/coast-env04/approved/83b73ad4ddaaa446078df4f1bd13cd2fe42eb4994a368e26450404b343b8170b.png
python scripts/isolated_stroke.py propose --base "$BASE" --regions references/rc7/coast-regions.json --out /tmp/coast-proposals.json --overlay-dir /tmp/coast-review --threshold 205 --support-threshold 235 --max-area 180 --radius 2
```

The archived single-threshold manifest is evidence of the first exploratory implementation; it cannot be passed into the schema-2 apply route. Review the resulting proposal in context. For a genuinely approved deletion, create a JSON selection with `schema:1`, `proposal_sha256`, `base_sha256`, `selected:[{id:<candidate ID>,decision:"erase",evidence:"specific reason why this ink is not a structural cue"}]`, and optional `strength` between 0.25 and 1.0. Then run:

```bash
python scripts/isolated_stroke.py apply --base "$BASE" --proposal /tmp/coast-proposals.json --selection /tmp/approved-selection.json --out /tmp/candidate.png --mask /tmp/permission.png --protect /tmp/protection.png
```

There is deliberately no approved deletion selection for this actual historical coast: remaining proposals were not confidently redundant. For new work, compare the candidate to the incumbent/source at thumbnail, full and native scales, verify the regional finish receipt, then use `local_gate.py consider` with the exact base, candidate, review, permission mask and protection mask. No approval without a demonstrated improvement and no regression or uncertainty. Preserve the incumbent if evidence is incomplete.

## Actual results
- Existing historical natural-coast incumbent `coast-env04`, 1536x1024, exact SHA-256 above; it is not the rejected RC6 arch composition. Five review regions, same core threshold (205), component area limits and clearance settings.
- First exploratory single-threshold implementation: 30 proposed components. Context review exposed interrupted and faintly connected geological strokes.
- Revised two-threshold implementation: 3 proposed components (IDs 291, 1731, 1735). Faint support threshold 235, support extent bound 42 px, area bound 450 px. The 90% reduction is a proposal-count reduction on this one image, not a measured accuracy or image-quality gain; the revised implementation also limits support extent and area. The three remaining marks are close to or part of faint rock fracture/plane cues. Retain all; no actual image deletion and no promotion.
- Actual proposal overlays: `assets/rc7/stroke-review-comparison.png`. The labels are QA annotations and must not be supplied to a generator.
- 141 automated tests passed: 129 inherited plus 12 new tests. Tests cover faint bridges, protected strokes, exact outside-mask preservation, stale and tampered hashes, invalid scopes and refusal to overwrite. Successful pixel erasure was tested on a synthetic fixture, not promoted as an improved natural scene.
- No new generation was run in RC7. The alternate isolated model route could not establish an available free call; no paid request was submitted. Do not infer any improvement in generator stability, reference conditioning, photo conversion or relighting from this work.

Keep RC status: RC7 improves the conservative post-processing and diagnostic workflow, not the demonstrated visual ceiling. The next material visual acceptance task is a genuinely isolated and source-bound generator run on fresh unrelated shots, followed by native-scale region checks and separate two-light rerender validation. Do not repeat earlier native-route drift or add generic adjectives in lieu of real visual evidence.
