# Benchmark protocol and evidence lifecycle | v0.2

## Scope

Study prevention, not aesthetic ranking. Use the authorized ChatGPT native route only. Separate observable image failures, operational failures, official guidance, community leads and evidence for a prompting intervention. Do not claim Sunburst-specific results when actual backend model identity cannot be verified. Rewriting/implicit context can confound the comparison.

## Freeze and execute

1. Select one of 40 case definitions in `benchmarks.json` (14 legacy IDs and 26 new IDs). The case definition is not a completed test. Review that both intended arms target the same image and differ only by the named intervention; reject a confounded pair before execution. Tier variants require new IDs and pre-frozen criteria. Freeze criteria, exact required text, reference roles and hashes, permitted changes, target criterion IDs, sample count, settings and study protocol. Never edit the criteria after seeing outcomes.
2. Record the actual route, model identity and its source or unknown, exact intended prompt, actual submitted prompt or unavailable, context isolation, settings actually exposed, input bytes and IDs, output IDs and hashes. Randomize A/B order across independent contexts when possible. Use identical source images and matched exposed settings. No seed lock or parameter assumption.
3. Use `execution-integrity.md` before and after each call. If the requested scene is not returned, retain and count the failure; quarantine it from prompt-specific comparison. If no image is returned, record no-output separately. Stop after one focused retry in an uncontrollable route, do not inflate sample counts.
4. Inspect every returned sample using frozen criteria. Record pass/fail/unknown per criterion and end-to-end accept/hold/reject, with localized evidence. Do not use aggregate aesthetics to offset hard errors. Keep failed samples. For editing compare original and accepted lineage; distinguish target attainment from protected changes. Unknown cannot be silently scored as pass.
5. Report sample counts, arm denominators (including failures/unknowns), off-task/no-output counts, per-case and targeted results, nontarget regressions and uncertainty. Do not pool heterogeneous tasks into a claim about model success. A single result or both arms passing does not prove a benefit.
6. Use blinded independent review when possible, note limitations, and reserve prospective holdouts until the intervention is frozen. Compare all arms without cherry-picking. If controls are incomplete, report exploratory observations, not an efficacy rate. If a candidate improves target but creates a serious new defect, reject or narrow the candidate.

## Planned sample scale, not achieved

`lab-plan.json` allocates 60 screening samples (6 priority cases x 2 arms x 5), 180 replication samples (3 selected strategies x 3 related cases x 2 arms x 10), and 60 prospective holdout samples (6 new cases x 2 arms x 5), total 300. It excludes historical uncontrolled pilots and multi-round edit studies. Replication strategy/case assignment must be preregistered after screening. Sample size is an engineering screening target, not a statistical guarantee. Report confidence intervals and use adequate sample size for any quantitative effect claim. Existing 6 holdout case definitions are known to the development team, but not empirically used to tune rules; they are prospective, not a hidden blind set. Create truly independent held-out cases for stronger claims. Current controlled sample count is zero.

## Two independent evidence axes

Defect observation: D0 (unobserved in our archive), D1 (direct exploratory observation), D2 (repeated independent auditable observations in the stated environment). A D-level does not establish a solution or model attribution. See `failure-taxonomy.json`. X01–X04 denote operational faults, not model visual defects.

Intervention:
- E0: hypothesis, official suggestion or engineering guard; no efficacy evidence.
- E1: relevant exploratory observation; not comparative effect.
- E2: tentative visual improvement signal; confounds or inadequate control remain.
- E3: repeated auditable matched comparisons, meaningful supported effect, nontarget safety and documented uncertainty in stated environment.
- E4: E3 plus independent held-out validation and bounded scope. Can become a default for the explicitly tested environment after manual review, not generalized to another backend.
- E5: E4 plus verified exact Sunburst model identity, verified route, repeat release regression. Only E5 permits a mature Sunburst-specific efficacy claim.
- R: rejected/superseded with documented evidence/reason. Keep history.

No E3–E5 rules in this release. `R` is not assigned merely because a heuristic seems risky. Engineering safeguards (e.g. fixed contract, off-task quarantine, hard acceptance) can be active without pretending they improve image-model efficacy. Official sources support factual capabilities or suggested strategies; community threads are unverified leads, never proof of prevalence or cause. Do not conflate D-level, E-level and source quality.

## Evidence tools

`python scripts/check_lab.py` checks the frozen release archive, case digests, fixture SHA-256 and PNG header dimensions, IDs, known historical counts, gate outcomes, holdout leakage, evidence references and unsupported promotions. It checks consistency, not upstream authenticity or pixels.

`python scripts/check_trial.py path/to/study.json` analyzes a supplied study manifest (see [study-format.md](study-format.md)). It preserves arm counts, targeted and nontarget pass/fail/unknown, Wilson 95% intervals, and control blockers; never promotes a rule. `controlled_screening_eligible` is a metadata-based gate, not proof of actual experimental integrity or significance. Require manual review of source authenticity, equivalent outcomes, actual image correctness and all attempted generations. No native batch API is assumed. If code cannot run, apply the same checks manually and label it manual.

## Regression

Preserve original case criteria and accepted images. Compare every edit with original and last accepted version, not the last failed attempt. Require no new hard error or material protected regression. Revert, narrow or stop if regression appears. Do not silently downgrade a requirement, discard failed outputs or create synthetic test success records. Keep a version-specific evidence record for every rule.

## v0.2.1 active plan

Use `v021-lab-plan.json` (120-image maximum) and `v021-architecture-lab.md` for the next experiments. The 300-image plan above and `lab-plan.json` remain historical, not additive. Three new smoke definitions and 18 architecture cards are drafts, not generated samples. A fresh visible turn is not proof of hidden context isolation. Keep the actual off-task observation in `v021-observation.json` separate from controlled comparisons.
