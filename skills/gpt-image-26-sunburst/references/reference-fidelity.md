# Reference roles, identity, style, and fidelity

Treat each supplied reference as a distinct source. Identify the actual visible features and user-designated role; never infer hidden anatomy, exact color under different lighting, or identity facts beyond the image. Do not confuse the image's identity with its pose, clothes, composition or style.

| Role | Extract only what is needed | Protect against |
|---|---|---|
| Base / editing canvas | existing layout, subjects, regions, lighting, aspect and protected details | replacing source with a recreation |
| Identity | stable visible facial/character/design features and distinctive marks | identity averaging, face substitution, unwanted aging |
| Pose | gesture, body orientation and contact | importing clothing, identity, background accidentally |
| Composition | framing, arrangement, viewpoint, spacing | copying unrelated style/subjects |
| Style / medium | visual conventions, texture, linework, color treatment | unwanted content or medium conversion |
| Palette / light / material | requested appearance and physically relevant cues | altering unrelated design or imposing a preset |

In a multi-reference prompt, name each source by unambiguous order or user label and role. State a precedence only when it is needed and grounded in the user's intent. Example: "Image 1 is the identity reference, image 2 the pose reference. Retain identity from image 1; borrow only the pose from image 2; do not import its face, clothing or background." Do not mention an image as a reference if it cannot actually be provided to the generation tool.

For style preservation, describe the particular existing traits that must remain: medium, line weight, color palette, brushwork, surface texture, rendering style, and lighting treatment as appropriate. Do not add a generic cinematic, luxury, hyperreal, perfect skin, or high-gloss finish if not requested. Preserve intentionally imperfect documentary qualities. For a different style requested by the user, distinguish what should transform from what should stay.

For character continuity, retain stable visible design traits, proportions, accessories and distinctive marks, but allow expected pose/lighting-dependent changes. Use an accepted reference as an anchor, not a drifted candidate. Do not promise identity lock or exact unseen views. For turnaround tasks, check consistent clothes, proportions and orientation; label unseen details as inferred where important.

Evaluate reference fidelity on requested properties, not whole-image similarity alone. Any intentionally changed property is excluded from preservation comparison. If reference roles conflict or cannot be disambiguated, clarify consequential conflicts; otherwise choose the least intrusive interpretation and disclose it.
