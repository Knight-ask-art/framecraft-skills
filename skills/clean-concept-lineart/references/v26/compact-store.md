# V2.6 compact knowledge store

## What is installed

- Retain all 60 authored knowledge cards, 23 indexed original image records, 13 diagnosis-only records, original byte/pixel hashes, provenance, family exclusions, mode rules, all gates, and the one provisional synthetic pair record. Keep the six selected reference review proxies separately keyed by original ID. No new professional visual pair has been acquired or accepted. No trained weights, embedding index, or external paid service is included.
- Keep `references/v24/structure-cards.json`, `references/v25/layout-cards.json`, and the catalog in compact JSON; their parsed content is unchanged. Read the rules selected by the mode and current tags, not all history. Existing archived research documentation is retained as text for context; its old asset paths are not live files. The only default local image assets are the six WebP review previews plus UI icon.
- The six previews are review-only. Full-frame images are resized to a maximum edge of 1024 pixels; photo/source proxies use WebP quality 85, drawing proxies use lossless WebP *after* resize, and the 520x340 stroke crop is retained at native resolution with lossless WebP. These are not full-resolution evidence. Do not use the compressed proxies as source, repair base, exact pairing, final linework or promotion evidence. Never silently substitute them for archived originals. Consult their known limitations and rights before any visual use.
- The separate `V2.5-research-archive.zip` is byte-identical to the V2.5 installation bundle; it preserves every original research file and old executable test. Do not install this as the V2.6 runtime. Store it locally or in an authorized project folder. The skill does not automatically fetch archives from another session, the user's library, the web or a third party. The user must provide the archive (or exact matching original) if an operation requires it. No original is deleted from the archive.

## Everyday use

```bash
python scripts/compact_store.py status
python scripts/layout_kb.py validate
python scripts/layout_kb.py retrieve --mode environment --setting natural --case new-ravine --family new-ravine --tags rock strata fracture depth
python scripts/layout_kb.py retrieve --mode character --setting none --case new-walk --family new-walk --tags walk pose balance placement
python scripts/layout_kb.py retrieve --mode scene --setting architecture --case new-court --family new-court --tags stairs placement support scale interaction
```

A compact validation verifies the pinned catalog and present preview/original identities; it does not re-read absent original pixels. Full archive validation occurs when all originals are present. `original_availability: archive-only` means an original cannot be used now. `review_preview` is only a review aid. `generation_inputs` remains empty for knowledge retrieval. The actual visual adapter must prove reference binding; absence of a real attachment is not a successful conversion. The current character and scene rules are text-only knowledge, not visual pairs.

## Restore on demand

Use the exact archive path, not an assumed path from earlier chat. Restore only the required original by catalog ID. For a pair restore the before, after and detail individually as needed. The archive hash and selected original bytes are verified; conflicting files or changed states are never overwritten.

```bash
python scripts/compact_store.py restore --archive /path/V2.5-research-archive.zip --asset limestone-finish
python scripts/compact_store.py restore --archive /path/V2.5-research-archive.zip --asset limestone-source --asset limestone-finish --asset rock-stroke
```

This restores verified original files to their existing skill-relative paths. If the installed directory is read-only, copy the runtime into a writable project folder before restoring. If the archive cannot be accessed, skip the visual research arm, or perform a clearly labelled independent rules-only creation. No strict source conversion, repair, historical comparison or visual control claim without the exact required input. The V2.3 A/B/C/D planner blocks missing original reference files, even if compressed previews are present and user claims the adapter can bind them.

For an archived case, restore the entire state and all snapshots to a dedicated workspace before continuing; do not initialize a different case merely to bypass the prior incumbent.

```bash
python scripts/compact_store.py restore --archive /path/V2.5-research-archive.zip --case canal-env01 --workspace /path/environment-project
```

The three archived cases are canal-env01, coast-env04, workshop-env02. Keep the original environment gate and exact state; do not mix them into the character/scene workspace. New independent cases do not need the archive. Rejected image hashes remain live even if the rejected originals are absent. Guards reject exact copies and decoded-pixel aliases; they cannot detect every resampled or visually similar redraw. Continue actual visual review. Preview images are blocked as source/base/candidate, including re-encoded exact decoded copies. Do not add failures as visual knowledge. Existing archived case IDs cannot be newly initialized without their states.

## Research-only validation

`restore --all` restores all original evidence into a disposable writable copy, never the everyday installed skill. It is needed for old asset-dependent regression tests. Run `python -m unittest discover -s scripts -p 'test_*.py'` after restoring the whole archive to that disposable copy. For everyday compact regression, run `python -m unittest discover -s scripts -p 'test_compact_v26.py'`. For a real future knowledge intake, update the full validated catalog in a research workspace, re-review rights/visual quality, update archive, manifest and preview identities, and then rebuild the small runtime; do not bypass the pinned index by editing quality flags.

V2.6 changes packaging, retrieval availability and identity guards, not image-generation model weights or professional drawing quality. Any claim of visual improvement requires actual new images and comparisons. No generation or promotion was performed in this packaging revision.
