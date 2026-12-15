# V2 geometry-locked architecture and benchmark protocol (RC2)

Reconstructed from the two retrieved V2.0 research reports and verified V1.6 code. The original research ZIP was not accessible in this runtime; this is a compatible reconstruction, not a byte-for-byte patch. Review industry sources in [benchmark-research.md](benchmark-research.md).

## Evidence routing

| Input | Default actual route | Retain | Reject |
|---|---|---|---|
| Text only | Isolated layout-first generation | Camera, world and geometry anchors | Invented source, claims of fixed geometry |
| Photo/render | Reference-conditioned semantic reconstruction | Visible silhouette/occlusion, plane transitions, construction seams | Raw luminance trace, shadow, reflection, noise |
| Aligned geometry/3D/depth/normal | Geometry-assisted or hybrid | Visible edge/crease evidence, depth ordering, camera | Hidden lines, light contours, cast shadows, misregistered controls |
| Existing line art | Local masked repair | Source and best, protected pixels, line hierarchy | Full-frame redraw as repair |
| Accepted line art | Separate relight task | Same shot, scale, structure and visible objects | New geometry, raw ink when photoreal is requested |

Use an explicit capability check: actual input image attached, output dimensions supported, masks supported, control type matches model, parameter and seed actually available, tool can produce the requested media. Record unsupported capabilities rather than inventing flags. For hybrid retain registration across all controls. Texture-only marks do not become structural evidence by appearing in Canny, depth or an estimated normal map. Depth and normals inferred from a photo are uncertain evidence, not ground truth.

## Visual benchmark (planned, not achieved)

Use at least three shots in each of four categories: traditional built environment, modern residential/urban interior, industrial, natural environment. For each fixed shot compare supported routes with the same input, aspect, model revision, control settings and three repeated seeds if exposed; otherwise report exploratory results with unknown settings. Pre-register cases; count invalid runs and hard failures in all attempts. Keep the same number of attempts per compared route. Review at thumbnail, full-frame, and at least three native landmark crops; score the eight dimensions with documented 1–5 anchors (1 broken, 2 major errors, 3 usable with repairs, 4 convincing production layout with minor defects, 5 professional-quality with no material defect observed). Include actual source conversion, masked repair, and two distinct relights on accepted line art. Score review dimensions separately; do not average away any realism veto.

Research release targets: valid sample rate >=90%; hard failure rate <=5%; each visual dimension median >=4/5 and 10th percentile >=3/5; source conversion camera/major geometry preservation >=90%; planned repair promotion rate >=80%; zero anti-regression violations; both relight conditions preserve geometry >=4/5. A production-grade claim requires two independent benchmark sessions meeting these targets, not just one sample or unit tests. These are proposed thresholds, not demonstrated rates. For releases disclose actual sample count, denominator, invalid/failed runs, visual reviewer and missing stages. If sample sizes cannot support stable tail estimates, say so. Keep provisional baselines separate per case; never pool unrelated images for A/B ranking.
