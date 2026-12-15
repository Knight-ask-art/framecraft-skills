# Architecture screening | v0.2.2

## What changed and what is blocked

Use the frozen draft plan `v022-screen-plan.json` for the next authorized screening session. The current mixed research chat again returned a project dashboard for SMK-01. Record X01 separately; stop that execution context and never treat rendered percentages, comparative thumbnails or release claims as evidence. The archive contains ten real native outputs across all releases, six on-task and four quarantined. No valid controlled comparison or model-specific rule was established. A new image-focused chat needs user action; local scripts cannot open one, set hidden context or call the native renderer.

Distinguish three evidence scopes:

- Diagnostic observation: returned image or error, possibly with unknown context/prompt/model. Can document user-visible failures, not causal model behavior.
- Visible-interface workflow screening: exact user-visible text, same native surface, fresh visible conversations, no uploaded references, recorded exposed settings, predeclared slots and blinded inspection. Hidden rewriting, routing, settings and backend may vary. Compare workflow behavior descriptively within a case; do not certify model-specific prompt effects or promote E-level rules on this basis alone.
- Strict controlled model study: actual final prompt, route, source binding, settings, model identity and isolation must meet the existing `check_trial.py` protocol. That tool remains unchanged. Even eligibility is not independent proof or promotion.

The second scope is useful even when backend instrumentation is unavailable; do not lower the strict model claim threshold to obtain it. A fresh visible chat is not proof of hidden isolation.

## Frozen design for six candidate architectures and a control

| Case | Active arms | Main contrasts | Important interpretation |
|---|---|---|---|
| T04 projection | A/B/C/D/E/F/L | L:D, C:F, A:L | Preserve 3D object identities; unknown if top projection alone cannot establish them. Camera criterion is separate from shape criteria. |
| T05 people/action | A/B/C/D/E/F/L | L:D, C:F, A:L | Supplemental frozen right-hand, both-hands and waist-frame checks; do not rewrite legacy criteria or require hidden fingers to be visible. |
| T02 exact text | A/B/E/L | A:L, A:B, A:E | F is byte-identical to B; D has no observable addition and is relabeled L; C has no entity grouping, so not evidence about binding. |

L is the multiline natural-language control: D with only the reviewed observable lines removed. C and F are similarly matched for T04/T05. A and L isolate the space-to-newline formatting difference for these exact cards. The observable contrasts necessarily add text and may add salience; cannot distinguish wording from length with this design. B, C and E can also reorder or repeat information and add headings: bundled exploratory transformations, not a single isolated causal factor. No arm is a proven default. The static audit verifies clauses and exact differences, not semantic equivalence or hidden prompt delivery. Review each prompt against the unchanged original request before execution; if substantive intent changes, stop and freeze a new plan before viewing outputs.

## Allocation and execution

- Six fresh-visible smoke attempts: 3 simple cases x 2 independent user-visible chats. Require every scope on-task, exact visible prompt, native route and consistent available settings. Stop and investigate if off-task or missing controls. This is a task-alignment gate, not a visual-quality pass or a reliability guarantee from six images.
- Six optional mixed-context diagnostic attempts are budgeted but deliberately not required or recommended after repeated mismatches. Do not automatically run them. Keep separate from screening.
- 36 screening attempts: 18 unique case/arm cells x 2 replicates. Each block includes all cells once in a fixed shuffled order. The local schedule seed is not an image seed. Maintain order and no replacing poor samples. Two replicates are only an initial screen, not a statistically robust ranking. If an execution failure blocks the batch, retain incomplete counts and stop. No image call is authorized by the plan itself.
- Reserve 48 replication and 24 holdout slots from v0.2.1, unallocated until valid screening and strategy freeze. No holdout prompts loaded into this screening plan. Maximum stays 120; if optional mixed checks are skipped, 114 or fewer; no spending requirement. The historical 300-image proposal is superseded, not additive.

## Operator and reviewer separation

1. Keep the plan and operator log away from the image-generation context and reviewer. Use one slot per new image-focused chat with only its visual prompt. Do not paste a report, score, case ID, filenames, or metadata into that chat. Send no archived images. Keep visible settings fixed across arms; record not exposed when absent. Preserve all attempts including tool errors and unreturned outputs. Explicitly authorize each request.
2. After actual return, save the unmodified PNG, hash and dimensions. Log actual visible text and source delivery, not the intended packet if it was not sent. Mark actual final prompt and model null if not exposed; do not infer them from a desired setting or product announcement. Mark scope separately. Quarantine off-task images and never use their depicted text as evidence. Do not rerun mixed context after an X01 fault.
3. Run the blind export with the actual operator log. It copies only on-task screening files under opaque blind IDs, with case goal and frozen criteria; keep the arm mapping private to the operator. Review rendered pixels only, not image metadata or original filenames. A filename mask does not prevent all inference from visual style. Do not claim blind review if reviewers saw the key.
4. Obtain two separate reviews, independently if available, without sharing arm labels or earlier scores. If unavailable, keep one review provisional rather than claiming two independent reviewers. Each criterion needs pass/fail/unknown and localized visual evidence. Disagreement becomes unknown; never average away a hard failure. Do not add more reviews after unblinding to break ties. Independent reviewer IDs are declared, not authenticated by the script.
5. Run `assess` on attempts and reviews. It reconciles planned slots, actual PNG hashes and dimensions, duplicate/old assets, visible provenance, context IDs, settings, and criteria-level consensus; it does not inspect pixels, prove provider behavior or establish independence. Separate planned, attempted, on-task, reviewed, accepted, rejected, held, non-return and off-task. Unknown is not success. Report target and non-target outcomes separately. No ranking from two samples per cell; inspect per-case observations and prioritize replication only after a valid screen. Do not pool degenerate or unmatched arms across cases.

## Local commands

```bash
python scripts/screen_lab.py audit
python scripts/screen_lab.py prompt S001
python scripts/screen_lab.py blind operator-log.json --images ./actual-output --out ./blind-packet
python scripts/screen_lab.py assess operator-log.json --images ./actual-output
```

For a returned slot, the operator log must contain `slot_id`, unique `attempt_id`, `authorized:true`, `status:"returned"`, `scope` (`on_task`, `route_mismatch`, `unknown`), `visible_prompt` (actual user-visible input), `route`, `visible_context`, unique `context_id` for a fresh chat, `visible_sources` (must be `[]` for these cases), `settings_status` (`recorded` or `not_exposed`), `visible_settings` (empty when not exposed), `actual_final_prompt`, `model_id`, `image:{path,sha256,dimensions:[width,height]}`. For blocked/error/no_output record slot, attempt ID, authorization, status, reason and `image:null`; leave unknown fields unclaimed. An actual provider model identity requires real provenance in a strict study; this visible screen does not attest it. `reviews` contains `{blind_id,reviewer_id,observations:[{id,status,evidence}]}` for each real inspection. See `v022-empty-log.json` for the empty starting log, not a result. Do not add synthetic test fixtures to the real log.
