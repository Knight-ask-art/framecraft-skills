# Evidence and update procedure

Compatibility snapshot: 2026-12-14, Asia/Singapore. Skill version: 1.1.1. Independently authored instructions and code. Local validation establishes document/record consistency, not real MJ rendering quality.

## Source hierarchy

1. Use current model-specific official compatibility and release statements for model support.
2. Use current feature-specific official documentation for syntax and limits; check that its version and platform actually match.
3. Use dated official announcements as historical evidence when current details are missing; explicitly mark extrapolated details as unverified.
4. Use the visible account UI or real returned errors/results to establish account availability. Do not infer entitlement from syntax.
5. Treat community workflows as creative hypotheses. Do not use them to override official compatibility, make performance claims or invent integration permissions.

When official pages disagree, do not silently pick a convenient answer. Separate the confirmed feature from unresolved interfaces, values or combinations. Update the relevant manifest record and regression cases only after obtaining evidence. A stale page does not imply the whole feature is missing.

## Current conflict register

| Item | Confirmed | Unresolved / workflow response |
| --- | --- | --- |
| V9 Draft | [Resolution](https://docs.midjourney.com/hc/en-us/articles/35577175650957-Resolution) (rechecked 2026-12-16): Web only; Discord supports SD/HD, not Draft | Confirm an unspecified interface. Draft Upscale regenerates in HD; it is not the 4K upscale for SD/HD. Do not infer Edit support. |
| `--exp` | Current Version table marks support | 0–100 range comes from 2025-04-30 announcement; no actual V9 endpoint test in this release |
| `--sv` | Official style-version descriptions exist for V6/V7 | No established V9 defaults or implicit downgrade behavior; omit unless verified |
| Bare `--p` | Official syntax uses default profile | Account profile existence and cross-version equivalence are not established by a text check |
| V9 editing | Version page specifies updated V8.2 Edit Model | Some Edit/Modifying pages retain older version and interface wording |
| 4K | Current Version/Upscalers pages specify current action | Older modification text still mentions Creative/Subtle; do not copy it into V9 advice |
| Weighted style URLs | Discord `URL::weight` and Web Styles sliders are documented | Typed Web URL weights require review; undocumented is not proven invalid |
| Edit aspect ratios | Edit Model accepts `--ar` and follows its first reference by default | Edit-specific numeric maximum was not found; do not import V9 generation bounds |
| Moodboard controls | Styles is the Web entry; `--sw` and `--sv` are incompatible | A shared `--p` code alone does not identify whether the user selected a profile or a board |

## Primary sources

- [Version](https://docs.midjourney.com/hc/en-us/articles/32199405667853-Version): release/default and model-specific capability matrix.
- [Public Summary V9](https://docs.midjourney.com/hc/en-us/articles/51097586555149-Public-Summary-V9): official model summary and launch date.
- [Prompt Basics](https://docs.midjourney.com/hc/en-us/articles/32023408776205-Prompt-Basics): visual descriptions, prompt length and text versus instruction distinction.
- [Parameter List](https://docs.midjourney.com/hc/en-us/articles/32859204029709-Parameter-List): shared syntax; not sufficient by itself for version support.
- [Edit Model](https://docs.midjourney.com/hc/en-us/articles/48495453462797-Edit-Model), [Modifying](https://docs.midjourney.com/hc/en-us/articles/33329329805581-Modifying-Your-Creations): reference editing, local selections, reframing and UI transitions.
- [Inspiration](https://docs.midjourney.com/hc/en-us/articles/32040250122381-Inspiration-Images), [Style](https://docs.midjourney.com/hc/en-us/articles/32180011136653-Style-Reference), [Personalization](https://docs.midjourney.com/hc/en-us/articles/32433330574221-Personalization): distinct reference roles.
- [Moodboards](https://docs.midjourney.com/hc/en-us/articles/39193335040013-Moodboards): Styles entry, shared `--p` spelling and incompatible controls.
- [Repeat](https://docs.midjourney.com/hc/en-us/articles/32757107922061-Repeat), [Permutations](https://docs.midjourney.com/hc/en-us/articles/32761322355597-Permutations): expansion, plan-dependent bounds and speed limitations; no undocumented combined cap.
- [Stealth](https://docs.midjourney.com/hc/en-us/articles/32019750070669-Stealth-Mode), [Editor](https://docs.midjourney.com/hc/en-us/articles/32764383466893-Editor): actual visibility and the distinction between current edits and older external-editor behavior.
- [GPU Speed](https://docs.midjourney.com/hc/en-us/articles/32016412137741-GPU-Speed-Fast-Relax-Turbo), [Resolution](https://docs.midjourney.com/hc/en-us/articles/35577175650957-Resolution), [Upscalers](https://docs.midjourney.com/hc/en-us/articles/32804058614669-Upscalers): workflow and output behavior; do not promise exact costs or waiting time.
- [Community Guidelines](https://docs.midjourney.com/hc/en-us/articles/32013696484109-Community-Guidelines): ordinarily no public API; explicitly authorized exceptions only. Treat an actual integration according to its verified permissions and capabilities, not its name.
- Parameter-specific references and per-record source URLs are kept in `v9-parameters.md` and `parameter-manifest.json`.

The V9 announcement URL returned no usable article text during this audit; do not claim its full body was read. Version and Public Summary establish the release without relying on that inaccessible body.

## Community reference, bounded adoption

- [pbotsaris/midjourney-skill](https://github.com/pbotsaris/midjourney-skill): modular prompt guidance and legacy migration are useful design patterns. Its README targets V8.2, so its parameter defaults are not V9 authority.
- [thomasjvu/midjourney-skill](https://github.com/thomasjvu/midjourney-skill): iterative refinement and pattern extraction inform the observation loop. Do not adopt its browser automation merely because it exists.

No third-party code or API client was copied. Previously listed unverified aggregator/API repositories are not dependencies of this skill.

## 1.1.1 audit scope

Independent review reproduced four parser defects in 1.1.0: empty Web multiple-image inputs were rejected before their attachments were evaluated; quoting a profile placeholder bypassed validation; ordinary field names and assigned URL query keys were mistaken for placeholders; parameter permutations were rejected as ordinary invalid parameter values even though expansion had not been checked. Regressions exercise those inputs and their valid/invalid neighbors. Unexpanded batches now remain under review, with ordinary per-parameter validation explicitly deferred.

The audit also narrowed evidence to its actual route and platform, added declared Web settings to preflight, and covered independently documented Moodboard conflicts. Updated examples retain a requested edit ratio with an expected `review` instead of deleting the ratio to make every sample pass. User-facing workflow separates writing a draft from actual submission prerequisites and preserves explicit settings when optimizing text.

Batch and privacy controls remain documented workflow branches, not a complete account or UI validation engine. The audit used official sources, local parser regressions and isolated task walkthroughs. It did not submit paid jobs, bind real MJ references, inspect rendered output or establish image-quality improvements. Do not turn offline test counts into a claim of complete service compatibility.

## When to refresh

Refresh when the user asks for the latest behavior, selects a new/unlisted parameter, receives a real service rejection, or the observed UI contradicts the snapshot. Open Version plus the relevant feature page; add a dated official statement if they conflict. If browsing is unavailable, preserve the pinned V9 baseline, label the uncertain item and give a supported route when feasible. Do not silently switch models or rewrite user-selected references.

Update facts, manifest, examples and tests together. Distinguish `documented`, `workflow recommendation`, `offline check`, `actual rendered observation` and `user accepted`. Keep learned visual patterns scoped to the actual scenes observed; one attractive result is not evidence of a universal optimum.
