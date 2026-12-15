# Receiver local record formats (not wire extensions)

Use the exact immutable protocol `handoff.json` and the upstream record schema for capability, compile, execution, and visual receipts. The local adapter is `scripts/sunburst_handoff.py`. Coordinator authors all local inputs from actual facts, with the original user request and observed evidence; do not make users populate forms. All JSON uses the RC2 integer-only digest profile. Examples below are schemas-in-prose / illustrative values only, never evidence. For an executable synthetic prepare-only example see `assets/handoff-v2/receiver-examples/README.md`.

## Host intent

Exact keys: `task_id`, `operation`, `medium` (must match packet), `original_request` (real frozen user/primary request), `criteria` (array, at least one), `declared_changes` (unique protocol dimensions). Each criterion has `id`, `requirement`, `importance` (`hard`, `material`, `optional`), `protected` (boolean). Edits need at least one protected criterion and changes within allowed scope. This captures original non-optical user goals as well as critical optical goals if appropriate. The original request is audit-only; approved host context in the packet must carry its semantics. If essential context is missing, re-export rather than appending an unreviewed second prompt.

## Interface observation

Exact keys: `interface` (`native-chatgpt`), `interface_evidence`, `model_id` (null if not exposed, otherwise exactly `gpt-image-2.6-sunburst`), `model_version` (null when unknown), `model_evidence` (null when model unknown; nonempty real provenance when known), `capabilities`, `capability_evidence`, `trace` (`full`, `partial`, `unverifiable`), `trace_evidence` (null only for unverifiable). `capabilities` contains all nine upstream names: `text`, `image_reference`, `edit_source`, `multiple_references`, `mask`, `regional_guidance`, `reference_roles_native`, `exact_color_values`, `exact_locality`. Each value is true, false or `"unknown"`. `capability_evidence` has exactly one nonempty real evidence string for each boolean capability, none for unknown. Do not borrow actual-interface facts from API documentation or synthetic fixtures. A claimed `true` is a declaration; actual method mapping can still be unsupported. Explicitly different model -> stop.

## Asset map and baseline permission

`asset-map.json` is a mapping from exact reference ID to local still-image path. Relative paths resolve against the asset map's directory. Hash the actual bytes; verify image readability. A locator, URL or file name is not authorization or identity proof. Do not fetch locators. Omitted required assets block; never attach a comparison baseline automatically. `--baseline-reauthorization` is optional local JSON with exactly `handoff_id` and `reference_approvals` (map from colliding reference IDs to recorded user approval for their explicit new input roles). Empty approvals by default. Use only when the actual packet already authorizes the new input role and a real explicit user approval exists. No role changes outside the packet.

## Prepare output

A new directory contains verbatim input `handoff.json`, `host-intent.json`, `interface-observation.json`, plus sealed upstream `capability.json`, pending upstream `compile.json`, exact `compiled.txt`, sealed local `plan.json` and `semantic-review-template.json`. The manifest binds the draft compile ID, host/observation digests, intended text hash, explicit local paths, ordered distinct image bytes with all associated reference IDs, blockers, warnings and baseline permissions. `plan_id` uses the same digest helper but is not a protocol field. Copying the plan to another machine may require preparing a new local plan with actual local paths. Do not reseal historical receipts after editing.

## Semantic review input

Exact keys: `plan_id`, `draft_compile_id`, `reviewer`, `obligations`, `references`, `host_criteria`, `note`. Use the exact generated template, save the authored review separately; each array has a row for every matching ID with `id`, `status` (`pass`, `fail`, `unknown`), `evidence` (actual specific semantic review observation). No duplicate/extra IDs or placeholder evidence. Reviewer ID must differ from compiler and optical owner. `pass` for an explicitly omitted preferred clause/reference means reviewer accepts that stated limitation; not a native or visual success. Reviewer checks all host criteria, including content, exact wording, scope and medium; a digest does not prove semantics. Any fail rejects; unknown holds; a blocked draft cannot become compiled merely by accepting a review. The `review` command emits a new wire compile record with new `record_id`, linking the separate review digest in its note. Do not overwrite draft.

## Preflight context

Author after real independent semantic acceptance, using the resulting compile ID:

