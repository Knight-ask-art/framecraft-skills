# Engine adaptation and second pass

Use the shot contract and chosen architecture. The prompt describes the desired output; the actual tool must support required conditioning, masks, aspect ratio or other controls. Do not guess versions, endpoint schemas or flags. If exact pixel dimensions are not supported, use the nearest available aspect only with disclosure; an exact-aspect test is invalid if it differs materially. Never silently change the source crop.

## Natural-language image engines (including GPT Image)

Use concise prose in order: unoccupied environment and camera, spatial landmarks and connections, structural line treatment, hard exclusions. Attach the actual input for conversion or repair via the supported interface. Use one image per test unless alternatives are requested. Ask for neutral white interiors, no tones or reflections, and a standalone layout; avoid style names that attract unrelated motifs. Verify the actual output and whether a reference edit really occurred.

## Midjourney

Write the same scene-focused prompt. Include supported aspect/negative/style controls only after confirming the selected version and interface. Do not assume Midjourney V9 or any particular parameter is available. A style reference is not a geometry lock; use supported image/edit controls for source-based work. Explicitly identify the required source and inspect drift.

## Flux and related diffusion engines

Use the checkpoint/endpoint's documented prompt and image-conditioning fields. Some versions do not support a separate negative prompt; express scope and finish in positive natural language plus concise exclusions where supported. Keep seed and size fixed for controlled tests if exposed. Do not assume img2img, ControlNet, LoRA, edit or mask support across all endpoints.

## ControlNet / line and depth controls

A line-art preprocessor or edge detector may provide a candidate control map, but it can capture lighting, reflection and texture noise. Clean semantically and verify foreground/background edges. Prefer supported depth/normal/blockout inputs when exact geometry matters and actual data are available. Check model-specific format, conditioning polarity, resize/crop and control compatibility; do not claim a fixed weight or guarantee fidelity. Record actual inputs and settings. Do not use this workflow as a substitute for a requested standalone image.

## Optional second-pass prompt

> Use the attached accepted layout as the structural reference. Keep the camera, framing, landmarks, dimensions, foreground/midground/background overlap and unoccupied scene unchanged. Render [materials and color palette] under [direction, softness and color of light] with [atmosphere and film grade]. Resolve the black guide strokes into physical edges for photorealistic rendering, or retain them only if the requested style calls for outlines. Do not introduce figures or alter the architecture. Verify the result against the layout.

A successful line-art output is not automatically a successful color/relight conditioning test. Inspect the actual second pass if performed and report separately.

## Natural-scene input isolation (RC6)

When the interface supports genuinely independent requests without prior images, use that capability for a new scene. Verify actual output; a correct brief cannot prove tool isolation. For a natural rock shot use camera and major terrain masses first, then visible bedding, plane breaks and necessary physical fractures. Explicitly keep recess surfaces white, described by geometric edges rather than tonal hatching. Do not include unrelated examples or QA reports in the generation input. See [RC6](rc6-release.md).
