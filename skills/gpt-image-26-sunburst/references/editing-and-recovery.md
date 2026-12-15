# Edit contract, fault isolation, and rollback

## Select the source

For edits, identify one explicit base image. For multiple attempts preserve the user's original and the latest fully accepted version. Track accepted version ID and parent. If no candidate has met the contract, keep the original or least-altered baseline as reference; never describe a failed draft as accepted. Do not silently start from a different image or use a generated approximation as the source.

## Edit contract

- Change: exact target region or named entity, desired property, and any necessary affected boundary (e.g., a changed object's cast shadow or reflection).
- Keep: user-relevant subject identity, arrangement, viewpoint, dimensions, pose, material, adjacent objects, background, lighting, text, style, crop. Only enumerate meaningful protected properties.
- Avoid: collateral re-render, unrelated substitutions, new content, global style or quality shifts. Do not claim pixel locks unless actually enforced and verified.
- Use actual native edit/reference inputs if supported. If the specific base cannot be supplied, stop and state the limitation rather than generating a substitute.

Example candidate for T03: "Edit the supplied image. Change only the upper-left red cube's surface color to black. Keep the cube's geometry, position, size, matte material and light/shadow structure, and all five other objects, their layout, background and camera view. Make only changes needed for this recolor." Compare with a short baseline edit from the same source. Neither wording is proven superior yet.

## Fault isolation

| Symptom | Likely type (not certainty) | Targeted correction |
|---|---|---|
| count/attribute mismatch | entity binding | specify the mistaken slot, keep other slots |
| wrong global viewpoint | camera/projection | change only camera condition; if scene-wide geometry invalid, regenerate from original contract |
| fused anatomy/contact | pose topology | isolate the responsible limbs/contact; preserve remaining scene |
| wrong text | literal fidelity | exact string in affected area, preserve other lines |
| reference contamination | role confusion | re-establish role and precedence using original refs |
| local change affects rest | edit scope drift | revert to last accepted base; narrow requested delta |
| over-beautification | style drift | preserve original visible medium, texture, lighting and natural variation |
| repeated loss of detail | cumulative regeneration | return to last accepted image; combine compatible changes in one edit if appropriate |

Do not speculate about internal model mechanisms from an output alone. Diagnose observable defects and propose a controllable prompt change.

## Non-regression gate

Compare candidate with the last accepted image and the original protected requirements, not just the most recent failed candidate. Inspect intended change and unaffected regions. Reject a new hard failure or material degradation in preserved identity, geometry, detail, style, or realism (when realism is requested). Do not offset a hard regression with an aggregate score or better aesthetics. Accept a changed property if the user asked for it. If comparison is not possible, hold the candidate as unverified. Unknown protected hard properties cannot be treated as preserved.

For a request/result scope mismatch, apply [execution-integrity.md](execution-integrity.md), preserve the off-task output outside accepted lineage, and stop after one focused retry.

Default retry budget: one additional attempt only when native tool availability, user request, and interface permit. Do not endlessly retry; do not spend external credits or use third-party tools. If the interface cannot inspect a result or requires another turn, explain the pending check. When no output fully passes, show the best available output only with a clear partial/failed status (or return the accepted base when editing). Never use a rejected candidate as the next base without explicit user override.