```json
{
  "plan_id": "<actual plan_id>",
  "compile_id": "<actual reviewed compile record_id>",
  "user_authorized": false,
  "authorization_evidence": null,
  "native_available": false,
  "visible_context": "unknown",
  "context_id": "<actual visible context identity>",
  "reference_delivery_supported": false,
  "allow_unknown_backend": false,
  "attempts_used": 0,
  "attempt_limit": 2,
  "previous_fault": "none",
  "previous_context_id": null,
  "baseline_path": null
}
```

These conservative defaults do **not** authorize execution. Fill only from actual facts. `visible_context`: `fresh_visible`, `image_focused`, `mixed`, `unknown`; research after off-task must be a new fresh visible context. `previous_fault`: `none`, `off_task`, `visual_defect`, `tool_failure`, `unknown`. Preserve total budget 1–2 across new plans/contexts; when attempts_used>0 record the previous fault and context. Do not reset to zero. Prior off-task requires a different fresh context; prior tool/unknown fault requires resolution. `baseline_path` must match sealed comparison when designated; never attach it automatically. The gate has `gate_id` and `state`; `ready_to_request` does not prove native call, authorization authenticity, or provider authentication.

## Execution observation

Use the actual frozen gate and real returned/failed/submission facts. Exact keys:

```json
{
  "gate_id": "<actual gate_id>",
  "status": "not_submitted",
  "request_trace": "unverifiable",
  "submitted_text_path": null,
  "submitted_references": [],
  "request_evidence": null,
  "output_path": null,
  "scope_alignment": "not_applicable",
  "scope_evidence": "No generation performed.",
  "note": "No actual submitted input or result asserted.",
  "actual_interface": null,
  "actual_model_id": null,
  "actual_model_version": null,
  "actual_model_evidence": null
}
```

`status`: `returned`, `failed`, `not_submitted`. A returned image requires actual readable still-image bytes at `output_path` and scope `on_task`, `off_task` or `unknown` based on actual inspection; otherwise `not_applicable` and no output. Submitted/failed require real user authorization and prior ready gate, `actual_interface` = native-chatgpt, actual model fields matching offer (null/unknown if not exposed). If actual route/model differs, retain real observation as separate incident; don't invent or retroactively change the offer. `submitted_text_path` points only to independently observed actual text bytes, not the prepared prompt copied as proof. Each submitted reference row is `id`, `role`, `asset_id` from actual observable delivery evidence. Unverifiable trace asserts neither text nor reference inputs; partial trace needs real evidence and only facts known; full trace needs independently observed exact text bytes and all matching submitted bindings. A full trace declaration is not authenticated provider evidence. Local `execution-audit.json` flags off-task quarantine, known text mismatch and unconfirmed planned references; these cannot pass ordinary visual candidate checks. Keep the original attempt's files immutable. A new attempt must have its own records and remaining budget.

## Optical visual receipt and host review

Use upstream `light-color-handoff-record/2.0` visual receipt, sealed with `record_id` using `handoff_contract.seal` only after actual review. Bind the actual `execution_id`, `output_asset_id`, compiler and handoff; evaluate every optical relation ID and every `lock:<dimension>` with `pass`, `partial`, `fail`, `not_assessable` and actual localized evidence. Independent visual reviewer must not be the compiler or optical owner. Use baseline `asset_id` and `comparison` (`better`, `equal`, `worse`, `not_assessable`) with actual comparison evidence if designated; verify local baseline bytes. For edits lacking a separately sealed comparison, the actual bound source is the preservation baseline. No arbitrary comparison target. `user_acceptance` is actual explicit user approval/rejection or `not_recorded`, not inferred from a generation request.

Local `host-visual-review.json` exact keys: `host_digest` (from plan), `output_asset_id`, `reviewer`, `observations` (one per observed host criterion: `id`, `status` = pass/fail/unknown, `evidence` = actual localized observation), `note`, `user_acceptance_evidence` (nonempty actual user response for accepted/rejected, null for not_recorded). Missing hard observations hold; hard/protected failure rejects; no unrecorded tradeoff. The visual command separately checks host QA and optical receipt; no weighted average. A declared `ordinary_review_candidate` requires actual output bytes, all required optical/lock passes, host accept, verified non-regression if baseline, and explicit user acceptance evidence. It is still only a declaration gate; the coordinator must independently verify actual inspection and receipts. `strict_protocol_review_candidate` additionally requires upstream full trace eligibility. `model_specific_evidence_eligible` and `automatic_promotion` remain false. Do not write accepted best automatically.
