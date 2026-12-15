# Prompt compiler and intent contract

Use the V0.2 [risk-routing.md](risk-routing.md) and [execution-integrity.md](execution-integrity.md) first. All candidate guard wording remains E0–E2; do not present it as a validated model-specific intervention. Keep study/report metadata separate from actual visual instructions.

## Build a compact contract

- Deliverable: requested image or prompt, medium, composition, output format if supported.
- Hard: every explicit count, attribute, literal string, exclusion, identity, edit constraint, camera requirement. Include an observable test for each. Preserve instructions verbatim where exactness matters.
- Flexible: broad mood or preferences that may vary. Delegated: unspecified color, lens, arrangement, texture, etc. Do not turn these into hard rules.
- Reference roles: source/base, identity, pose, palette, composition, style, material, or other role. A single image can supply several roles only if intended.
- Forbidden: unwanted elements and changes explicitly requested, plus objectively inconsistent artifacts if relevant. Avoid arbitrary exclusions.
- Uncertainty: any irreconcilable conflicts, unsupported controls, hidden details, ambiguous terms, or insufficient references. Use a reasonable interpretation when low-impact; ask a concise question only for material ambiguity.

## Compile in order

1. Subject, medium, composition, goal.
2. Entity bindings and relations where needed. Group each subject with its own properties.
3. Camera, framing, observable spatial/physical constraints. Express the visual consequence of a strict camera view only when it matters; do not overconstrain normal stylized scenes.
4. Reference role and preservation boundary (when applicable).
5. Literal artwork text and layout (when applicable).
6. Minimal specific exclusions or preservation constraints. Do not add a universal negative prompt, generic quality slogans, arbitrary camera metadata, or multiple style adjectives that fight one another.

For edits, switch order: base -> change target -> allowed delta -> protected elements -> local boundary -> acceptance. For simple tasks use a short natural-language prompt; use enumerated slots only when complexity warrants it. Structure is a candidate approach, not proven better.

## Conflict checks before generation

| Conflict | Resolution |
|---|---|
| exact top-down with visible front-facing side walls of upright objects | If strict top-down is user intent, describe only top-facing surfaces and appropriate projection. If side walls matter, clarify angled view. |
| whole object visible and tight crop | Preserve hard requirement; clarify only if both are mandatory. |
| exact identity and a contradictory reference face | Assign explicit roles; do not blend identities. |
| exact text and paraphrased or translated text | Copy original literal; separate directions from printable content. |
| preserve all pixels and change an object affecting adjacent shadow/reflection | Explain realistic affected area; keep unrelated content protected. |
| flat line art and dramatic shading | Respect specified medium; remove contradictory stylistic defaults. |
| realistic camera and impossible optical behavior | Flag when realism is required; if intentionally surreal, preserve user intent. |

## Example: observed pilot geometry failure

A generic overhead phrase was insufficient in two native pilot samples. Candidate corrective prompt (not validated):

"A studio product photograph on white, exactly six upright matte solids on the same horizontal surface. Camera directly above, optical axis perpendicular to the surface, orthographic-style projection. Two rows of three. Top left red cube, top center blue sphere, top right green cylinder; bottom left yellow cone, bottom center purple torus, bottom right orange square pyramid. Cube shows only its square top face; cylinder is a circle without a visible side wall; upright cone has a circular outline and centered apex; pyramid has four triangular top-view facets meeting at the center. All objects are separated and fully visible; no labels or additional objects."

This candidate changes camera specification and shape consequences. It must be tested against an equivalent baseline. A physically correct top-view cone may resemble a circle; if shape recognizability from a side is essential, clarify the view rather than invent an impossible projection.

## Prompt output

Prompt-only: return the prompt, optionally a concise note about any material assumption. For an actual image: send the prompt and appropriate native tool inputs, do not add prompt code unless requested. For QA: report visual evidence separately from the prompt. Never instruct the image model to draw QA tables, object IDs, or metadata unless the user actually requested those elements.

## v0.2.1 architecture lab

For explicit research, read [v021-architecture-lab.md](v021-architecture-lab.md) and use the reviewed intent contract and optional `execution_contract.py` compiler. The six architectures are candidates, not a default ranking. Ordinary tasks remain concise and risk-routed. A deterministic clause match is not a semantic or image-quality certificate. Do not send internal manifests, labels, research scores or release notes as visual content.
