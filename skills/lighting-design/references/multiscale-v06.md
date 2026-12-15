# Multi-scale evidence v0.6

Measure actual display images, not physical lighting. Requires Pillow and NumPy. Use reviewed image regions with normalized boxes or actual aligned grayscale masks, as documented in `pixel-evidence.md`. For a complex case choose corresponding *roles* independently on reference and candidate; a receiving plane, its shadow, a local highlight and its surround are distinct. A mask containing only an attractive bright pixel is not a valid receiver ROI. Freeze role definitions, comparable checks and case-specific tolerances before a new generation; record changes in selection and reasons. A retrospective comparison of older outputs is diagnostic only.

## Measurement and comparison

```sh
python scripts/multiscale_evidence.py measure reference.webp --regions source-rois.json > source.json
python scripts/multiscale_evidence.py measure candidate.png --regions target-rois.json > candidate.json
python scripts/multiscale_evidence.py compare source.json candidate.json checks.json > audit.json
python scripts/multiscale_evidence.py audit reference.webp candidate.png checks.json --source-regions source-rois.json --candidate-regions target-rois.json
python scripts/multiscale_evidence.py history candidate-audit.json baseline-audit.json drift.json
```

Both images use the same `--long-edge` (default 512, range 256-1024) with area downsampling of linearized sRGB, ICC-aware conversion if available, opaque-area support, and no upsampling of small input. Record source/selection hashes and actual analysis size. The original image remains read-only. At fixed display scale:

- Macro: whole-frame values are contextual/descriptive only; never critical cross-content histograms. `median_L`, `p95_L`, `span_L` (P90-P10), `dark_share` (L<.2), `mid_share` (.4<=L<.6) and `bright_share` (L>=.8) are relative OKLab display values.
- Meso: compare matched role differences (e.g. lit sleeve median minus chest median, air median minus deep rear median) and value coverage. `dark_chroma` is median C in .2<=L<.4, `mid_chroma` in .4<=L<.6; require enough pixels. Retain old `surface_transfer.py` for more specific band hue, chroma and coverage thresholds; keep hue undefined for neutral or incoherent hue mixtures.
- Micro: compare local peak with neighboring context, `neutral_bright_share` (L>=.8 and C<.055) and `largest_bright_patch_share` (largest 4-connected set of pixels L>=.8 divided by full selected area). The latter distinguishes one contiguous bright footprint from disconnected pinpricks; it does not detect material, actual light source or an aesthetic focus. Thresholds are display proxies and not universal ideal values. Use `fine_contrast`, `medium_contrast`, `coarse_contrast` only for comparable texture: P75 absolute differences of masked local mean bands, at radii scaled from 2/8/24 pixels at long edge 512; excludes insufficiently supported window interiors. They include geometry, source resolution, noise, compression and contrast; not measured MTF, optical softness, grain or film stock. For mismatched scales/poses/encoding set `comparable:false` or leave unknown.

Each `checks.json` row has `id`, `region`, `metric`, `anchor` (or null), `anchor_metric` (or null), `tolerance` (positive relative unit), Boolean `critical`, Boolean `comparable`, and `reason`. A paired value metric subtracts the named anchor metric, with commensurable units; a standalone metric uses the single region. Whole-frame region `__frame__` cannot be a critical transfer check. `drift.json` maps each critical check ID to a prespecified allowed distance increase. Freeze source/ROI/metric definitions; history rejects changed reference data, duplicate candidate or missing drift bounds. No weighted compensation. A value may remain pending due to insufficient ROI, role comparability or detail support. Never lower the bar based on a failed result.

The fixed .8 and .055 bright thresholds make this supplementary script reproducible. For a high-key, colored-highlight or lower-key reference, choose relevant role metrics or other existing evidence tools; do not force a neutral near-white patch when the source/target does not require one. Inspect actual images and medium-specific priorities. These measurements assist diagnosis but cannot certify exact lighting, color appearance, or visual similarity. Do not use them to replace human review or to numerically infer a light rig.
