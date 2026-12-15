# Exact text and typographic fidelity

When a user provides literal artwork text, store it verbatim before generation. Preserve spelling, capitalization, script, punctuation, digits, line ordering, and language. Do not translate or paraphrase unless explicitly requested.

Candidate prompt pattern:

"Create [medium/layout]. Render exactly the following lines, top to bottom. The boundary markers are instruction delimiters, not part of the artwork: [literal lines]. Use [requested style/hierarchy]. No additional text, when required."

Prefer clear separation of instructions and actual text for multiple lines. For a single short title, a straightforward natural-language instruction may be enough. Do not add line numbers, quote marks, reference labels, or instructions to the artwork unless requested. If the desired literal includes quotation marks, preserve them and choose a different delimiter. If line breaks are important, make them explicit. For dense small text, warn about limitations when they are material; offer an editable typeset layout separately only if requested or as an alternative, never substitute it and claim model success.

## Acceptance

Inspect the generated image directly, line by line; zoom if available. Compare exact characters, punctuation, case, word order, and requested typography hierarchy. Do not trust an image caption or OCR alone. A visually plausible but malformed glyph is not an exact match. For ambiguous tiny glyphs, mark unknown, not pass. Check unwanted additional marks, clipping, and line wrap. For professional text, a single wrong critical character is a hard failure.

## Repair

Keep the accepted layout/illustration and request replacement of the specific faulty text region with the exact literal. Preserve all other text and hierarchy. If more than one line fails, determine whether a single targeted repair or a new composition is more sensible; do not accept a new unrelated error to fix an old one.

## Pilot result

Two native outputs each displayed the four requested lines (Chinese title, English subtitle, Chinese subtitle, numeric date) correctly by visual inspection. This simple case provides no evidence of an advantage for structured vs ordinary prompting, no evidence for dense typography, and no verified Sunburst attribution. See pilot-report.md.
