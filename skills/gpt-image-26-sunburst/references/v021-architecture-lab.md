# Prompt architecture laboratory | v0.2.1

These six candidates are deterministic text transformations over a reviewed intent, not established Sunburst optimizations. Use natural language by default for ordinary low-risk tasks. Only experiment with alternate architectures when authorized, or use relevant candidate wording conservatively for a real high-risk task. No E-level promotion in this release.

| Arm | Transformation | Confound / risk |
|---|---|---|
| A | Join the exact ordered atomic clauses as continuous prose. | Baseline does not mean poor quality. |
| B | Group identical clauses by scene, subject, relation, view, literal text, edit, keep, exclusion. | Group headings may be rendered or ordering may alter salience. |
| C | Group exact clauses by entity; place global relations in their own group. | Names/labels must not become extra image text or new entities. |
| D | Preserve each atomic clause and append its explicitly reviewed observable description where supplied. | Can change the task, constrain hidden geometry, or introduce length effects; review separately. |
| E | Group by hard requirement, material preference, edit protection/exclusion and other descriptions. | Do not elevate optional or delegated choices to hard constraints. |
| F | Fixed experimental selector; edit/reference -> E, multi-entity observable -> C+D, observable-only -> D, multi-entity -> C, literal text -> B, else A. | If prompt is identical to an existing arm, label alias; do not count it as a distinct architecture or claim a sixth independent effect. |

All use the same underlying clauses and literal artwork text. For text tasks all arms receive the same instruction separating artwork text from prompt headings. For source tasks all arms receive the same ordered source-role language. No API-specific quality flags, hidden seed, negative-prompt control, extra style presets or research labels appear in visual text. Chinese labels are examples for Chinese prompts; language comparisons require their own frozen design. The present compiler uses Chinese headings, so use only on the provided Chinese lab cards or adapt headings to user language and freeze the variant before experimenting.

## Prepared cards and trial protocol

- Three new simple diagnostic cases SMK-01, SMK-02, SMK-03 are separate from the original 40 benchmark definitions. The historical SMK-01 observation is retrospective, not a successful preregistered run.
- Three development cases T04 projection, T05 people/action, T02 literal text have 18 candidate cards. T02 F aliases B. All 18 preserve original benchmark criteria and atomic clauses; this is a software result, not evidence of model output quality. T04 D/F observable conditions are conditional on upright solids; do not rename a cone to a disk or assume hidden 3D structure is verified. T05 explicit contact descriptions do not authorize changes to pose, demographic features or aesthetics. T02 exact literal strings remain unchanged. Independently review each candidate against its original request and frozen criteria before any call.
- `v021-intent-fixtures.json` contains unauthorized draft intents; `v021-prompt-variants.json` contains regenerated expected packets. `v021-image-only-handoff.md` contains copy-ready prompts. Do not use a draft packet hash to claim that an actual backend prompt matched.
- `v021-lab-plan.json`: 120 is the current maximum staged budget (12 execution + 36 screening + 48 replication + 24 holdout), not 120 completed images and not an addition to historical 300 budget. Start with fresh-visible smoke cases and no automatic repeated mixed-context failure. Dedup exact aliases before allocation; any reuse must be a declared replicate, not an independent arm. Freeze exact case, conditions, references, allowed settings, attempt order, sample quota and evaluator criteria before a study. Do not force experiments when controls are not auditable. A/B testing one intervention at a time is required for efficacy claims; A–F exploratory comparison is a bundled architecture screen and cannot isolate each causal factor.
- Preserve every attempt; report on-task scope, failure/hold/accept, actual settings and context/identity uncertainty separately. Unknown or missing final model prompt means no controlled prompt-effect claim. Unknown backend means no Sunburst-specific promotion. Use existing `check_trial.py` for future pairwise studies with explicit provenance; do not combine exploratory architecture cards into a fabricated controlled study. After freeze and replication, use the original six untouched holdouts (not loaded for strategy tuning). Evaluate targeted improvements and new hard/material defects separately, not just one score.

## Next decision gate

1. Test new image-focused contexts without discussion of this project; record the actual returned file and visible input. Native result scope must correspond to task. If repeated mismatch remains, stop image tests and investigate interface/route; do not spend on a larger run.
2. Only after the execution path is usable, compare a small set of architecture arms on the same task. Record unavailable controls and leave evidence at exploratory levels when needed.
3. Only after repeatable improvements, consider E3/E4 review using frozen controls and holdouts. E5 requires actual verified Sunburst identity and repeated validation.

No rule has been promoted. No controlled sample is recorded by v0.2.1. Do not report the generated infographic as a plan, deliverable, or research result.
