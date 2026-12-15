# V2.0 RC6 - Natural scene specificity and regional finish acceptance

Extend the verified RC5 archive. Retain all historical samples, case states, eight-dimension anti-regression gates and previous test records. This release is a diagnostic and prompt-routing improvement, not a proven improvement in generative visual quality.

## Natural scene route: form, geology, then line finish

For each new natural-scene brief, isolate the current location type, terrain masses, camera, visible geology or vegetation, actual shoreline and horizon. Do not use scene examples as image references. Replace generic dense-detail wording with an explicit surface vocabulary, applied only to surfaces present in this shot:

- Rock: first describe the major masses, stratigraphic planes, breaks in slope, exposed edges, connected bedding, fractured volumes and overlap. Keep visible seams and fracture boundaries that explain the form. A recess is described by its front edge, back edge and necessary plane-change lines, not a bundle of parallel marks that makes it darker. Preserve natural asymmetry; do not impose uniform brick shapes. A real material pattern may use selected lines, but no texture can override illumination neutrality.
- Arch or cave: preserve the silhouette, opening, visible inner surfaces and thickness. Keep inner and outer rims legible; leave their surfaces white. Do not turn the undersides into dark bands, even if the input contains real shadows. Do not delete a physically meaningful boundary merely because it is in a shaded region.
- Water: keep the horizon, rock/water contacts and shoreline. Leave large continuous white areas; do not trace reflected objects, brightness edges, waves rendered as tonal bands, or add generic ripples.
- Vegetation: if present, use grouped masses, visible stems and selected leaves; no wallpaper or tonal foliage hatch.

Compile only current scene facts and relevant surface rules into the image request. Do not pass acceptance-report language, failed images, old sample galleries, or unrelated example prompts to the generator. If the interface actually supports independent sessions or a clean request with no image history, prefer it and record that fact; otherwise disclose lack of isolation. After two attempts in a failing route stop, preserve prior best, and switch only to an independently supported route with the required source/control binding. Do not pretend that prompting provides session isolation. A new composition can be a new exploratory candidate; it is never a repair of a different historical shot.

## Regional finish review

Inspect the whole image and 3-12 distinct native-coordinate regions chosen for this shot. Include the highest-risk recess or overhang, the main spatial junction or occlusion, a quiet plane, and relevant fine detail. Record visible evidence for every decision. If the sample does not match the scene, reject it before detailed finish scoring. For newly generated or converted line art (and repairs that change visible finish), a passing `shot_contract.py verify` receipt is not enough: require a separate `surface_review.py` receipt with `status: pass` before claiming final visual acceptance. For repairs, also enforce the existing mask and historical-best local gate. If a tool cannot inspect at native scale, leave status unverified. A failed or uncertain region is a veto; no pixel threshold, aesthetic score or average can override it. The regional review is not a replacement for full-frame geometry and realism review or actual second-pass tests.

The JSON schema is `schema:1`, `image_sha256`, `size:[w,h]`, and `regions` with unique `id`, `surface`, native `[left,top,right,bottom]` box, `status:pass|fail|uncertain`, and specific `evidence`. Review exact opaque RGB output; do not silently normalize a file and keep its old hash. The script reports local luminance and dark-core statistics solely as inspection aids. They do not identify shading, semantics or realism automatically. The evidence sheet is a QA image, not a line-art deliverable. Do not feed it to an image model as scene input.

From the skill root:

```bash
python scripts/surface_review.py assets/rc6/sea-arch-attempt-a.png references/rc6/sea-arch-surface-review.json --sheet /tmp/sea-arch-inspection.png
python scripts/shot_contract.py verify references/rc6/sea-arch-contract.json assets/rc6/sea-arch-attempt-a.png references/rc6/sea-arch-review-a.json
python scripts/shot_contract.py verify references/rc6/sea-arch-contract.json assets/rc6/sea-arch-attempt-b-rejected.png references/rc6/sea-arch-review-b.json
```

## Actual exploratory generation results (2026-12-14)

Two native image-generation calls returned images at 1536x1024. Both were intended to create a new unoccupied natural sea-arch scene, not to edit the old coast image. A was brief-led; B requested a plane-first, reduced-hatching interpretation. The native tool does not expose an independently verified prompt payload, model revision, seed, or session isolation here. The contract is the documented review intent, not proof that the tool consumed the compiled string. These are two exploratory attempts, not a matched-seed A/B study and not a statistical estimate of long-run performance.

- A: matched the natural coast brief and occupancy/format. Plausible layered rock, clear arch opening, open sea and coherent spatial hierarchy. The left overhang and arch underside contain tonal hatching. Whole-image finish failed and two of four selected regions failed. No final pass; no historical-best promotion. This shot differs from the earlier provisional rocky coast, so do not rank it as a repair of that shot.
- B: returned an unrelated historic canal town with reflected architecture. Wrong scene and composition, invalid. Retain only as failure evidence; never use as a reference, candidate base or example prompt.
- Actual counts: two returned outputs, one scene-matched but failed finish, one invalid scene drift, zero final passes and zero promotions. Do not infer stable natural-scene generation from one matching output. Source-conditioned conversion and independent generative two-light relighting not executed in this round.
- 129 code tests passed (118 inherited and 11 new). Pixel statistics and regional review are not automated semantic assessments. Existing asset hashes and all prior history are unchanged. No external paid model was called.

Keep RC status. To advance the visual release, use an actual isolated text-to-image or explicitly source-bound/geometry-conditioned engine; test fresh unrelated shots and real reference conversion, and prove finished-art gains before promotion. Do not repeat the same drifting native route or merely add generic style words. The failed evidence is bundled for manual QA only, not automatic context or image conditioning.
