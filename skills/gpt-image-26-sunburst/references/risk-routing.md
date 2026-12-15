# Risk routing v0.2

Use the declared visual contract, not keyword matching or blanket prompt expansion. Level is effort, not probability of model failure. Multiple material risks can raise the level. Load only relevant specialist references.

| Level | Task pattern | Guard and review |
|---|---|---|
| L0 | Single ordinary subject, no strict special constraints | Direct description, quick inspection if returned |
| L1 | Ordinary portrait/style requirement | Only relevant anatomy or medium check |
| L2 | Exact counts/attributes/positions, full framing, simple reference | Explicit entity or reference role as needed |
| L3 | Strict geometry, contact/optics, complex poses, literal short text, complex scene | Observable conditions, predeclared review criteria |
| L4 | Dense text, precise/multiple references, local edit, multiple substantial risks | Contract and independent target/protected checks |
| L5 | Repeated edits / protected lineage | Preserve original + latest accepted; stop on regression |

The optional `scripts/route_risks.py` accepts declared JSON facts and returns level, risk IDs, and specialist file paths. The agent extracts facts; the script does not infer them from the user or image. If a fact is uncertain, do not assert its negation. Ask only when ambiguity would materially change the requested output; otherwise adopt a clearly bounded assumption. `task` is one of create, reference_create, edit, repair, prompt_only, evaluate, research. Fields `entity_count`, `reference_count` are nonnegative integers. Boolean flags are enumerated in the script. Example:

```json
{"task":"create","entity_count":2,"attribute_binding":true,"human_anatomy":true,"physical_contact":true}
```

Candidate rules (E0–E2) are not empirically validated defaults. Use the shortest relevant wording as a task constraint, not as a claim that the model follows it better. Keep engineering safeguards (intent, inspection, evidence segregation and rollback) in all relevant workflows. Research mode is explicit, never triggered solely because a user requests a complex image. Do not generate in prompt-only or evaluate mode.

Review risk families in `failure-taxonomy.json` and corresponding rule IDs in `evidence-registry.json` when complex or researching. The source registry separates official guidance, community reports, and original samples. Do not load the full fixture dataset during normal creation.

## Execution gate v0.2.1

Risk routing remains independent of execution. The prior router output permits at most one extra attempt, not authorization to retry after route mismatch. The v0.2.1 execution contract overrides that default when scope is off-task, source is missing, context is unsuitable, or model is explicitly different. Use the active 120-image plan for research; the original router still references the historical 300-image plan.
