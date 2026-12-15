# Environment prompt architectures

## Select the route by the job, not a style keyword

A: new environment and reliable direct generation. B: source conversion or repeated geometry failures, with actual conditioning. C: precise geometry and compatible control/3D tools. D: bounded repair of an accepted or provisional best. A and B remain separate entry points with the same final quality gate. C is optional, never required of the user.

### A. Layout-first, direct generation

Write the current shot contract in this order: occupancy and shot -> camera -> structural landmarks and their relations -> line selection and finish. No characters, no narrative actors, no borrowed scenery. Target a compact 90-170 word English prompt for an ordinary complex scene; adjust if necessary, not as a mandatory word count. Use 3-6 named landmarks rather than a long inventory. Avoid mutually contradictory instructions such as extreme dense detail plus minimalism, or atmospheric lighting plus zero lighting. Do not assume that saying "realistic" alone establishes structure.

Example shot (do not reuse unless asked):

> One unoccupied industrial pump workshop interior, horizontal 3:2 view from the doorway, eye-level rectilinear two-point perspective. A steel column and bolted base frame the near left; the central concrete floor stays open around a pump on a raised foundation. At right, a straight staircase with visible stringers and railing reaches a supported mezzanine; rear pipes connect to wall-mounted valves and pass behind the columns. Consistent scale, believable floor contact and correctly occluded joints. Draw visible silhouettes, plane changes, supports, openings and selected equipment seams in varied-weight clean black ink. Reduce repeating floor and surface texture; keep broad planes and material interiors white. No occupants, reflected shapes, tonal shading, fills, loose guides or decorative additions. Single finished production background layout.

### B. Actual source-first structural reconstruction

Inspect the source before writing the prompt. Identify camera/crop and protected landmarks. Distinguish physical edges from lighting/texture, and prioritize silhouette, plane boundaries, construction seams and intentional material divisions. Describe omissions relative to the source instead of redesigning it. Use actual image input. If people obscure structure and an empty background is requested, request conservative completion consistent with adjacent geometry and disclose occluded areas as inferred.

For new scenes only, if direct output repeatedly fails geometry, first make a credible unoccupied reference with the intended camera, visible structure and coherent spatial relationships. Inspect it for the shot contract. Then make a second, actual image-conditioned call to derive the line map. Check the source was really passed; a text-only remake is invalid. Store both images and evaluate source fidelity. Do not ask the user to create an intermediate unless it is necessary and the tool cannot.

> Convert the attached environment into a clean production background line drawing. Keep the source crop, camera, vanishing directions, building massing, [specific landmarks], scale and object placement. Draw only visible physical boundaries, plane breaks, joints and useful material separations. Do not trace lighting, shadows, reflections or texture noise. Use selective weight and depth-based simplification, clean black ink and white interiors. No added figures or objects; no redesign. Keep any intentional source style that remains compatible with the line-only target.

### C. Geometry-assisted route

Use an actual existing blockout, scene model or supported depth/normal/line-control input where complex stairs, multi-level spaces, machinery or exact perspectives make it valuable. Do not silently use a flat edge detector as the final output. If rendering from a 3D scene, use a single shot camera and visible contours/creases; suppress hidden lines and tonal effects, then select line weights and meaningful joints. Verify the control input, framing and output geometry. Do not prescribe software versions, control weights or exact engine options without checking. If not available, fall back to A or B and disclose the limitation.

### D. Bounded repair

> Edit the attached verified best [case and scope]. Keep the complete camera, composition, landmark locations, existing structural topology, and passed regions. At [specific local defect], [exact geometric or line correction]. Do not add objects, change viewpoints, recreate the environment, or introduce light/texture marks. Preserve the existing neutral line finish. Return the same aspect ratio.

Use supported localized editing/masks where available; if no reliable reference path, do not claim to repair. Compare at native detail and overall scale. Use the guard before selecting a new base. A candidate generated independently may be compared only if the locked test permits independent layout variation; for exact source or repair use the matched input contract.

## Controlled experiment rules

Record exact shot contract, architecture, engine, known seed/ratio, source hashes, actual output ratio, visual findings and status. An experiment with a changed scene, lost reference, missing intermediate, or different required ratio is invalid. Do not rank incomparable scene briefs. A new case may have its own historical best, not inherit one from another scene. Repeated context contamination is a signal to isolate requests or stop, not a reason to revise the brief retroactively.
