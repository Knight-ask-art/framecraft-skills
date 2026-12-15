# Evidence rules

Use these rules only when actual source or geometry evidence is available. The architecture is an engineering synthesis; it is not a pretrained fusion model bundled with this skill.

## Inputs and authority

1. The actual original is the authority for a conversion. Trusted, source-matched 3D can supply geometry; an unrelated generated blockout cannot override the original.
2. A reviewed source-registered structural guide may supplement a source image in an editor that accepts multiple image inputs. Attach the original first and the guide second. Treat the guide as incomplete supporting geometry, not final style, a rejected candidate, or ground truth for every line.
3. Generic Canny/TEED/MLSD edges provide proposals. They may include shadow, highlight, texture, reflection, and noise. Do not publish their union as finished line art.
4. Depth, normal, and segmentation predictions from the same RGB image are correlated estimates, not three independent measurements.
5. Keep line selection distinct from drawing finish. A true mesh contour can still produce poor art; a useful curved-form indication may not be a depth jump.

For original scene design, a genuinely generated photographic structural reference can separate form design from line selection. Review its masses, supports, camera, and occlusion first, then attach that actual image for conversion. Record both calls. This is a semantic source-first route, not 3D reconstruction or depth/normal fusion. Label the source as synthetic; never use it to claim real-photo conversion performance or to replace a user-supplied original. Do not derive it from a rejected line drawing.

A separate line-finish reference is not geometry evidence. It can demonstrate fine strokes, line hierarchy and selective material detail when explicitly supplied in a supported multi-image edit. Keep the original authoritative for all objects, positions and construction. Do not claim registration for this intentionally different scene. Use a reviewed reference; never re-label a rejected output as a style guide. The adapter accepts one supplementary role at a time so its meaning remains unambiguous.

## Validate before numerical fusion or control

Require source identity/hash, producer/checkpoint, map kind, original canvas, crop/resize/padding transform, value convention, valid region, and confidence or an explicit unknown value.

- Depth: distinguish metric, relative, and inverse-relative; record near/far polarity and invalid values. Do not infer metric dimensions from uncalibrated relative depth.
- Normals: record camera/world/tangent space, axis directions, channel order, range/encoding, and confidence. A color preview with unknown encoding is not a numerical control.
- Segmentation: distinguish instance masks, semantic labels, and material IDs. SAM 2 is promptable segmentation, not an automatic physical-material oracle.
- Registration: equal dimensions do not prove equal camera, crop, padding, or correspondence. Verify visible independent landmarks.
- Controls: verify the exact model/preprocessor pair and expected encoding. Do not feed world-space render normals directly into an incompatible normal model.

Reject automatic fusion on unknown provenance, misregistration, unknown conventions, conflicting occlusion, or unsupported inputs. Thin railings, leaves, water, glass, reflection, transparency, and repeated structures merit explicit review. Missing map detail is not permission to delete a valid source edge.

## Select meaningful boundaries

Prefer reliable visible silhouettes and occlusions, then physical plane changes, construction joints, and task-relevant material divisions. Consult uncertainty before deleting a line. If a shadow and a physical edge coincide, retain the physical edge; illumination labels are not an unconditional eraser.

Do not use either a union or an intersection of every detector as a universal rule. A union adds texture; an intersection loses legitimate thin geometry. If no calibrated fusion implementation actually runs, describe this stage as semantic review, not automatic geometry fusion.

## When trusted 3D exists

Use the matching camera. Render visible silhouettes, selected creases, borders, marked edges, and necessary material boundaries. Disable hidden edges and light-dependent shadow/illumination contours. Control line hierarchy by depth and role. Do not expose every triangulation or mesh edge. Validate the line drawing separately from the blockout.

## Scope of the prior dual-lighting experiment

The research report describes photometric Canny IoU of approximately 0.381 on one synthetic fixture. Reusing one unchanged depth/normal pair makes the structural output invariant by construction. This demonstrates why photometric edges and geometry signals differ; it does not validate lighting invariance of monocular estimators, faithful photo conversion, artistic quality, or generative relighting. Do not reuse that number as a product quality score.

Primary documentation and research are linked in v21-sources.md.
