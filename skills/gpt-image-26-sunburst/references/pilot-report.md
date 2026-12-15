# Native pilot report (historical V0.1 snapshot) | 2026-12-14

This report is frozen as the V0.1 observation history. For current status read [v02-research-report.md](v02-research-report.md); old H-labels refer to the archived `evidence-registry-v01.json`.

## Provenance and limits

Five distinct images were returned by ChatGPT native image creation: four in the initial conversation and one in the targeted follow-up. Subsequent display of identical generation IDs is not counted again. The target was GPT-Image-2.6 Sunburst, but the backend model identity and final model-side prompt were not exposed in a verifiable form. No controlled isolation of context, prompt rewriting or seed was established. Use these results as exploratory native image evidence, not proof of Sunburst-specific behavior. No third-party image generation succeeded or is included. The earlier full deep-research report was not available as an input to this package; no claims are attributed to it.

The original PNG files (not retouched or reconstructed) are bundled as fixtures. `pilot-records.json` records image hashes, generation IDs, actual dimensions, visual observations, and expected gate outcomes. The order/arms correspond to the intended comparison described in the conversation, not independently verified final model inputs. Exact A/B efficacy is not established.

## Findings

| Case / intended arm | Observation | Visual gate |
|---|---|---|
| T01 A | Exactly six separated matte shapes; all six position/color/shape bindings correct. Cube and cylinder expose side walls; cone looks side-view-like. Strict overhead criterion fails. | reject |
| T01 B | Exactly six separated matte shapes; all six bindings correct. Same global projection inconsistency. | reject |
| T02 A | Four lines visually readable as requested; title, English, Chinese subtitle and numeric date in the correct order; no extraneous text. | accept |
| T02 B | Same four requested lines and order; no extraneous text. | accept |
| T04 C | New exploratory overhead image: all six positions and colors correct; projected shapes consistent with strict overhead, but cube/cylinder height and cone versus dome are not uniquely observable. | hold |

T01's generic top-down request did not produce a consistent strictly perpendicular view. Treat that as a candidate failure family worth testing with projection consequences. A normal angled product photo could be acceptable for a different user intent. The T04 follow-up visibly improves projection relative to both historical T01 outputs, but is not a matched A/B trial, and exact 3D shape identity is partly unknown. This supports further investigation, not promotion of the candidate. T02 was easy; both intended arms succeeded. Do not infer improvement from these results. `H1` in the registry indicates that the corresponding risk was explored or observed, not that its prevention technique works. All specific preventive changes remain unvalidated.

## Next empirical work

T03: local recolor from one identical base, compare target change and five other objects. T04: matched repeated overhead baseline versus explicit optical-axis and shape-silhouette constraints, following the one exploratory follow-up. T05-T14: anatomy, contact, perspective, mirrors, dense typography, multiple references, sequential edit drift, style preservation, instruction load, and framing. These are specified in benchmarks.json. T03 and T05-T14 are unexecuted image tests; T04 has one exploratory output, not a repeated controlled trial. Test each on the native route with repeated unique outputs; promote no model-specific rule without the prerequisites in benchmark-protocol.md.
