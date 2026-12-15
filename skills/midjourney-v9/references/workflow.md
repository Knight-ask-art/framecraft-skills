# Execution, diagnosis and retaining the best result

## Prepare only what the task needs

Capture the brief, hard requirements, model route and real reference roles. Preserve explicit parameters and known UI settings when shortening or polishing a prompt. A setting outside the text, such as Web HD, still affects compatibility. Do not silently choose which setting wins when UI and prompt flags conflict. Use one final prompt by default. For purposeful exploration, vary a single important dimension across two or three alternatives, such as camera position, lighting or style intensity. Do not generate a large Cartesian product of every setting.

When resolution is not specified, ordinary SD is a useful starting point for inspecting structure. Use Thinking when difficult relations or wording justify it; use HD/upscale after selecting an appropriate composition. These are task strategies, not overrides of the user's chosen settings or guaranteed optimal settings. Respect the user's actual generation budget and authorization; do not add repeat/permutation or launch chargeable jobs just because a plan lists them. Do not ask again when authorization is already sufficient.

### Drafting versus submission

Write requested edit wording before images arrive when the intended change is already clear. State the later attachment condition outside the prompt. Never turn a planned image into `edit_count=1`, claim visual inspection, or label that draft submission-ready. Actual submission preflight uses the actual state; a missing-source result does not invalidate completed wording. For example, changing a described red coat to navy can be drafted now; verifying its seams and identity needs the eventual source.

### When batches are requested

Official [Repeat](https://docs.midjourney.com/hc/en-us/articles/32757107922061-Repeat) uses `--repeat` / `--r`; plan ranges are Basic 2–4, Standard 2–10, Pro/Mega 2–40. [Permutations](https://docs.midjourney.com/hc/en-us/articles/32761322355597-Permutations) expand brace alternatives; independent groups multiply, and nested groups or escaped commas need careful counting. Plan prompt caps are 4/10/40 respectively. Neither feature runs in Relax, and each generated prompt/set consumes GPU time. Combining that rule with V9's lack of Turbo implies using Fast for V9 batches; this is a cross-source inference. Do not invent one combined repeat-times-permutation service limit.

The current checker sends batch syntax to review; unexpanded permutations stop before ordinary per-parameter validation. It does not establish entitlement, expansion count or budget. Before an authorized batch, verify those actual conditions, show the concrete expansion count and check the expanded prompts individually. Never delete a user-requested batch merely to obtain a local pass. Discord may still require its own batch confirmation; follow the actual interface.

### When privacy is part of the request

Official [Stealth Mode](https://docs.midjourney.com/hc/en-us/articles/32019750070669-Stealth-Mode) is available to Pro/Mega; `--stealth` and `--public` override visibility per prompt on Web and Discord. Public Discord channels still expose their posts despite Stealth. Defaults sync between platforms and changing a default does not privatize old images. Both flags together create unclear intent; do not invent precedence.

Check the real visibility and destination when the user requests nonpublic work. V8.X/Edit Model results, including edits of external images, appear in Create/Organize and are visible unless Stealth is enabled; the older V7 external-editor privacy exception does not transfer. See [Editor](https://docs.midjourney.com/hc/en-us/articles/32764383466893-Editor). The offline checker does not verify subscription or visibility. Do not add this branch to every ordinary prompt response.

## Submit honestly

A prompt-writing request is complete when a usable prompt and necessary attachment instructions are delivered. A real generation request requires a real permitted MJ interface and observed result; check the available capability rather than assuming a connector exists. Current official guidance permits only rare explicitly authorized API exceptions. Without such a route, give the manual Web/Discord submission instructions. Do not use unauthorized automation or label another generator's output MJ.

For a real run, record the actual prompt, model, parameters, references, resolution, returned job/result and relevant account settings. Do not fabricate IDs, seeds, attachment bindings or future work. A preview, prompt or local lint pass is not a rendered image. Do not promise hidden/private trial selection if the actual tool displays all generations.

## Inspect before diagnosing

1. View the real image, at a size appropriate to the claimed detail. A thumbnail cannot establish pores, lettering or seam fidelity.
2. Identify the most important deviation from the brief. Tie the finding to a visible location or element; distinguish observations from possible causes.
3. Choose the smallest useful intervention. Change one meaningful variable at a time when practical; coupled changes are acceptable when the causal relationship is explicit.
4. Compare new output with the current accepted best using the same criteria. Keep rejected candidates out of the next edit chain unless the user explicitly selects one.

### Choose an operation

| Visible failure | First intervention |
| --- | --- |
| Incorrect count or spatial relationship | Rewrite explicit subject-bound relations; remove distractions; consider Thinking |
| Correct content, wrong medium/style | Remove incompatible aesthetics; use an appropriate Style Reference |
| Identity/product geometry drifting | Edit from the accepted identity/product source; simplify competing references |
| Local artifact with good overall structure | Select the relevant region and provide a targeted change instruction |
| Broad structure failure | Rework the visual plan or restart from the last viable baseline |
| Plastic skin or fake material | Correct regional material response and lighting before increasing texture |
| Flat or inconsistent lighting | Fix source direction/size, occlusion and reflected fill; retain intentional stylization |
| Bad text | Verify literal string, simplify hierarchy, edit locally or typeset externally if precision requires it |
| Framing too tight | Reframe/outpaint from the accepted image; do not reroll its identity unnecessarily |
| Tile seams | Check repeat direction and border continuity; inspect again after upscaling |
| Accepted structure, insufficient resolution | Use actual upscale, then recheck fine details and geometry |

## Anti-regression rule

Use O (original), B (best accepted) and C (candidate) as distinct roles. Record actual files/IDs when available. Do not automatically use O/B as generation attachments merely because they are evaluation references.

**Hard gate:** required identity, subject count, product geometry, literal mandatory text, medium and explicit exclusions must pass. Any hard failure prevents replacement of B, regardless of an appealing overall look.

**Overall comparison:** compare structure, composition, light/material coherence, intended style and delivery defects. A local gain does not justify a material decline elsewhere. Keep B when C is worse or equivalent without useful improvement. If C improves a requested priority but introduces a genuine tradeoff, explain the visible tradeoff and keep both until the user chooses; do not silently demote an approved image.

For realism, inspect whole-image plausibility as well as local texture. For line art, inspect line hierarchy and geometry rather than photographic microdetail. For a series, check invariants across images. Upscaling counts as a new candidate: better resolution does not excuse altered lettering or broken seams.

If the user changes the creative goal, restate the new invariants and start a new baseline. Stop when hard requirements pass and the remaining changes are marginal, or when another step requires missing source material or resources. Avoid endless rerolls of an accepted composition.

## Optional scoring, only when useful

Default to evidence-based prose. For formal comparisons requested by the user, use 0–5 ordinal ratings with N/A for irrelevant axes. Choose task weights before looking at results; describe them as editorial priorities, not scientific measurements. Identity, text and geometry may be hard gates rather than points. Report visible evidence alongside ratings; never invent scores when images were not inspected.

A minimal ledger can be kept during the conversation:

```text
Target and hard requirements:
Actual source/reference roles:
O / B / C identifiers:
Model, prompt, settings (only known values):
Observed discrepancy and location:
Hypothesized cause:
Changed variable / operation:
Hard-gate result:
Comparison with B and decision:
Next necessary step:
```

Do not require this form from the user. Persist a ledger only through available, authorized storage; do not assume cross-chat memory. Mark visual suggestions as untested until a corresponding real image provides evidence.
