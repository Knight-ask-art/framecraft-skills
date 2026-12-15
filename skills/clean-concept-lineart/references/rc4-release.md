# V2.0 RC4 — source-registered layout fallback

## What changed

RC4 extends the actual RC3 archive. Preserve its scene contracts, history, masks, source-anchor and regression gates. No historical-best finished artwork was replaced.

After RC3's generated photo-to-line conversion returned an unrelated coast image, test a different route on the same 1536x1024 AI-generated photorealistic concrete stairwell source. This is a reviewed geometry-control workflow, not a claim of autonomous professional conversion. Do not use historical scene assets as prompt references for a new shot.

## Execute a reviewed structural layout

1. Inspect the actual source and immutable source hash. Mark essential visible occlusion, silhouette, physical joint and plane boundaries. Read `references/semantic-line-map.md` and `references/rc3-release.md`. Preserve the view, scale and framing.
2. Optionally use `scripts/source_trace.py propose` with explicitly bounded, source-bound polygon regions and permitted undirected angle families. It uses a bilateral filter and OpenCV LSD to offer candidate segments. The segments are **unreviewed**; brightness edges may be shadows or texture. Do not automatically render them. Inspect the overlay against the original. Select only physical visible boundaries; use manually reviewed polylines to complete curved forms, missing edges and junctions.
3. Create a reviewed trace JSON with `schema:1`, `source_sha256`, `size:[width,height]`, optional `anchors_sha256` and `proposals_sha256`, `anchor_roles` / reasoned `anchor_exclusions`, `strokes`, and `selected_proposals`. Each accepted stroke has unique `id`, `role` (L1/L2/L3/L4), `decision:keep`, a meaningful `evidence` note and native-coordinate `points`. A selected proposal supplies its ID instead of points. Use exact file hashes. Examples under `references/rc4/` are case-specific, not reusable image inputs.
4. Render the approved strokes to neutral PNG and optionally editable SVG. The SVG separates line-weight roles. Keep primary outlines, structure changes and secondary joints separate; do not render shadows, reflection, texture, paper or hidden edges. Visually inspect joints, perspective, occlusion, line weight and source fidelity at full size. The renderer does not infer geometry or repair incorrect annotations.
5. Use the result as a geometry-control map for an actual compatible generation/editor route when available, or provide it as a provisional structural layout if user requests such a map. If a finished professional line drawing is required, it is not sufficient to return this technical trace as final. Avoid retrying an unbound generation route just because it previously failed. For any accepted incumbent use the existing bounded local-repair and regression gate before promotion. For artistic finish use only a truly bound source or geometry control channel, not a textual promise of binding. Reject scene drift and preserve prior best.

## Example commands

Run from the skill root. Pillow and NumPy are needed for rendering; OpenCV is optional for proposals. Each output must be a new file. The example inputs are included; write outputs in a separate working directory.

```bash
python scripts/source_trace.py propose --source assets/rc3/stairwell-source.png --regions references/rc4/stairwell-regions.json --output /tmp/stairwell-proposals.json --overlay /tmp/stairwell-proposals.png
python scripts/source_trace.py render --source assets/rc3/stairwell-source.png --spec references/rc4/stairwell-trace-b.json --anchors references/rc3/stairwell-anchors.json --proposals references/rc4/stairwell-proposals.json --output /tmp/stairwell-layout.png --svg /tmp/stairwell-layout.svg
```

Use the bundled proposal file for the bundled reviewed trace because detector versions can change candidate IDs. A newly produced proposal file needs its own visual review and exact hash.

## Actual experiment

- Baseline A: raw Canny; retains light patch, concrete marks and window foliage, with missing physical edges.
- Baseline B: raw LSD segments; many discontinuities and false light edges, not suitable as a finished line drawing.
- Reviewed trace A: 78 region-bounded suggestions, 12 selected upper-rail edges; 145 total reviewed strokes including the original 45 landmark polylines and supplemental manual annotation. Source framing retained, 1536x1024. No generative image editor invoked.
- Reviewed trace B: revise rear railing as paired visible borders that terminate at post faces, and reduce overlapping background/rail strokes. 155 reviewed strokes; source and trace A remain immutable. B is preferred as a provisional *control* map after inspection, not a promoted historical-best finished artwork. The geometry is still simplified, several joins approximate, with a rigid technical finish and omitted foliage. No production-grade visual verdict.
- Both trace variants support the original 45 anchors (100% by construction within the configured tolerance). This is only an internal consistency check, not independent evidence of real-world geometry accuracy. Neutral RGB is exact; normal antialiasing remains. See receipts and measured pixel statistics under `references/rc4/`.
- 100 code tests passed, including 14 new trace tests; these cover input identity, required review, bounded coordinates, explicit candidate binding, reproducibility, native size, neutral output and SVG grouping.

## Release state

The deterministic structural control route works for this single synthetic architectural photo. It requires review/annotation, and does not establish automatic conversion, natural scene generalization, autonomous local structure repair, successful reference-conditioned generative finishing, or two-light relighting. No external paid API used. Retain RC status and preserve historical best samples. Do not advertise production readiness or guaranteed quality.
