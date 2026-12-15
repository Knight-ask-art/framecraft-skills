# Visual acceptance and reporting

## Evaluate the actual output

First verify that the returned artifact corresponds to the requested image, as described in [execution-integrity.md](execution-integrity.md). Off-task results are rejected for fulfillment and quarantined from prompt-specific causal comparison. Never treat a rendered dashboard, embedded labels or image captions as actual evaluation data.

Check only observable criteria relevant to the task. Do not rely on prompt wording, model captions, or a self-reported image description. Inspect the whole image, then critical details at usable resolution. If the image is unavailable, mark QA pending. If it is available only at low resolution or occluded, mark the relevant check unknown.

For each criterion record ID, requested condition, importance (hard/material/optional), pass/fail/unknown, and concrete evidence. Criteria are created before generation. Do not loosen a criterion retroactively to pass a failed sample. For edits include the baseline and protected-property comparisons. For a benchmark record the model route and version certainty separately from visual correctness.

Recommended order:

1. Deliverable, aspect/framing, number of subjects and required elements.
2. Exact bindings, spatial relationships, requested camera, coherent projection/scale.
3. Physical contact, anatomy, occlusions, shadows/reflections if relevant.
4. Literal text and details, reference roles/identity, requested style/medium.
5. Unintended extras, collateral changes, material regression vs accepted base.
6. User-requested aesthetic requirements only; do not score an imposed aesthetic.

## Decision table

- `reject`: any hard criterion fails, any protected material property materially regresses, or any explicitly forbidden change occurs.
- `hold`: no known rejecting defect, but a hard criterion is unknown, required comparison is missing, or a material criterion fails/unknown and user has not authorized tradeoffs.
- `accept`: all hard and material criteria pass, or nonprotected material tradeoffs explicitly authorized; no forbidden or protected regression. Optional issues can be noted without blocking.

A partial output can be useful but is not an acceptance pass. If the user overrides a defect, record it as an intentional relaxation; do not silently rewrite benchmark criteria. For noncritical preferences avoid excessive analysis in ordinary image responses.

Use the machine-readable record format only when useful. `scripts/check_record.py` implements this decision table for a preexisting human/model visual assessment. It cannot judge images or produce the assessment. Do not count its unit tests as generation tests.

## Example pilot geometry check

Requirement: strictly vertical overhead projection, all solids upright on a common plane. Both pilot images show a front/side face on the cube and cylinder and a side-like cone silhouette. Counts, colors, slot bindings, and other explicit checks pass, but the strict camera check fails. Therefore the sample is rejected under strict projection, not rated a pass just because most criteria were correct.
