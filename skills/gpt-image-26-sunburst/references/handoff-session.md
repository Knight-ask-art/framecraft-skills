# RC2 local session journal | v0.2.2-handoff.2

Use this only for structured Light-Color Handoff 2.0 RC2 collaboration. The original neutral protocol, schemas, records and wire identifiers are unchanged. This journal is a Sunburst-local orchestration guard, not a new wire protocol. Simple profile and ordinary single-Skill generation remain unchanged.

## Why this layer exists

The previous receiver checked each individual plan, but its `preflight` accepted caller-declared retry history. Starting a new plan or reconstructing an old receipt could lose the prior attempt state. This layer preserves one frozen task, one budget, one event sequence, and the actual local bytes used for evidence. It does not call an image provider or establish native capability by itself.

## State flow

`new -> reserved -> awaiting_visual -> candidate` is the successful declaration path. `reserved` consumes one attempt before a native call can occur. It is not evidence of submission. A returned image with `off_task` alignment becomes `retryable` only in a fresh visible context; any unresolved trace, model, scope or tool failure stops. A malformed return can be retained through `incident` without fabricating a compliant execution receipt. A declared confirmed material or hard visual defect can be retried within the original budget; missing evidence or missing explicit acceptance remains `held`, not an automatic retry. A user rejection stops the session. `candidate` is a review candidate only, not automatic promotion or permanent replacement of a historical best.

Never reuse an open reservation after uncertain delivery. Reconcile it by recording actual returned/failed/not-submitted facts, or preserve an incident and stop. Do not create a new session to reset the same task budget. A revised handoff or host intent requires explicit coordinator review of changed requirements and carried-over remaining budget; the journal rejects a changed handoff or changed host digest within the current session. It cannot prevent a separate caller from creating another journal; carryover across directories is a coordinator responsibility.

## Commands

From the Skill root, with dependencies in `scripts/handoff-requirements.txt` installed:

```sh
python scripts/sunburst_handoff.py prepare handoff.json host-intent.json interface-observation.json plan --assets asset-map.json
python scripts/handoff_session.py init session plan --limit 2
python scripts/handoff_session.py reserve session plan semantic-review.json context.json
python scripts/handoff_session.py record session execution-observation.json
python scripts/handoff_session.py visual session optical-visual.json host-visual-review.json
python scripts/handoff_session.py audit session
```

Omit `--assets` when no local input images are needed. All local forms still use `handoff-receiver-local-format.md`; reviewers must independently supply actual semantic and visual evidence. `reserve` recomputes the compile receipt and the RC2 preflight using the supplied actual observations and verifies caller-declared history against the journal. Use the returned `image_only_text_path` and ordered `planned_inputs` only after actual authorization, and only when the native tool really supports that delivery. Open the actual image bytes for the invocation; do not send local paths, JSON, receipt IDs, statistics, or this document to the renderer. `.image` files preserve original image bytes; if an interface needs an extension, create a byte-identical appropriately named delivery copy and verify its digest first. Do not fabricate a submitted text trace by copying the prepared prompt. The prepared prompt remains intended text, not evidence of hidden model input.

For a real return which cannot satisfy the execution record schema or actual route/identity check, retain the incident instead of changing the original offer retrospectively:

```sh
python scripts/handoff_session.py incident session 'Actual reason for mismatch' --observation actual-observation.json --output actual-return.png
```

Only include the observation and output flags if they refer to actual available facts. An unreadable image cannot become a verified image snapshot; retain its original bytes separately as a non-image incident and document the blocker. `record` does not make a native call. A reservation followed by a true `not_submitted` observation is conservatively consumed, not refunded or counted as a generated sample. For a new allowed attempt, consult `audit`, derive `attempts_used`, `previous_fault`, and `previous_context_id` from its real state, and supply a freshly authorized context; the original context remains frozen. If all attempts are consumed, stop. No hidden background actions.

## Evidence snapshots

Each event stores a digest of its predecessor, the session ID, the attempt number, the exact file inventory and SHA-256 of each archived file. The reservation preserves the original bundle, independent semantic review, reviewed compile, actual context, gate, copies of all mapped input bytes and designated comparison baseline bytes. The returned observation stores the original receipt and audit, actual output bytes, and actual submitted text bytes only when independently observed. The visual event records both the optical receipt and the host review plus the joint result. Source or output files may subsequently move or disappear without invalidating the stored snapshot. The original wire manifest retains its original absolute paths and digest; subsequent receipt checks use byte-identical archival copies locally, never reseal or pretend to rebind the wire plan. A source baseline for an edit is verified from its archived input when no separate baseline was designated. Do not attach the audit-only comparison image to the generation automatically.

`audit` checks the hash chain, event sequence, exact file inventory, and declared state transitions. It reports the current `head`. Preserve this value separately, outside the session, and later run:

```sh
python scripts/handoff_session.py audit session --expected-head SHA256_HEAD_FROM_PRIOR_CHECKPOINT
```

Compare to the expected checkpoint only when no legitimate new events are expected. A mismatch may reflect new legitimate events, removal, or modification and requires reconciliation. A hash chain is not a signature, trusted timestamp, authenticated user approval or provider receipt. Complete journal replacement, creation of another session and alteration of an external checkpoint cannot be prevented by these local checks. An exclusive local writer lock and atomic directory rename reduce concurrent mutation; no guarantee across distributed filesystems, host crashes or power loss. If the journal reports an incomplete transaction or stale lock, inspect and reconcile actual native call status and archive facts before manually removing any stale lock or temporary folder. Never assume it is safe to repeat a request. Store sessions in a private local location; the snapshots contain user prompts and potentially personal reference images. Do not upload or share them without authorization.

## Review and evidence limits

Both optical and host review must be grounded in actual pixels and authored by a reviewer distinct from compiler/optical owner. A nonoptional host failure, required optical failure, protection failure or worse comparison is not outweighed by another improvement. User acceptance must be actual and separately recorded; an unassessed or unaccepted output remains held. The journal does not verify human identity, visual judgments, actual service calls, or prompt causality. Do not use synthetic fixtures or counts of software tests as model evidence. No automatic rule promotion or auto-update of best images. All previous native execution blockers, Sunburst identity uncertainty, and unavailable native region/mask/role/exact-value mappings remain unchanged.
