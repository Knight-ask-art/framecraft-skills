# Clean Concept Lineart V2.0 RC2 - first localized acceptance round

Date: 2026-12-14. Status: reconstructed research candidate, not a production visual release.

## Provenance
The original V2.0 research ZIP was not available in this runtime. The complete accessible V1.6 package and two recovered V2.0 research reports were used to reconstruct the evidence-guided hybrid architecture. Do not claim an in-place or byte-identical patch. Older V1.x evidence is historical, not a current acceptance claim. The authoritative case workspace for this round is `assets/rc2/case-workspace/`; the receipts are in `references/rc2/`.

## Actual visual results and decisions
The assistant visually reviewed the actual images and local crops. The gate enforces explicit review decisions and checks pixels, not artistic truth. All valid line-art samples remain provisional. There is no original photograph for any of these three generated cases.

| Test | Result | Decision |
|---|---|---|
| Canal, gentle cleanup A (strength 0.55) | 10,968 pixels changed inside the 17,101-pixel permission mask; zero outside, zero dark-stroke pixels changed | Promote as provisional best: less distracting faint grain, structural boundaries unchanged |
| Canal, stronger cleanup B (strength 0.90) | 12,106 changed inside; zero outside; zero dark-stroke pixels changed | Reject: uncertain preservation of subtle useful marks |
| Workshop, floor cleanup | 117,010 changed inside; zero outside; already near-white floor, no convincing useful visual gain | Reject; retain original incumbent |
| Rocky coast, independent text-created sample | Actual standalone 1536x1024 image, correct empty natural environment; some repetitive cracks and unresolved line organization | Initialize provisional case, one exploratory sample only |
| Coast generative local repair | Actual output was an unrelated infographic, unverified conditioning and outside-mask changes | Reject; never use as a repair base |
| Coast relight | Actual output was another unrelated infographic instead of a colored coastal render | Invalid receipt; cannot promote line art |

The approved canal cleanup is `assets/rc2/canal-env01-rc2-provisional.png`. Its immutable hash and full decision history are in the canal case workspace. The workshop retains `assets/regression/workshop-env02-provisional.png`. The coast's first valid sample is `assets/rc2/coast-env04-provisional.png`. Inspect actual state and hash before editing. Copy the archived case workspace to a writable project directory rather than altering distributed examples. Do not inherit any example for a different scene.

Actual image-generation results in the explicitly recorded coastal round: 1 standalone matching output from 3 calls, 2 invalid outputs. Seeds not available; these are exploratory observations, not a matched-seed benchmark. The report graphics returned by the image engine contain fabricated acceptance labels and are explicitly rejected; their visible numbers are not acceptance evidence. Independent raster cleanup does not count as a generative structure repair or photo conversion.

## Tests and release decision
The actual test run is in `rc2-test-results.txt`. It includes legacy tests, exact binary-mask/outside-pixel checks, wrong source/base/hash rejection, immutable mask snapshot checks, standalone deliverable rejection, eight-dimensional review vetoes, and no-improvement checks. Synthetic fixtures do not prove visual quality. Two geometry-changing image-conditioned attempts in the coastal round failed. Real photo conversion, actual aligned depth/normal controls, true masked structural repair, repeated cross-scene generation and two-light end-to-end relighting remain unaccepted. No professional-quality parity or stable production claim is warranted. Next acceptance priorities: actual source-conditioned geometry repair, photo conversion, then relighting with two lighting conditions. Do not substitute additional background whitening for those tests.
