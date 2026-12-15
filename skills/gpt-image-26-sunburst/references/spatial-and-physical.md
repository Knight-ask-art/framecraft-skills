# Spatial geometry, object binding, and physics

These are conditional guards and observable checks, not empirically established Sunburst improvements. Apply only to relevant hard requirements or material risks.

| Risk | Candidate prompt guard | Visual acceptance |
|---|---|---|
| Missing/extra objects | State exact total and distinct entities; specify no extras when strict. | Count independent visible objects, including unintended duplicates. |
| Attribute swapping | Assign one slot to each object/person and group its own color, shape, clothing, pose. | Check each slot independently, not just total inventory. |
| Relative-position ambiguity | Specify viewer left/right versus subject left/right; use foreground/background, containment, contact or distance as needed. | Check positions and depth ordering. |
| Cropping | Specify fully visible required objects, comfortable edge margin if desired. | No requested part crosses frame unintentionally. |
| Strict overhead | Camera directly above, axis normal to common plane, orthographic-style view; specify expected silhouettes and surface visibility. | Upright cube top square only, upright cylinder round top without visible side wall, upright cone circular silhouette with centered apex; compare scene-wide consistency. |
| Perspective mismatch | Specify shared camera/eye level, coherent vanishing directions appropriate to viewpoint; avoid prescribing arbitrary focal length. | Check recurring line families, relative scale and convergence; distinguish intended lens distortion. |
| Architecture geometry | Describe connectivity of floor, wall, ceiling, openings, structural supports; preserve reference geometry if requested. | Check doors/windows/steps connect plausibly, no impossible intersections or repeating defects. |
| Support/contact | Identify which object supports which and contact location. | Feet on floor, resting items supported, correct grip/contact, no unintended floating. |
| Occlusion | Specify foreground element occludes the intended part; keep required parts visible. | Boundaries and depth ordering consistent, no fused surfaces. |
| Reflection | Specify actual reflecting surface, scene side, mirrored orientation, object correspondence; avoid inventing unseen details. | Reflection follows plausible mirror geometry, no unrelated duplicate person or reversed asymmetric detail error. |
| Transparency/refraction | Identify transparent material, contents, contact, transmitted scene, highlights as appropriate. | Edges, contents, occluded and refracted background are coherent. |
| Illumination | Use user's lighting; specify dominant source positions only when known and needed. | Shadow direction and reflections plausible; no unexplained second lighting direction when a single source is required. |

## Strict projection is distinct from ordinary product styling

Do not treat every near-top-down image as a failure. It is a failure only if the user requested strict vertical projection. In a perpendicular orthographic view of upright objects on a common level plane, vertical side walls are not visible as front faces. A finite-distance perspective camera may reveal side surfaces away from center, which is why a strict orthographic-style guard is useful for such tests. A circular cone silhouette may not look like the familiar side-view cone. Preserve the user's desired recognizability if that matters more than strict projection.

## Validation method

Map named objects to a scene list. First check count and identity; then attributes and positions; then global projection/physics. Do not infer 3D dimensions or hidden surfaces from a single image as certain. Mark ambiguous cases unknown. For intentional stylization, evaluate against its stated visual rules rather than photorealistic defaults.
