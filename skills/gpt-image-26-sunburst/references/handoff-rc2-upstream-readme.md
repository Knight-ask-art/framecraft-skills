# Light–Color Handoff 2.0 RC2 — reliability reference revision

Independent Python checker, JSON schemas and synthetic fixtures. Wire protocol remains 2.0. No model adapter, image generation or automatic visual assessment. Changes: verify native control method and spatial asset/region binding; reject unsupported exact guarantees and undifferentiated semantic coverage; require the sealed comparison baseline and matching local bytes for eligibility. Read references/model-handoff-v084.md for the complete contract. The optical exporter belongs to Lighting & Color Design v0.8.7, not this standalone kit.

Install dependencies from requirements.txt. From this directory:

```sh
python scripts/handoff_contract.py validate assets/handoff-v2/examples/handoff.json
python scripts/handoff_contract.py check-compile assets/handoff-v2/examples/handoff.json assets/handoff-v2/examples/capability.json assets/handoff-v2/examples/compile.json --text assets/handoff-v2/examples/compiled.txt
python scripts/handoff_contract.py check-execution assets/handoff-v2/examples/handoff.json assets/handoff-v2/examples/capability.json assets/handoff-v2/examples/compile.json assets/handoff-v2/examples/not-submitted.json --text assets/handoff-v2/examples/compiled.txt
```

Examples are synthetic records, not actual provider compatibility or visual validation. Replace with real independently verified model-specific evidence. No comparison image is model input. A declared pass does not establish actual execution or visual quality.
