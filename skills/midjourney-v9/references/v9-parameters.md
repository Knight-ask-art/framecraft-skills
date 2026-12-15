# V9 parameters and compatibility

Checked 2026-12-14. This is a documentation snapshot and a conservative offline validation profile, not a live service parser. The executable rules are in `parameter-manifest.json`. Keep both files aligned when updating.

## Read current facts before migrating old prompts

V9 is the current default, released 2026-12-09. V9 images use the updated **V8.2 Edit Model** for editing. [Version](https://docs.midjourney.com/hc/en-us/articles/32199405667853-Version) is the primary model-compatibility source. The parameter directory and individual pages still contain older examples, so neither a keyword in an old page nor a community recipe alone establishes V9 support.

### Documented support with unresolved details

- **Draft is supported in V9.** The current Version table, [GPU Speed](https://docs.midjourney.com/hc/en-us/articles/32016412137741-GPU-Speed-Fast-Relax-Turbo) table and new Style Reference page agree. The [Draft page](https://docs.midjourney.com/hc/en-us/articles/35577175650957-Draft-Conversational-Modes) still describes older versions. V9-specific batch size, resolution, Discord availability and combinations are not all established. Keep `--draft` as `review`, not “unsupported”; prefer ordinary generation unless draft behavior is needed and verified.
- **`--exp` support is confirmed**, but the 0–100 bounds in the manifest originate in the [2025-04-30 announcement](https://updates.midjourney.com/v7-update-editor-and-exp/). Keep its V9 bounds as `review` until a current source or actual service feedback establishes them. Do not call it nonexistent.
- **`--sv` is documented in V6/V7 sections.** Do not assume those style-version defaults, old codes or implicit model switches behave identically in V9.
- **Personalization exists in V9**, including valid bare `--p` syntax; exact profile availability and cross-version equivalence are account-specific and not established offline.
- Editing instructions and the modification page retain old UI/upscaler text. Prefer the model-specific Version page, current Upscalers page and actually visible interface. Do not present old Subtle/Creative as V9's current 4K actions.

## Generation controls

Use aliases consistently and write one suffix after the visual description. Parameters below are supported in the documented V9 subset; only the subset explicitly listed for Edit Model is checked there.

| Canonical form / alias | Documented value | Use |
| --- | --- | --- |
| `--v 9` / `--version 9` | Model 9 | Pin the model for portable prompts; Web may select it explicitly |
| `--ar W:H` / `--aspect` | Positive integer ratio; SD ≤14:1, HD ≤4:1 in either direction | Output shape, not pixels; use `139:100`, not `1.39:1` |
| `--raw` | No argument | More literal control when useful; not an automatic realism improvement |
| `--s` / `--stylize` | 0–1000, default 100 | Amount of model aesthetic; also affects Personalization |
| `--c` / `--chaos` | 0–100, default 0 | Composition/variation exploration |
| `--w` / `--weird` | 0–3000, default 0 | Intentional unusual aesthetics; experimental |
| `--seed` | Integer 0–4294967295 | Controlled comparisons; cannot lock identity or style |
| `--thinking` | No argument | More involved V9 generation; do not treat as an Edit Model flag |
| `--sd` or `--hd` | Mutually exclusive | Standard or high definition; actual dimensions depend on ratio |
| `--tile`, `--tile x`, `--tile y` | Both axes, horizontal, vertical | Inspect periodic seams; unsupported for Edit Model |
| `--no` | Short concepts, optionally comma-separated | Avoid accidental word-by-word negation of essential content |
| `--fast` or `--relax` | Mutually exclusive | Plan/queue dependent; omit when not requested |

Usually emit integer aesthetic-control values for clarity; only seed and aspect-ratio integers are explicitly essential in this profile. Do not invent precision restrictions absent from official documentation.

The 14:1 and HD 4:1 bounds are scoped to **V9 generation**, not automatically to Edit Model. For generation wider/taller than 4:1, record whether SD or HD is actually selected; an unknown resolution requires review, not an assumption of SD. A known Web HD setting matters even when the text has no `--hd`. If a UI setting and a text flag disagree, preserve both declared intentions and resolve the conflict instead of guessing which one takes precedence.

Sources for bounds and behavior: [Stylize](https://docs.midjourney.com/hc/en-us/articles/32196176868109-Stylize), [Chaos](https://docs.midjourney.com/hc/en-us/articles/32099348346765-Chaos-Variety), [Weird](https://docs.midjourney.com/hc/en-us/articles/32390120435085-Weird), [Seeds](https://docs.midjourney.com/hc/en-us/articles/32604356340877-Seeds), [No](https://docs.midjourney.com/hc/en-us/articles/32173351982093-No), [Aspect Ratio](https://docs.midjourney.com/hc/en-us/articles/31894244298125-Aspect-Ratio).

### Reference controls

| Form | Requirement and scope |
| --- | --- |
| Leading image URLs; `--iw N` | Inspiration only; N=0–3, default 1. Web attachment role must actually be Inspiration |
| `--sref URL_OR_CODE ...` | Real supplied/selected style images or numeric codes; a text description is required |
| `--sw N` | Style Reference weight 0–1000, default 100; incompatible with Moodboards |
| `--sref URL1::2 URL2::1` | Relative style-image weights documented for Discord; Web has individual Styles sliders; typed Web weighting requires review |
| `--sref random` | An intentional request for random style; record the actual returned code if reusing a result |
| `--p` / `--profile` | Bare form applies an account default; explicit real values may select profiles or Moodboards. Do not invent them or guess their type |
| `--edit URL ...` | Discord Edit Model; 1–4 actual edit-reference URLs. Web uses actual edit attachments instead |

The linter accepts documented positive URL style-weight syntax on Discord. Web typed weights, unestablished weight boundaries and code-weight combinations require review; do not claim the server certainly rejects them. Reference-code syntax checks cannot prove a code exists. `--p` may be syntactically valid while the account has no usable default profile.

Web Moodboards belong in **Styles**; Personalization profiles belong in **Personalization**. Both can use `--p` in text, so code spelling alone is not proof of type. Official [Moodboards](https://docs.midjourney.com/hc/en-us/articles/39193335040013-Moodboards) cannot be combined with `--sw` or `--sv`; this is an independently confirmed incompatibility even though V9's general `--sv` behavior is unresolved. A known board causes a block, an explicit `--p` value of unknown type plus either control requires review, and bare `--p` does not alone imply a board. Do not count a Moodboard as a style-image attachment just to satisfy `--sw`.

Official references: [Style](https://docs.midjourney.com/hc/en-us/articles/32180011136653-Style-Reference), [Inspiration](https://docs.midjourney.com/hc/en-us/articles/32040250122381-Inspiration-Images), [Personalization](https://docs.midjourney.com/hc/en-us/articles/32433330574221-Personalization), [Edit](https://docs.midjourney.com/hc/en-us/articles/48495453462797-Edit-Model).

## Edit Model subset

Use an actual edit source, up to four edit references in total, and a concise edit instruction. The model can also use Inspiration, Style References, Moodboards and Personalization. Documented controls include `--ar`, `--raw`, `--hd` and reference controls. Do not append `--v 9` to a standalone edit command; it is a different route. The first source influences the default aspect ratio; normal account aspect settings do not automatically apply to edits.

Edit-specific numeric aspect-ratio bounds were not established by the official pages checked. An explicit `--ar` is therefore reviewed for that evidence gap after its positive-integer syntax is checked. Do not treat 14:1 or 4:1 generation limits as proven edit limits, and do not claim wider edits work. Preserve a user-requested edit ratio while explaining the unresolved range.

Tile is explicitly incompatible. Other V9 generation flags, including direct `--thinking`, must not be assumed available here. V8.2 Thinking Rerun is a distinct action. The conservative checker can request review for unverified edit combinations rather than treating a V9 permission as edit permission. An edit source that is already in the Web editor counts as one reference.

The checker's `edit` mode is for **text-prompt edits**. Select, Reframe and Add actions can be used on their own in the current UI; action-only edits are not rejected by this text policy and must be checked in their actual interface. A written draft can be delivered before its source is uploaded; check actual submission readiness separately.

## Legacy migration

| Old expression | Correct handling |
| --- | --- |
| `--q` / `--quality` | Remove from V9. Resolution/upscale controls address different needs; no exact one-to-one substitute |
| `--oref`, `--ow`, `--cref`, `--cw` | Reassess identity purpose; use actual Edit Model references when continuity matters |
| `subject::2 background::1` | Rewrite explicit visual emphasis and relationships; retain legal `--sref` URL weighting |
| `--turbo` | V9 does not support Turbo; select a supported speed when appropriate |
| `--niji` with `--v 9` | Choose the user-intended model and verify it independently |
| `--style raw` | Emit current `--raw` spelling; the checker excludes the old form from its supported profile |
| `--4k`, `--upscale` | Use the actual Upscale action, not invented prompt flags |
| `--cfg`, `--steps`, `--sampler`, `--lora`, `--negative` | Do not import controls from other image systems |
| Unrecognized flags, old upscalers or batch controls | Review current docs/plan/platform; “not in this profile” is not proof of universal invalidity |

Do not build a blacklist merely from the Legacy page: `--w`, `--hd` and `--fast` have valid current meanings despite having historical meanings too.

## Length, output and manual preflight

The [Prompt Basics](https://docs.midjourney.com/hc/en-us/articles/32023408776205-Prompt-Basics) page describes a 4,096-character V9 threshold before automatic shortening/rewording. Use only necessary details. Exceeding that threshold risks changing the request; shorten the text deliberately rather than claiming the service will necessarily reject it. Edit Model-specific length limits are not independently established here.

The [Upscalers](https://docs.midjourney.com/hc/en-us/articles/32804058614669-Upscalers) page gives 1024² SD, 2048² HD and 4096² 4K for square outputs; non-square dimensions vary. Do not infer a fixed 4096-pixel long edge. Check fine details and tile seams again after upscaling.

Manual checklist: correct route/version; complete visual description or valid multiple-image case; literal text preserved in quotes; real reference roles; integer ratio; numeric bounds; no duplicate aliases or mutually exclusive flags; no invented URL/code; no unsupported body weighting; one suffix with no stray prose. Accept commas in `--no`, preserve URL query strings and quoted literal text, and review unrecognized syntax without secretly deleting user intent.

Check placeholder semantics, not just spelling. A quoted ID argument such as `--p "YOUR_PROFILE_ID"` is still a template, while the word `profile_id` in ordinary prose or an already assigned URL query key is not. Quoted text intentionally displayed in the image remains literal. URL syntax checks never prove reachability, permissions or image content.

For user-requested batching or nonpublic work, follow the relevant branch in [workflow.md](workflow.md). The text checker does not compute permutation expansion, verify plan entitlements or prove visibility; unknown batch/visibility flags stay under review rather than being silently discarded.

## Run the offline check

Write the actual prompt into a UTF-8 text file before using the checker. Commands below assume the Skill directory is the working directory and the named file has been written. Attachment counts are declarations of real Web state, never a bypass for missing inputs.

```bash
python3 scripts/lint_prompt.py --file prompt.txt --mode v9
python3 scripts/lint_prompt.py --file prompt.txt --mode v9 --platform web --style-count 1
python3 scripts/lint_prompt.py --file prompt.txt --mode v9 --platform web --selected-version 9 --selected-resolution hd --selected-speed fast
python3 scripts/lint_prompt.py --file edit.txt --mode edit --platform web --edit-count 1
```

Use `--inspiration-count N`, `--style-count N`, `--edit-count N` and `--moodboard-count N` only for actual Web attachments/selections; count style images separately from Moodboards. For settings actually selected in Web, declare `--selected-version 9`, `--selected-resolution sd|hd` and `--selected-speed fast|relax|turbo` as applicable. Their defaults are unknown, not an asserted account state. The `--ui` switch alone invents neither model nor references. An entirely blank Web text field can be valid with two actual Inspiration images and a selected V9 model. One image still needs text; a Style Reference also needs text.

Use `--p-kind personalization|moodboard|mixed` only when explicit `--p` values are present and their actual type is known. `mixed` includes a Moodboard; it is not a way to declare uncertainty. Otherwise leave the type unspecified. These inputs are caller declarations, not observations made by the checker. Discord must use real URLs/codes in the prompt instead of declaring Web attachments. Use `--stdin` to read arbitrary prompt text safely, without interpolating user text into shell commands.

Exit 0/status `pass` means the dated offline subset passed; exit 2/status `review` needs evidence or a supported alternative; exit 1/status `blocked` requires a correction. Advice-only warnings do not necessarily block a pass. `runtime_verified` remains false for every local result. Do not clear a warning by changing the manifest to assert an unverified fact.
