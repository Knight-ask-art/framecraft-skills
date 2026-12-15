# Native request contract | v0.2.1

## Scope and control limits

This is a deterministic local record/compile/check layer, not a native image API adapter. It cannot clear hidden context, set hidden parameters, force a particular backend, access the final provider prompt, or automatically invoke a new chat. Use only the actual authorized native creation tool. If it cannot be used in this turn, produce an image-only handoff, not a substituted image or a report rendered as art.

## Contract lifecycle

| Stage | Required decision |
|---|---|
| 1. Resolve | Determine whether the requested artifact is an image, an edit, prompt text, visual review, or Skill development. Do not confuse a project report with the test image. |
| 2. Freeze | Record the user's request, task, criteria, clauses, explicit sources and allowed context/budget. Preserve text, source bytes and criterion IDs. |
| 3. Compile | Choose one intended architecture; output a task-only visual prompt and separate internal source manifest. Keep study metadata separate. |
| 4. Preflight | Check authorization, source delivery, exposed native route and context requirement. Block unavailable controls needed for the declared study. If a different model is explicitly identified, do not call it. |
| 5. Request | Send only visual content and required reference bindings via actual supported interface. Do not include internal JSON, benchmark labels, release metrics, code, filenames or previous project discussion as image instructions. |
| 6. Postflight | Inspect returned artifact's scope before detailed QA. Distinguish wrong task, on-task but defective image, unknown scope, no output and missing source. |
| 7. Accept | Inspect actual image and compare frozen conditions; record pass/fail/unknown and evidence. Source-dependent tasks need verified delivered reference or visibly grounded source binding; the strict script holds when delivery cannot be attested. |
| 8. Recover | Stop the mixed-context run on off-task output. Preserve and quarantine. Only if user authorizes a new image-focused turn, retry there with the same frozen visual goal; do not send the quarantine image. For on-task defects, repair from the original/accepted base. |

A fresh visible conversation is not verified provider-level isolation. Keep `visible_context` and `isolation_verified` separate. A verified claim requires an actual exposed source; the script checks the declaration, not the upstream authenticity. The observed failure in this release is a project infographic returned for a simple three-shape request. Root cause unknown. It does not identify an ineffective prompt or a Sunburst backend defect.

## Minimal intermediate intent JSON

Read `v021-intent-fixtures.json` for full draft examples. Fields:

- `id`: task ID (never part of visual prompt). `task`: create/reference_create/edit/repair. `purpose`: ordinary/exploratory/research. `original_request`: unchanged intent snapshot, not automatically rendered into the prompt.
- `criteria`: `check_record.py` criteria list. Hard/material/optional and protected status stay explicit.
- `clauses`: ordered objects containing `id`, `kind` (scene/entity/relation/view/text/change/keep/exclude), `entity` (string or null), `text` (literal task clause), `criteria_ids` (explicit linkage), `observable` (a reviewed candidate visual expression or null). Include all required constraints in at least one clause. A linkage does not prove semantic correctness: independently compare clauses with original request and criteria. Do not invent features or replace named objects with visually similar ones.
- `sources`: ordered `{id,path,sha256,role}` records. One `base` for edit/repair; reference creation needs explicit source(s). Pure create must not inherit historical images. One binding may serve multiple user-authorized roles described in clauses. `path` is relative to workspace; hashes verify stored bytes, not actual upstream delivery. Never use quarantined artifacts as sources.
- `context_requirement`: any / fresh_visible / verified_isolation. Ordinary creation can use existing context if appropriate; after scope mismatch require fresh handoff rather than another mixed-context call. Research demanding strict isolation must block if not exposed.
- `max_attempts`: integer 1 or 2, counting the allowed requests for this task. Do not reset retry budget by minting new contract IDs; carry forward prior failed attempts. Research fixtures default to 1; every planned replicate requires its own explicit authorization and log.
- `authorized`: explicit authorization for actual generation. Draft fixtures are false. `route`: native-chatgpt. Prompt-only and evaluation-only tasks use the prior workflow and must not call this execution route.

The contract digest is SHA-256 of canonical UTF-8 JSON (sorted keys, compact separators, no ASCII conversion); a prompt digest hashes its canonical JSON string, not its raw bytes. Packet regeneration must match exactly. These checks detect accidental changes, not adversarial alteration of all local files. Keep parent snapshots separately.

## Preflight context

`visible_context`: fresh_visible/mixed/unknown. `isolation_verified`: boolean, `isolation_evidence`: exact exposed evidence or null. `source_delivery_supported` and `native_available`: booleans based on actual available tool. Do not claim source binding or final prompt is supported because a desired capability is documented for a different interface. A `ready_to_request` decision is not proof that a generation happened or will use the intended prompt.

## Attempt record

An attempt object has `id`, `intent_sha256`, `prompt_sha256`, `status` (returned/error/unavailable/not_sent), the preflight `context`, `actual_prompt` (exact exposed prompt or null), `actual_sources` (exact exposed ordered source manifest or null), `model_id` and `model_evidence` (both present only if exposed, otherwise null), `scope` (on_task/route_mismatch/unknown), `output` (`{path,sha256}` or null), `qa` (old record format or null), `reason` (failure/unknown evidence or null). `qa` must match frozen criterion list, case, sample and edit/base. Off-task and unknown scope never get on-task scores. For ordinary source-based tasks, if actual delivery cannot be recorded, use visual inspection and an explicit caveat; the strict record gate will hold until source binding is attested. Distinguish an actual exposed mismatched source from unavailable metadata. Keep all attempts in order. The script does not independently inspect pixels, trust rendered text, or authenticate model declarations. A declared model name without evidence is invalid.

For a new prompt after a defect, create a linked, separately frozen child contract and keep original criterion/source lineage and remaining budget in the research log. `audit` only reconciles repeat attempts with an identical packet, not a full multi-contract lineage graph. Do not use a rejected output as the new base. Retry after an off-task result is always a separate user-authorized image-focused context, not an automatic resubmission. If no additional attempt remains, stop. A non-return, missing source or explicit other-model identity must not be counted as success. A visually acceptable on-task return can be ordinary task fulfillment while research provenance remains unverified. The execution checker deliberately never certifies comparison eligibility; use the separate study gate.

## Commands (optional local record tooling)

```bash
python scripts/execution_contract.py compile path/to/intent.json --arch A
python scripts/execution_contract.py preflight path/to/intent.json --arch A --context path/to/context.json
python scripts/execution_contract.py audit path/to/intent.json --arch A --attempts path/to/attempts.json
python scripts/check_v021.py
```

Extract one intent object from the draft fixture file before running the first command. No command calls image generation. If filesystem or code is unavailable, use the same manual decisions and do not fabricate a script result. For direct handoff use `v021-image-only-handoff.md`. Copy only the visual prompt block into a clean user-visible native image chat. Do not copy study/report context or the case headings. The project cannot create or verify such a conversation autonomously.
