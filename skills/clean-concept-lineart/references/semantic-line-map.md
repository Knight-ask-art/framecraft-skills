# V1.6 semantic boundary map

Before making line art, classify visible edges by their *cause*. Do this mentally or on an actual geometry/control map if available; do not claim to create semantic layers if no such artifacts were produced.

| Edge family | Decision | Examples |
|---|---|---|
| Visible occlusion and silhouettes | Keep, highest structural priority; heavier only where necessary for separation | Near railing overlaps rear wall; furniture overlaps floor; cliff against sky |
| Physical creases and plane changes | Keep where the change is needed to read volume | Stair riser/tread, roof ridge, wall recess, folded metal lip |
| Construction and attachment | Keep selective real seams and supports | Column base, bridge voussoir, pipe elbow, window frame, cabinet joints |
| Intentional material/design boundary | Keep when meaningful to color or identity; use thinner line | Flooring transition, stone course, inset panel, distinctive ornament |
| Surface curvature | Suggest with restrained shape-following lines only if needed | Rock strata, branch bifurcation, curved machine housing |
| Hidden edge | Omit unless an explicit technical cutaway is requested | Back of closed wall, concealed supports, ghost construction grid |
| Photometric edge | Omit | Cast shadow, specular edge, reflected image, AO, highlight, lighting gradient |
| Microtexture/noise | Omit or group selectively; preserve intentional material divisions | Wood grain, individual distant leaves, pavement scratches, concrete speckle |

Work from camera-specific large forms to visible boundaries, then details. Ensure an interrupted edge really passes behind an occluder. Do not turn all grayscale edges into equal ink. Pure white areas can represent floor, sky or water; a material boundary must still be clear. Preserve physically significant curvature; don't reduce organic objects to CAD polygons. No fixed density quota or width in pixels: relative line weights and depth grouping depend on actual output. A thin clean curve may be preferable to a bold outline. Remove repeated decorative lines that make later coloring or relighting ambiguous, not real geometry.

## Detail profiles

**Structural** is default for second-pass photorealism, lighting changes, background layout, or an unclear brief. Keep silhouettes, support/attachment geometry and decisive material divisions. Avoid microtexture and unnecessary ornaments. A professional clean layout must still show rich, believable construction; it is not a sparse coloring sheet.

**Design-detail** is for deliberately detailed architecture, elaborate props, authored surface patterns, or faithful extraction of distinctive source design. Add selected local construction seams and meaningful ornaments after geometry is established. Simplify repeated details as distance increases. Never add shading or invent decoration just to fill space.

Both profiles use the same absolute quality and regression gates. If the user supplies an image, source fidelity overrides invented detail. A changed profile is not permission to alter scene identity or camera. Use profile comparisons only with the same shot and actual source when required.

## Conversion, repair and relight

For conversion, identify the source's physical lines and optical edges independently; a visible dark patch is not necessarily an object. In a difficult surface, preserve the shape-bearing boundary and omit ambiguous texture; flag the uncertain region. For source work, inspect original and output aligned at identical framing and native-scale landmarks. Never assume a generic edge extractor preserves semantic geometry.

For repair, mark one defect and its neighboring correct contours. Use the actual approved/provisional best and compare the same regions. If a local improvement introduces structural drift elsewhere, reject. A full rewrite is not a local repair.

For relight, change the rendering target only. Reuse actual layout camera and object placement; permit lighting, materials and reflections in this stage. Raw line-art finish constraints must not leak into the colored/photorealistic request. Assess the resulting render separately; never use it as the next line-art repair base. If no trustworthy conditioned run is available, state that relighting remains unverified.

## Technical foundations (not visual quality guarantees)

- Blender Freestyle Line Set: visible versus hidden edges, contour, crease and material boundary. https://docs.blender.org/manual/en/4.0/render/freestyle/view_layer/line_set.html
- ControlNet 1.1 annotator: separate realistic line-art detailed and coarse extraction. https://github.com/lllyasviel/ControlNet-v1-1-nightly/blob/main/github_docs/annotator.md
- ControlNet 1.1 line-art model: accepts extracted and hand-drawn line art. https://github.com/lllyasviel/ControlNet-v1-1-nightly/blob/main/README.md
- Animation background artist workflows: layout precedes background painting, and foreground/background objects must align. https://www.eleanor-hunter.com/environm and https://www.screenskills.com/job-profiles/browse/animation/pre-production/background-designer/

These sources inform the edge policy and production handoff; they do not validate the current skill's image quality or demonstrate that any external engine was run.
