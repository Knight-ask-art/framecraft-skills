# V2.1 complete evidence gate

Use the default `local_gate.py init` and `consider` commands for new decisions. They recompute the whole-shot and regional receipts from the exact candidate, then apply the existing immutable-source, historical-best, mask and eight-dimension comparisons. A claimed `status: pass` in an unrelated JSON file is insufficient. These checks validate evidence identity and explicit reviewer decisions; they do not judge image quality automatically.

## Keep the two comparisons separate

| Case | Fixed original for every repair review | Actual repair input |
|---|---|---|
| Created from a brief | `state.initial`, the first reviewed retained image | `state.best` |
| Converted from an original | `state.source`, the immutable supplied original | `state.best` |

For first creation there is no earlier original, so omit `original_review` when initializing that case. Conversion initialization requires comparison with the supplied original. After initialization, every repair and independent replacement requires the fixed-original comparison, even when it happens to be the same file as the current best.

Keep the existing candidate-review eight dimensions for comparison with **best**: `scene_fidelity`, `camera_fidelity`, `geometry`, `occlusion`, `realism`, `line_utility`, `neutrality`, `detail_discipline`. All must be `same` or `better`, with at least one observable improvement. Any `worse` or `uncertain` rejects the candidate.

The additional **original** comparison covers the five physical-preservation dimensions: `scene_fidelity`, `camera_fidelity`, `geometry`, `occlusion`, `realism`. Require each to be `same` or `better`, without requiring an improvement over the original. Judge realism as credible scale, support, perspective, volume and occlusion. Do not compare the photograph's color or lighting to line-art whiteness. No score can compensate for a worse or uncertain original comparison.

## Prepare the operation and evidence

Keep the original create/convert case contract immutable. For a repair, copy its `case`, `scene`, `camera`, `aspect`, `landmarks`, `geometry`, `preserve`, `exclude` and `profile` unchanged into a new operation contract. Set `mode: repair`, set `source` to the actual current best with role `historical-best`, and add the bounded `repair_focus`. The gate rejects a different camera, scene or source. An independent replacement uses the original create/convert mode and the immutable original when present.

Create one evidence manifest. File paths are relative to the manifest, or absolute:

```json
{
  "schema": 1,
  "operation_contract": "repair-contract.json",
  "shot_review": "whole-shot-review.json",
  "surface_review": "native-regions.json",
  "original_review": "original-comparison.json"
}
```

Add `anchor_spec` only when using a real source-bound anchor audit. An included anchor audit must pass. The gate does not require fabricated geometry controls or an automatic detector map.

Use the existing whole-shot review fields documented in [shot contract](shot-contract.md), and add `inspection_complete: true` only after inspecting the actual full image, thumbnail and native details. All seven gates remain required: `deliverable`, `scene`, `occupancy`, `composition`, `geometry`, `finish`, `utility`. For line art, the default verifier also requires the actual regional review specified by [regional finish review](rc6-release.md): three to twelve native-coordinate regions, exact image hash and dimensions, and concrete visual evidence. Any failed or uncertain region blocks promotion. The gate recalculates regional status from the individual verdicts; a top-level pass label cannot override them.

Write `original-comparison.json` with `schema: 1`, the current `case`, exact `original_sha256`, exact `candidate_sha256`, `inspection_complete: true`, and `comparisons`. Each of the five original dimensions must contain `verdict` (`same`, `better`, `worse`, `uncertain`) and nonempty observable `evidence`. Missing comparisons, a substituted best hash, or a missing inspection blocks promotion. Record uncertainty honestly; do not fill in pass attestations to satisfy the schema.

The two reviews bind different identities:

| Field | Whole-shot review | Candidate comparison review |
|---|---|---|
| `contract_sha256` | Actual operation contract | Immutable original case contract |
| `source_sha256` for repair | Actual historical best attached to the editor | Immutable supplied original, or null for a created case |
| Candidate identity | `output_sha256` | `candidate_sha256` |
| Best identity | Repair source hash | `baseline_sha256` and `actual_base_sha256` |

Do not claim that the supplied original was attached to the repair engine merely because it was inspected during review. Actual repair conditioning concerns the best; original comparison is a separate visual task. Hashes prove file identity, not that a model consumed an input.

## Run the gate

For a new case, use a baseline-review JSON with the fields already documented in [local repair](rc2-local-repair.md), plus the complete evidence manifest:

```bash
python scripts/local_gate.py --workspace PROJECT init --case CASE --contract create-or-convert.json --baseline baseline.png --review baseline-review.json --evidence baseline-evidence.json
```

For each actual repair candidate:

```bash
python scripts/local_gate.py --workspace PROJECT consider --case CASE --candidate candidate.png --review candidate-review.json --base actual-best.png --mask permission.png --evidence repair-evidence.json
```

Add `--protect protected-structure.png` and the exact `protect_sha256` for a protected patch or stroke edit. Keep the existing requirement for `repair_route: registered-patch` when applicable. A protected pixel change, mask-external change, wrong base, or no actual change still rejects the candidate.

A separate single-run check is available, but cannot authorize a repair promotion:

```bash
python scripts/shot_contract.py verify repair-contract.json candidate.png whole-shot-review.json --surface-review native-regions.json
```

The verifier reports `promotion_authorized: false`; the case gate combines all required evidence. Invalid, failed or unverified verification results and rejected gate decisions exit with code 2. A `provisional` receipt remains provisional. A promoted provisional best is not a final pass, and a passed best cannot be demoted to provisional.

## Rejection and history

Keep schema-3 history and images intact. New decisions store the recomputed receipts and original comparisons beside the existing event. Candidate bytes are rechecked after review and before snapshotting so changed files cannot inherit another file's review. The original, initial and best snapshots remain separately bound.

An explicit rejection records both file SHA-256 and dimension-bound decoded RGB SHA-256. Re-encoding PNG metadata does not make the rejected pixels eligible. A failed first baseline is recorded in `initial-rejections.json`, without creating an approved best; retrying that rejected image with revised pass declarations cannot initialize the case. A later valid, different baseline retains those rejected identities in its history. Retain the incumbent after every rejection and start any next repair from it. Do not change the case ID to discard a rejection record.

If an editor returns exactly the best's decoded pixels, record `decision: unchanged`. There is no new image to promote or visually accept. Keep the best and do not add its identity to the rejected-image set; this also applies to metadata-only re-encoding. A visual veto on a changed candidate is recorded before unrelated malformed mask evidence can interrupt processing.

Old schema-3 states remain readable without rewriting their history. The Python-only `legacy=True` switch preserves archived RC logic tests; it is not a V2.1 authorization route, is unavailable in the default CLI, and cannot update a case initialized under V2.1. The older five-dimension `regression_guard.py` CLI remains historical compatibility code. Do not use it for new repair decisions.

No file hash detects a perceptually similar redraw with changed pixels. No receipt can prove that a reviewer actually inspected a feature or that their judgment was correct. Continue the required whole-image and native-scale visual comparisons; code-test success is evidence about the decision machinery only.
