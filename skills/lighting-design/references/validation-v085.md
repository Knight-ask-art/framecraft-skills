# Historical v0.8.5 validation and release scope

Historical record only. Current commands and results are in `validation-v086.md`; the old example approval files were regenerated for v0.8.6.

This release implements a single native knowledge engine, not a compatibility layer. All 109 earlier tone/material/state records are mapped into current knowledge IDs; earlier catalog files, selection path, 1.0 exporter and migration command are removed. The current graph/session structures and independent Handoff 2.0 RC1 remain interfaces used by the current engine. Previous visual evidence is retained only as historical evidence, not a validated recipe or model input.

## Catalog and code

262 entries across seven domains: light 44, appearance 58, material 101, filter 23, medium 11, perception 13, transfer 12. 21 source records, 10 candidate combinations (unvalidated). Catalog source SHA-256: `40916d66c4f93d5d1603305f6963ffbf0b14ef1b82a8835aeb3876299c9911a7`. Schema/semantic validation and the migration audit passed. Local tests use Python and jsonschema; optional pixel tools also use Pillow/NumPy. Test count describes the current test suite, not legacy API compatibility or actual image quality. 455 tests passed after replacing a stale version assertion, including 99 tests in `test_visual_knowledge.py` (catalog, retrieval, resolution, scope, conflict, lock, integration). Re-run:

```sh
python scripts/knowledge_base.py validate-catalog
python -m unittest discover -s scripts -p 'test_*.py'
```

## Reproducible design fixtures

`assets/knowledge-examples/summary.json` reports four actual synthetic plan/compile checks. Each contains a base graph, selection, approval, validated handoff and prepared text. Reproduce from skill root (use a new output directory):

```sh
python scripts/knowledge_base.py apply assets/knowledge-examples/highkey-ceramic/graph.json assets/knowledge-examples/highkey-ceramic/selection.json assets/knowledge-examples/highkey-ceramic/approval.json > reviewed-graph.json
python scripts/model_handoff_v2.py export reviewed-graph.json handoff-output --scene-only
python scripts/handoff_contract.py validate handoff-output/handoff.json
```

| Case | Approved knowledge relations | Handoff optical/other obligations | Actual images |
|---|---:|---:|---|
| High-key ceramic | 11 | 25 | not generated |
| Monochrome ink | 4 | 12 | not generated |
| Authorized optical diffusion simulation | 2 | 16 | not generated |
| Mixed-source wet glass/steel/asphalt | 16 | 28 | not generated |

Do not use any fixture as a default visual style. The selected conditions were explicitly authored for the synthetic case; no observations of returned pixels were made. Actual rendering, editing, graded-pixel verification, closed-model adaptation and perceptual generalization remain untested. No generation or provider charges occurred. No numerical physical renderer, proprietary LUT reconstruction, actual color-managed transform, or proof of exact optical filter use is included. For controlled visual acceptance, establish same-case baseline, verified model input, locked subject/medium/geometry, ablations and blind review; reject degraded results rather than promoting them. Recipe status remains `candidate_unvalidated`.

## Research limitations

The completed research report and actual v0.8.4-rc1 baseline informed the implementation. The three separate draft attachment files named by the report were not available in the implementation working directory; the schema, taxonomy and entries were authored from report text, selected source checks and the real baseline rather than claiming exact import. Source records distinguish scientific/standard, public vendor documentation, professional interpretation and local design rules. Public access is not a redistribution license; no third-party source documents or proprietary LUT assets are bundled. Artistic-medium source coverage is less extensive than optical/material sources. Actual images are needed to confirm effectiveness.
