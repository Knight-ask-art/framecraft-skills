# Model and tool contract | v0.2.1

Target only GPT-Image-2.6 Sunburst. The official API model identifier is `gpt-image-2.6-sunburst` (S01, verified public documentation on 2026-12-14; see `sources.json`). It is positioned for detailed image generation and editing. This does **not** establish that ChatGPT's native creation backend is that exact model. The actual backend and final submitted prompt were unverified in all nine archived native outputs.

| Route | Action |
|---|---|
| Native tool explicitly identifies target | Use when image requested; record exact exposed identity and provenance. |
| Native tool available but backend identity hidden | User authorized native workflow; use, record unknown model, no Sunburst-specific validation. |
| Native tool explicitly identifies a different model | Do not silently substitute or claim target execution; explain limitation. |
| Native unavailable | Provide copy-ready intended prompt, critique or test plan as useful; no claim of generation. |
| Prompt-only/review-only | Do not generate. |

Official API guidance S02/S03: `complexity` controls planning (low/medium/high) and is separate from rendering `quality` (auto/low/medium/high/xhigh/max); higher complexity can also bring unintended changes. Image API supports markup-guided edits and additional formats as documented. Treat those as API-specific features, not native ChatGPT parameters. Do not spend external credits or switch to external services. Do not assert availability of seeds, `negative_prompt`, CFG, masks, fixed resolution, markup, hidden prompt rewriting, or pixel locks unless exposed and documented in the actual authorized interface. Do not claim that text instructions set actual API fields. Omit unexposed settings, note them unknown in research.

Use native region selection or reference binding only if supported. A mask or prompt does not guarantee unchanged pixels. For strict preservation inspect the actual image and protected regions; if bytes or baseline are missing, hold. A separate deterministic compositing operation is not the same as native model editing and must be disclosed and authorized.

Verify sources separately from experiment records. A public model name, image tool label, image metadata label, requested prompt or generated report does not establish backend identity, settings or efficacy. Community reports are leads, not verified facts. Read [execution-integrity.md](execution-integrity.md) for task/result gate and [benchmark-protocol.md](benchmark-protocol.md) for experimental limitations.
