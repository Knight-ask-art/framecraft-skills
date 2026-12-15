# Tool adapters

Check the live tool contract at use time. This file records the capabilities used during v2.1 development, not a guarantee about every provider version.

## Built-in image generation

Use a nonempty explicit prompt. For new images omit both reference-selection mechanisms. For local-file edits inspect every target/reference image, then pass actual paths in referenced_image_paths. If an image lacks a local path, use the smallest supported num_last_images_to_include that includes all required images. Never provide both mechanisms. If neither can identify all inputs, obtain the missing image instead of describing a substitute.

The observed adapter accepts prompt, referenced_image_paths, num_last_images_to_include, and transparent_background. It does not expose a typed depth/normal ControlNet, native binary-mask parameter, seed, or exact-size parameter. Aspect in the prompt is an instruction, not a guaranteed output size.

Supported actual routes:

- Text-only direct generation.
- Original-image semantic conversion through an actual image attachment.
- Source plus a reviewed aligned visual structure guide, both genuinely attached.
- Source plus a reviewed line-finish reference, both genuinely attached with distinct source/style roles. This is semantic reference conditioning, not spatial ControlNet.
- Full-frame edit candidates with explicitly preserved invariants, requiring later comparison.

Unsupported claims:

- Pixel-locked local inpainting merely because the prompt says “change only.”
- Depth/normal/control injection through invented JSON fields.
- Exact seed replication when no seed was returned.
- “Fresh session” isolation without a tool feature that provides it.
- An image-conditioning success established only by a source file hash.

Save the exact request and output identity. The file hash verifies identity, not whether the model obeyed the image. Compare the actual result visually.

## Midjourney

Provide a prompt when that is the user's requested destination. Verify current official version and parameter syntax before specifying a version. Do not inherit the initial draft's hard-coded version number as a fact. Use image-reference mode for inspiration only; source-preserving editing requires an actual supported editor. Treat seed and image-weight behavior as model-specific, not a geometry lock.

Keep scene, camera, physical construction, and selected line language ahead of short exclusions. Do not paste a long list of contradictory negatives or unsupported flags.

## ComfyUI / RunningHub / other control workflows

Use this route only when execution is available and the actual graph is known. Record workflow/node versions, checkpoint identities, source crop, preprocessing resolution, map convention, sampler/settings, seed when exposed, masks, and returned outputs.

A useful optional graph is: source → selected aligned evidence maps → compatible conditioning → semantic drawing → mask-aware local edit when needed → review. Add a node only to resolve a concrete defect. Verify that no unused map is described as an executed input. No executable external graph or downloaded model weights are included in the built-in adapter.

Respect the user's existing tool choice and spending authorization. Do not switch to an API/CLI or charge a separate service merely to bypass a failed built-in image edit.

## Invocation diagnosis

If the output repeats an old scene, first inspect the actual request: prompt content, attached paths, reference-selection arguments, endpoint, and output receipt. Do not diagnose “context pollution” without evidence. If the arguments were valid but the image drifted, record a model failure and reject it.
