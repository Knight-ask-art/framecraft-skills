# Structured QA records (optional)

`python scripts/check_record.py path/to/record.json` checks a visual evaluation record against its declared criteria. It validates IDs and types and returns `accept`, `hold`, or `reject`. Exit codes: 0 accepted, 1 rejected, 2 held, 3 invalid record. It performs no image analysis. Run from the skill root or use an absolute script path.

```json
{
  "case_id": "T01",
  "sample_id": "sample-unique-id",
  "route": "native-chatgpt",
  "model": null,
  "model_verified": false,
  "edit": false,
  "baseline_id": null,
  "criteria": [
    {"id":"count", "requirement":"Exactly six objects", "importance":"hard", "protected":false},
    {"id":"camera", "requirement":"Strict perpendicular view", "importance":"hard", "protected":false}
  ],
  "observations": [
    {"id":"count", "status":"pass", "evidence":"Six separate visible objects"},
    {"id":"camera", "status":"fail", "evidence":"Front cube face is visible"}
  ],
  "authorized_tradeoffs": []
}
```

An edit requires a real baseline ID; missing baseline or omitted observation returns hold/invalid, never acceptance. For protected criteria set `protected: true`. A protected material failure cannot be waived by an ordinary tradeoff; change the explicit contract only with user authorization and preserve the original record. Hard requirements cannot be waived by `authorized_tradeoffs`. Forbidden changes must be modeled as hard criteria (e.g., no extra text). Each observation must include localized, nonempty evidence even if unknown. A nonverified model may have a visually accepted result but is not eligible for model-specific evidence promotion. Optional criteria never override hard or protected material failure. If the user explicitly accepts a nonprotected material tradeoff, list its criterion ID. A lack of visual access is not proof of success.
