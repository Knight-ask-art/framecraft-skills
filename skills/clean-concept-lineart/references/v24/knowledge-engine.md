# V2.4 visual knowledge engine

## Status and responsibilities

This is a local research seed library, not a pretrained model, embedding service, licensed professional artwork dataset, or validated production generator. Its actual retrieval is scene/category plus normalized English/Chinese tags. Use existing source images and reviewed drawings as visual evidence, never as training claims. The engine has no network or paid dependencies (Pillow is used only to inspect asset identity). It generates no line art.

The six logical collections are finish drawings, paired examples, structural evidence and rules, local stroke crops, failure evidence, and immutable historical incumbents. `catalog.json` is the image index; `structure-cards.json` is the separately searchable rules index; `source-intake.json` is a queue of external leads, not bundled assets. An image can have multiple roles without counting twice. Duplicate pixels are canonicalized even when old paths differ; all original files are retained. A crop from a pair does not count as an independent example. Project-internal research use does not imply a license to redistribute external source material.

## Workflow

1. Analyze the actual current target. Lock scene, camera, crop, physical relationships and landmarks; choose one of `natural`, `architecture`, `interior`, `industrial` and explicit tags. For mixed scenes use the dominant structural problem or query separately, then keep a small coherent selection. Avoid reference-scene geometry leakage.
2. Retrieve. The default returns matched rules, source-only review references, diagnosis notes and same-case incumbents (if any); no provisional finish or pair images are returned unless `--research` is set. The output is assistant-facing: do not send JSON, failure notes as images, or archive boards to an image generator. Select no more than six rules and inspect actual source/references when needed.
3. For normal tasks, incorporate structural rules into the current scene prompt, choose the least complex supported generator. This is knowledge-informed prompting, not evidence of visual RAG. The original target is the only geometry source. For original generation, choose a coherent scene or review a synthetic source if needed. For repairs, use the strict case gate and actual incumbent, not this conversion planner.
4. For a requested visual experiment, first retrieve with `--research`; review the exact ordered images and quality limitations. Preflight the actual generator adapter and require reliable discrete selection and isolation. Do not automatically attach selected assets. Use the fixed V2.3 core prompt and arm roles; stop if a real capability is missing. Separate A, B, C, D; a text-only distilled pair is a different T arm, not C. There is no requirement to make a call merely to fill a matrix.
5. Record actual call, input and output identities, actual available arguments, seed/model if exposed, visual review and independent comparison. The current source-only failures remain blocked from reuse. Strict V2.1 gate remains the only route to same-case promotion. The knowledge catalog is not a quality gate.

## Commands

Run from the skill directory; paths below are actual bundled assets. Use `python` or `python3` with Pillow installed. If code execution is unavailable, read the JSON indices and apply the same role filters manually; label as manual retrieval, never claim script execution.

```bash
python scripts/visual_kb.py validate
python scripts/visual_kb.py retrieve --scene natural --case canyon-test --family canyon --tags rock strata fracture overhang dry-channel --target assets/v23/inputs/canyon-target.png --research
python scripts/visual_kb.py plan --scene natural --case canyon-test --family canyon --tags rock strata fracture overhang --target assets/v23/inputs/canyon-target.png --research --arm C
```

The last command intentionally returns blocked (exit 2) without explicit real capability. `--capacity N --explicit-binding --isolated` are assertions of an observed adapter's capabilities, not capabilities supplied by this script. A successful plan is `ready-for-actual-preflight-not-executed`, with `execution_claim: false` and `reference_binding_verified: false`. The planner exports candidate paths and hashes, never issues requests. Do not use test-only capability assertions to claim runtime support.

## Intake and growth

Never bulk-add search thumbnails, uncertain license material, or visually impressive images with shading. Keep intake staging separate from the active catalog. For each candidate, record creator/source URL or internal run ID, usage permission/limitations, full-resolution bytes, file hash and decoded pixel hash, scene family, scene tags, allowed role, inspection notes, and evidence of acceptance. Review full image and at least three native regions. Explicitly classify source-only, style-only, pair, crop, failure, incumbent or held-out target. External real photographs and technical drawings teach structure; they are not automatically professional line-art references. Verify rights at the individual asset page. Do not count inaccessible/download-failed materials as assets.

- Pair: establish same scene, same camera/crop, aligned correspondence, compatible dimensions and actual transformation, not just matching category. Inspect geometry, occlusion, useful line selection, lighting neutrality, detail and fidelity. Reject source redesign. This seed has one **synthetic provisional pair**, not artist ground truth. The current validator permits research-only pairs; a future audited schema revision must support accepted professional pairs explicitly, with review and rights evidence. Do not change a label to bypass that process.
- Crop: store exact parent and native coordinates; compare decoded crop pixels, no enlargement/retouching. Never derive a positive crop from a rejected image. Same family exclusion applies to the whole parent and crops.
- Rejected: preserve real output and deny hashes, including decoded RGB identity to prevent metadata-only re-encoding. Related duplicate or perceptually similar redraws need visual inspection. Never delete a rejection to admit a reference.
- Historical best: consult the actual case state, not a cached catalog note, for every promotion/repair. A provisional incumbent is not a production gold reference. Keep immutable source, previous best and strict evidence receipts. Update an index only after the existing gate records an authorized decision; a KB update never modifies old case state. A later actual passed reference requires a separate documented review for transferable quality/usage rights.
- Holdout: assign family IDs before evaluation, exclude target families and derivatives from positive retrieval. A new filename does not make independent data. Benchmark assets and results remain disjoint from active demonstrations. The seed holdout is the canyon family. Rules from previous failures may inform design but cannot be used to claim an untouched test; use new held-out cases for generalization.

For an internal expansion, edit the staged index and run `validate` before replacing the active index; retain original catalog, hashes and review records. Avoid cross-case or external writeback unless authorized. The current seed has no automatic intake/promote operation, no vector embedding backend, and no self-modification. Plan future schema changes only once actual reviewed assets are available.

## Evidence separation

Mechanical validation proves file identity, role/duplicate filtering and explicit input planning. It does not prove reference conditioning, good line quality, professional provenance, image alignment, perceptual identity, or increased stability. Evaluate A/B/C/D on at least three independent attempts per relevant scene after adapter feasibility; use fresh held-outs across scene types; compare source and same-case best, then run two actual relighting passes before asserting production reliability. The same-case strict gate vetoes any worse/uncertain dimension. Do not score nonexistent images.
