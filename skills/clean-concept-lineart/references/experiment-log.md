# V1.5 environment-only exploration

This release retires the V1.4 market-with-people benchmark from active use. The previous sample and its journal remain in the V1.4 package. New environment cases begin independently. The visual engine was conversational; precise prompt execution, sampling controls, engine revision and reference-conditioning confirmation were not exposed. Do not present these attempts as controlled multi-seed comparisons.

## Actual attempts

| Run | Requested case | Observed result | Disposition |
|---|---|---|---|
| A | ENV-01: unoccupied Jiangnan canal, 3:2, left-bank timber tea-shop veranda and steps, middle single arch bridge, right-bank white-walled tiled buildings, distant roofs and ridge | 1536 x 1024; correct overall scene, no visible people, legible bridge and banks, broad open sky/water. Excess wood grain and stone scratches; faint waterline-like marks and minor bridge/step connection concerns. | Provisional historical best only. Not absolute pass. |
| B | ENV-01: targeted edit of A, retaining shot, bridge and banks, reducing unwanted grain and clarifying connections | 1672 x 941; ancient market street and palace instead of canal composition. Actual reference-conditioning unverified. | Invalid repair; rejected by guard; never use as base. |
| C | ENV-02: independent unoccupied mechanical workshop interior with columns, stairs, mezzanine, workbench, connected pipes | 1672 x 941; historic outdoor palace courtyard, with water reflections. | Invalid scene and aspect; no workshop baseline. |
| D | ENV-02: retry to isolate the workshop case | 1672 x 941; another historic outdoor street/canal with palace and reflections. | Invalid scene and aspect; no workshop baseline. |

All four observed images were unoccupied, but only A matched the intended scene and aspect. Native-scale inspection of A covered three landmarks: timber post/eave junctions, arch/deck and abutments, and stone steps/bank connection. The left timber marks include dense fine grain; the arch and stairs read clearly overall but some local lines and joints are ambiguous. The waterline has faint horizontal marks that should be reviewed for light dependence. No major filled tonal mass is apparent. This does not establish professional parity, successful reference conversion, repeatability, reliable local repair, geometry-assisted execution, or actual recolor/relight performance.

## Why the architecture changed

The failed tests indicate that brief isolation and confirmed conditioning must precede aesthetics. The new default is environment layout-first, with distinct reference-first, geometry-assisted and bounded-repair routes. No method is declared universally superior. The guard rejects invalid runs even if aesthetically appealing. A is retained for ENV-01; no candidate is promoted. ENV-02 remains unverified and must be re-run in an actually isolated visual call. Use an actual attached reference for conversion/repair; if the tool cannot execute the mode, stop and report the limitation rather than claiming success.

## Evidence

`experiment-record.json` contains the actual image hashes, case outcomes, baseline and ENV-01 guard journal. `raster-diagnostics.json` contains descriptive pixel statistics. The bundled `assets/regression/canal-env01-provisional.png` is the matching ENV-01 incumbent only. Other generated candidates were not bundled as approved assets. The image statistics cannot evaluate geometry, people, line semantics or artistic quality. Thirteen decision/integrity tests and three raster diagnostic tests passed; these are software tests, not sixteen successful image-generation trials.
