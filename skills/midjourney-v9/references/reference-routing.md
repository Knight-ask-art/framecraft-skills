# Reference roles and continuity

Assign each real image a role before compiling. These roles describe intended influence, not guaranteed isolation of attributes inside the renderer.

## Attachment decision

| Intended contribution | MJ attachment | Text to write | Control |
| --- | --- | --- | --- |
| Broad subject, layout or palette inspiration | Use for inspiration / leading URL(s) in Discord | Describe the complete new result | `--iw`, shared inspiration strength |
| Mark-making, medium, palette, light treatment | Styles / `--sref` | Describe content; add compatible style terms only | `--sw`; documented individual style mixing |
| Same identifiable character, product or source scene | Edit with prompt / `--edit` | State the change and identity/geometry to preserve | Edit references; no `--cref`/`--oref` substitution |
| Moodboard | Styles / `--p` with the real board ID or code | Describe content and intended aesthetic | Stylize; incompatible with `--sw` and `--sv` |
| Personalization taste profile | Personalization / `--p` | Describe content and intended aesthetic | Selected profile; bare `--p` uses the account default |
| Original or accepted comparison image | Evaluation only unless deliberately selected as input | Do not automatically inject it as an attachment | No hidden model input |

Web uploads currently default to editing. Select inspiration deliberately; use Styles for aesthetics. For local changes, select the region in the actual editing interface and describe the change. Older documentation may say Editor/Quick Edit; follow current visible action names rather than inventing click locations.

The shared `--p` spelling does not make a Moodboard the same as a Personalization profile. Record its type only when known from the user or actual UI. If an explicit `--p` value has unknown type and the prompt also uses `--sw` or `--sv`, review the combination; do not guess from the ID's appearance. A known Moodboard conflicts with either control even when a separate Style Reference is also present. Bare `--p` alone does not establish a Moodboard conflict.

Individual style-image weighting is documented as Web Styles sliders and Discord `URL::weight` syntax. Typed weighted URLs on Web remain unverified in this snapshot; do not promise that copying the Discord suffix has the same result.

## Bind references without fabricating them

Record only necessary fields internally: ordinal/name, actual source, role, attributes to adopt, attributes to ignore. If an image cannot be inspected, work from the user's description and say visual analysis was not performed. Obtain an actual source when the current action needs identity inspection or submission. If the user only wants edit wording before a later upload, write the requested change now without pretending to have observed the source.

- Web: use actual uploaded assets. Text can be copy-ready **after the stated attachment step**, without a fake URL.
- Discord: use supplied public image URLs with correct roles. Chat attachment IDs and `sandbox:` paths are not image URLs for MJ.
- Do not upload private images to an unrelated public host merely to obtain URLs. Offer the official Web attachment path.
- Count all edit references, including the primary source; up to four edit references are documented. Do not count a style image as an edit reference unless actually used in both roles. Mixed-role interface limits still require confirmation.
- If more than four edit references are essential, select the most informative or propose a clearly labeled composite sheet. Do not silently omit one or guarantee that a composite prevents attribute mixing.
- Style Reference always needs text. Inspiration can use one image plus text, or multiple images without text; descriptive text is preferable when constraints matter.

The text checker's `edit` mode validates written edit instructions and their submission prerequisites. Current Select, Reframe and Add UI actions can also be used without written instructions. Those action-only edits are outside this checker; do not invent a prompt just to satisfy its text requirement. See [Modifying](https://docs.midjourney.com/hc/en-us/articles/33329329805581-Modifying-Your-Creations).

## Match a reference intelligently

Extract medium, crop/viewpoint, shape language, line behavior, light direction/softness, palette, materials and distinctive details. Separate these from subject identity. “只学画风” does not mean copying the person, pose or objects. For the same person, use the edit route and inspect identity after generation; style guidance alone is insufficient.

For a palette-only reference that also depicts another character, do not promise that attaching it will isolate color perfectly. If identity contamination is unacceptable, use a color swatch derived from the real reference rather than its full subject; do not invent color codes without seeing the source. Keep the original art medium anchored in the identity/edit source. This is a workflow tactic, not an official isolation control.

