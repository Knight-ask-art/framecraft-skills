# Historical-best anti-regression guard (V1.5)

The guard is mandatory for each comparable iterative environment case. The historical best is per shot contract, not a universal image. Never use the retired character-market baseline for new environment work. Preserve the original source and a locked written brief alongside the incumbent.

## Visual procedure (fail closed)

1. Inspect the actual candidate, actual incumbent and original source/brief. Compare at thumbnail, full frame and matched native-scale regions. Verify scope (unoccupied environment), current shot identity, aspect, camera and required landmarks. For repairs, confirm the verified best was actually attached; for conversion, verify the original source. If actual source use is unverified, do not claim a matched run.
2. Compare five protected dimensions: overall realism (physical/stylistic credibility), fidelity, geometry/occlusion, line utility, neutrality. Use better/same/worse/uncertain, with location-specific evidence. Any worse or uncertain dimension vetoes promotion. Overall realism cannot be traded for local improvements or detail count. Do not mistake stylistic fidelity for photorealism.
3. Require completed inspection, correct environment scope, valid matched run, no absolute hard failure, no deterioration, and at least one demonstrated improvement. Reject equal quality as a new baseline. A passed incumbent cannot be replaced by a provisional candidate. A first viable environment may be provisional even with minor defects, but failed/unknown scope cannot establish a baseline.
4. On rejection, keep the incumbent and restart from it. Do not use rejected pixels as the next repair base, conditioning image, upscale source or region transplant. If no source/best is accessible, stop promotion. Do not relabel a rejected candidate as accepted. Record all attempts. In a new unrelated case, establish a separate baseline rather than importing an existing one.

## Local enforcement

Use Python 3 and `scripts/regression_guard.py` in a writable project workspace outside the installed skill. The helper verifies hashes, persists approved snapshots and an atomic decision journal, and enforces explicit reviewed decisions. It cannot judge visuals or prove an external engine attached an image. The reviewer must truthfully attest scope and conditioning. Save/restore the workspace for cross-chat continuity. Older V1.4 state is not a V1.5 environment case; create a new correctly scoped case without deleting old records.

```bash
python scripts/regression_guard.py --workspace ./lineart-project init --case canal --image ./first.png --status provisional --scope-status pass --inspection-complete --brief "Locked unoccupied canal town, 3:2; left veranda; bridge; right bank houses; no reflections"
python scripts/regression_guard.py --workspace ./lineart-project status --case canal
python scripts/regression_guard.py --workspace ./lineart-project consider --case canal --image ./candidate.png --base-image ./lineart-project/canal/approved/ACTUAL_HASH.png --review ./review.json
```

Use the actual `best_path` returned by status for repairs. `sha256 --image FILE` returns the actual file hash. For an independent same-contract generation use `mode: independent`, omit `--base-image`, and do not claim it was a source-based repair. An independent candidate is not valid if the case requires exact conditioning that was not done. For a repair set `mode: repair`, supply `--base-image`, the actual input hash, and honest `conditioned_on_best` attestation. A wrong or missing base, unverified scope, or missing conditioning vetoes promotion.

Example review (replace hashes/evidence; never use placeholders as an actual review):

```json
{
  "case": "canal",
  "baseline_sha256": "ACTUAL_BEST_HASH",
  "candidate_sha256": "ACTUAL_CANDIDATE_HASH",
  "mode": "repair",
  "edit_base_sha256": "ACTUAL_EDIT_BASE_HASH",
  "conditioned_on_best": true,
  "scope_status": "pass",
  "matched_run": true,
  "inspection_complete": true,
  "absolute_status": "provisional",
  "comparisons": {
    "realism": {"verdict": "same", "evidence": "Bridge arch and deck/support relationships remain credible."},
    "fidelity": {"verdict": "same", "evidence": "Same shot, aspect, veranda, bridge and bank layout."},
    "geometry": {"verdict": "same", "evidence": "Matched stair, roof and abutment geometry."},
    "line_utility": {"verdict": "better", "evidence": "Removed doubled grain near the left post without erasing its seam."},
    "neutrality": {"verdict": "same", "evidence": "No added tone, shadow or reflection marks."}
  },
  "summary": "Localized cleanup with no visual regression; minor baseline defects remain."
}
```

For invalid outputs, set `matched_run` false and `absolute_status` fail or unverified. For missing pixels set `inspection_complete` false; for unknown occupancy use `scope_status: uncertain`; for occupants use `fail`. Never invent comparisons. If a comparison is not possible, use `uncertain`. The script records rejection reasons, never copies rejected outputs into the approved store, blocks reuse of rejected hashes, rejects stale reviews, and checks actual incumbent integrity before any decision. A file hash is a lineage/integrity check, not a quality metric. If the script cannot run, implement the same written ledger and actual-reference comparison; if that cannot be done, stop promotion.
