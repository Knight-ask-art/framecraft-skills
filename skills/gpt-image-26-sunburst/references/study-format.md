# Future controlled-study manifest format

This is a schema description, not a fabricated experiment. The release contains no valid controlled study. `check_trial.py` accepts a JSON study with these fields:

- `study_id`, `rule_id`, `intervention`, `preregistered_at`: nonempty strings. The investigator records the freeze time before generation.
- `planned_case`: exact frozen benchmark definition (including `id`, `criteria`, `criteria_sha256`, `required_sources`); use a new case ID for a variant. `target_criteria`: list of targeted criterion IDs from that definition.
- `arm_prompts`: object with distinct `A` and `B` exact planned final prompts. Use a single intervention; no silent changes to outcome.
- `planned_per_arm`: positive integer. Use 5 for first screening only if appropriate.
- `frozen_inputs`: list of `{path, sha256, role}` for actual source/reference files, under the skill workspace. Empty for pure generation. Do not use a placeholder as a source. `frozen_settings`: settings object, empty only if unknown. `fixed_baseline_id`: fixed source identifier for edit trials; `requires_edit`: boolean when required.
- `preregistered`, `blind_review`, `randomized_order`, `settings_auditable`, `all_attempts_recorded`: booleans, true only if actually supported and documented.
- `samples`: list of samples. Each has `arm` (A/B), `path`, `sha256`, `record` (the QA record in record-format.md), `verdict`, `output_scope` (on_task/route_mismatch/unknown), `actual_prompt` (string or null), `prompt_auditable`, `settings`, `input_sources` (same role/hash/path list as frozen inputs), `context_id`, `context_isolated`, `route_verified`, `model_identity_source` (specific evidence or null).
- `attempt_log`: list of `{attempt_id, arm, status, sample_id, reason}`. A returned attempt has `status: returned` and exactly one matching sample ID; no-output/blocked/error entries have null sample ID and nonempty reason. Keep all failed and interrupted attempts. Off-task outputs and interrupted studies cannot become successful controlled trials by omission. The checker reconciles declared attempts to sample records but cannot independently confirm that all attempts were logged, chronology, or provider claims. For a new source-based case freeze visible comparison criteria as well as bytes.

Paths are relative to the skill workspace. The checker must find the actual files, confirm hashes and verify criteria/observations. It rejects duplicate output hashes/IDs and mismatched contracts. A model label and claimed provenance are attestations, not independently validated. No result from this script alone can promote a rule.

Example commands (paths illustrative, not included experiments):

```bash
python scripts/check_trial.py my-study.json
python scripts/check_lab.py
```

An ineligible study may still yield useful observations. Preserve the blockers, arm denominators, and every outcome; do not call the study controlled. Unknown model identity precludes a Sunburst-specific claim. Keep artifact text separate from actual result records.