Start with one adequate reference. Add another only for a missing contribution. Resolve conflicting lights, camera angles or outfit versions before prompting. Do not average incompatible hard requirements into an unwanted compromise.

## Cross-dimensional frames

Never upload a pure 2D or anime character image as global Styles / `--sref` for a mixed-media frame. It can pull the photographed person into anime too. If global style guidance is essential, use only an approved frame that already shows both media together.

- **A · One pass.** Use V9 generation when identity is flexible, the zones are distinct and contact is simple. Name the medium on each side, then describe the shared light and contact once.
- **B · Two steps.** If both sides turn photographic or both turn illustrated, switch immediately. Start at step 2 if an approved plate already fits.
  1. Keep the accepted side, whether illustrated or photographic. Create a plate only if missing. Match the actual setting and light. For example, a photographic plate might show an empty seat with sun patches across a table.
  2. Open the accepted plate in Web V8.2 Edit Model. Use Select on the empty space and only the small area of tabletop or page affected by contact. Keep the approved face outside the selection. Omit `--v 9` from the edit instruction. Adapt to the actual light, for example “Seat a softly modeled 2.5D illustrated reader here. Continue the window light and leaf pattern across the sleeve. Rest the cuff on the page and cast its shadow in the same direction as the book’s. Preserve the photographed person and room.”
  3. Only if the result still looks pasted on, repair just the seams (cuff shadow, hair shadow, contact indentation on the desk pad). Do not redraw approved faces. Compare unselected areas with the plate.
- **C · Pixel lock.** If the background outside the agreed mask must remain pixel-identical, composite a separate character layer with a real mask over the original plate. Include contact shadows only where permitted and verify unchanged pixels outside the mask. A generative selection cannot guarantee this.

## Character and product series

| Shared invariant | Per-image change |
| --- | --- |
| Character silhouette, proportions, facial landmarks, hair, outfit seams, palette, medium | View, pose, expression, scene or lighting requested for this shot |
| Product geometry, dimensions, material, cap/handle, branding, label text | Placement, background, camera and reflections |
| Poster typography and visual system | Headline, image content, composition |

Use actual identity/product references with Edit Model for continuity-critical shots. A seed is an experiment control, not a stored face or geometry. State the shared specification once in the plan and compile relevant invariants per shot; avoid appending all prior corrections indefinitely.

For front/side/back sheets, request matched scale, aligned feet, separate views, coherent orthographic-like perspective and unchanged clothing. Hidden back design is an inference unless supplied. If a single sheet mixes attributes, derive individual views from the accepted source and arrange them with a suitable layout tool when authorized. Preserve the original drawing medium.

## Multi-skill adapter

Use the existing photography, skin or lighting skills only when relevant and available. They are optional. Accept semantic fields rather than tool-specific suffixes:

- `identity_anchor`: who must remain consistent, only when identity matters.
- `edit_source`: the actual image to modify; associate human edits with the same identity anchor.
- `reference_source`: subject, composition, lighting, material, style or environment guide.
- `style_intent.medium`: user-selected photo, drawing, painting or mixed medium.
- `locked_fields` / `claims`: preserve explicit properties and reconcile competing light/camera/material descriptions.
- O/B/C: comparison evidence, independent of generation inputs.

Compile one scene, one illumination plan, one MJ suffix. Skin response follows scene illumination; light color does not redefine intrinsic skin color. Photography must not invent identity or override a drawing brief. Do not claim another skill was invoked merely because its wording was imitated.

Official basis: [Inspiration](https://docs.midjourney.com/hc/en-us/articles/32040250122381-Inspiration-Images), [Style Reference](https://docs.midjourney.com/hc/en-us/articles/32180011136653-Style-Reference), [Edit Model](https://docs.midjourney.com/hc/en-us/articles/48495453462797-Edit-Model), [Moodboards](https://docs.midjourney.com/hc/en-us/articles/39193335040013-Moodboards), [Personalization](https://docs.midjourney.com/hc/en-us/articles/32433330574221-Personalization), [Seeds](https://docs.midjourney.com/hc/en-us/articles/32604356340877-Seeds). Checked 2026-12-14. Continuity tactics are workflow recommendations, not measured guarantees.
