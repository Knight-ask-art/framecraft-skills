# V2.0 RC2 shot contract and evidence receipt

Use a new per-shot JSON contract, never a whole conversation or the benchmark library, as the image prompt source. Start from current user intent or the inspected current source. The compiler isolates explicit fields; it cannot erase a conversational engine's implicit image history. Never claim it solves engine-side contamination. If a new shot is contaminated, reject it; use an actually independent request only if supported. After two conditioning failures for the same case, stop the current route instead of recycling outputs. Use another available supported engine only if authorized and verify the actual source transfer.

## Contract fields

- `case`: stable lowercase per-shot ID; do not reuse another shot's baseline.
- `mode`: `create`, `convert`, `repair`, or `relight`.
- `scene`, `camera`: current environment and shot only; no historical style examples.
- `aspect`: requested width:height as two positive integers.
- `landmarks`: one to eight meaningful spatial anchors in shot order.
- `geometry`: one to eight explicit physical relationships.
- `preserve`, `exclude`: optional short lists of case-specific invariants and exclusions.
- `profile`: `structural` (default) or `design-detail`; line art only. Use design-detail for meaningful construction/ornament, not photometric texture.
- `source`: required for convert/repair/relight, forbidden for create. Provide actual local `path` (relative to contract file or absolute), `sha256`, and `role` (`original`, `historical-best`, `lineart` respectively). A hash validates file identity, not image engine conditioning. For repair, obtain the actual current best from the regression guard first. For a new case with reference input, keep the immutable original separately.
- `repair_focus`: required for repair only; specify one bounded defect and the protected surroundings.
- `look`: required for relight only; specify material, lighting, palette, grade and target finish. No line-art profile in this mode.

Example (a benchmark, not a default scene):

```json
{
  "case": "workshop-env02",
  "mode": "create",
  "scene": "Unoccupied mechanical workshop interior",
  "camera": "Eye-level rectilinear interior view from doorway",
  "aspect": [3, 2],
  "landmarks": ["Left workbench", "Central aisle", "Rear stair and mezzanine", "Right lathe"],
  "geometry": ["Stair reaches supported mezzanine", "Steel beams connect to anchored columns"],
  "profile": "structural",
  "exclude": ["Outdoor architecture"]
}
```

Compile and attach exact source if needed:

```bash
python scripts/shot_contract.py compile shot.json
python scripts/shot_contract.py verify shot.json actual-output.png review.json
```

Use Python 3 and Pillow for image verification. If unavailable, preserve equivalent manual records; do not skip image inspection. Pass only the compiled prompt and required real source/control inputs to the engine, not the JSON schema, historical sample, rubric, or old prompt. Adapt to the engine's actual documented interface. For independent creation use no reference, if the interface allows. A local compile does not invoke an image engine. The user's task is to obtain an image or prompt, not to fill a JSON form; infer fields and execute this internally when possible.

## Receipt review

After output, inspect actual pixels, compare with current contract and source, and record exact hashes. The `verify` command checks dimensions (within 0.5% relative ratio error), file identity, evidence coverage, and review decisions. `reference_status` is `verified` only if the actual input transfer was confirmed by the supported interface; do not infer it from a similar-looking output. Otherwise use `unverified`; for independent create use `not-applicable`. `gates` must cover `deliverable`, `scene`, `occupancy`, `composition`, `geometry`, `finish`, `utility`, each with `status` (`pass`, `provisional`, `fail`, `uncertain`) and concrete `evidence`. Review `case`, `mode`, `contract_sha256`, `output_sha256`, `source_sha256` (null for create), `reference_status`, `reference_evidence`, and `gates` must refer to exact files. Use real observations rather than copying synthetic test records.

`verify` produces `invalid` for non-standalone deliverable or mismatched scene/occupancy/composition/aspect or reference conditioning; `fail`, `unverified`, `provisional`, or `pass` otherwise, based on visual review. A valid output is not necessarily good. A pass is not proof of generality. A relight receipt describes only the downstream output and never replaces the line-art incumbent. For a repair, the separate historical-best guard still must approve comparative improvement. Never promote if the receipt is invalid, failed, or unverified. Even if the receipt says pass, any decline in realism vetoes promotion.

Keep source, contract, prompt, review, receipt, current best, and actual engine metadata in the project workspace. Do not bundle rejected images as approved bases. If only a prompt is requested, supply the prompt without pretending a generation or visual review occurred.

The deliverable gate is pass only for a single standalone scene image in the requested medium. A report poster, collage, UI, labels, comparison panels or approval badge in the generated pixels is an invalid output, not evidence of success. Do not pass evaluation/report instructions to the image generator.
