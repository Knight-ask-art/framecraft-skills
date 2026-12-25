# Visual craft modules

Use these as optional semantic building blocks, not mandatory keywords. Choose one coherent medium and plausible visual logic. A specific user brief or active specialist skill supersedes defaults. All parameter suffixes are compiled centrally by SKILL.md.

## Photograph / skin realism

- Specify the real subject, pose and environment first. For a person, describe age category only when supplied/needed, expression, gaze, body language, hair behavior, clothing fit and environmental interactions. Do not assign ethnicity, medical state or identity from an image.
- Translate realism into evidence: soft transitions from cheek to nose, subtle regional skin tone variation, plausible roughness and fine vellus hair only if the crop resolves it, natural lip texture, skin specular response consistent with the light source. Avoid uniform pores, excessive freckles, harsh sharpening, oiliness, plastic smoothing, exaggerated blemishes, or making the subject older. Do not impose beauty retouch or anatomical changes.
- Distinguish phone snapshot (natural framing and exposure, modest processing), editorial portrait (intentional lighting and composition), studio product (controlled reflections), documentary (incidental realistic detail), and film still (motivated lighting and color). Do not combine incompatible terms or invoke photographic equipment arbitrarily.
- Use optical descriptions with a purpose: eye-level wide environmental shot with natural perspective; medium telephoto headshot with restrained background separation; large depth of field for architecture; small depth of field only when appropriate. Avoid simultaneously demanding ultra-sharp background and creamy bokeh.

## Lighting and atmosphere

- Establish the motivated source(s), direction, apparent size, softness, intensity hierarchy, temperature, bounce/fill, occlusion, shadow edges, and exposure behavior; use only the relevant subset.
- Examples: north-facing window light, large diffuse source from camera left, gentle reflected fill from pale wall; sunset backlight with a narrow warm rim and cooler open-sky fill; overhead industrial fixtures with local pools of light; cloudy skylight, low contrast, wet stone reflecting broad highlights.
- Keep contact shadows and reflections consistent with geometry. Avoid gratuitous rim lights, god rays, lens flares or HDR. Use fog/haze only if it has plausible environmental causes and depth effects.
- Maintain scene mood across edits; when changing lighting, explicitly preserve identity, framing, materials and requested palette if they are not targets of the edit.

## Environment / architectural scenes

- Define camera position and viewpoint, foreground/midground/background, spatial layout, scale cues, perspective consistency, construction materials, environmental wear, plausible light and functional details. No people if the brief asks for environment only. Avoid adding silhouetted figures as scale cues unless requested.
- **Solitary-figure vast-scale framing**: For a requested lone figure against monumental architecture, make the count and empty space concrete, e.g. “one small figure in strict side profile, the rest of the corridor empty”. Use existing features such as wall height or bay spacing for scale. Keep an empty scene empty.
- For interior design, clarify openings, fixtures, circulation, surface finishes, time of day and perspective. For exterior landscapes, terrain, vegetation, atmosphere, distant horizon and weather should agree.
- Separate architectural visualization from documentary photography and concept art. Use clear structural forms and avoid impossible stairs, repeated doors, meaningless detail and arbitrary perspective distortion.

## Line art / visual development

- Preserve the requested drawing medium, monochrome/color constraint and the intended downstream use. For pure scene line art, describe empty spaces, readable silhouettes, perspective, clean foreground/background separation and line-weight hierarchy. Do not introduce people or turn a line drawing into a fully rendered scene.
- Distinguish clean technical line drawing, hand-drawn ink, pencil layout, manga background, or detailed etching; adjust line density, hatching and contrast to the specific request. Avoid tonal painting when the target is clean black-and-white lines.

## Character design / turnarounds

- Create an identity sheet with invariant silhouette, proportions, facial landmarks, hair shape, outfit geometry, color palette, equipment and art medium; distinguish view-specific variations from invariants. Use Edit Model references for identity-critical additional views; a seed alone is insufficient.
- For front/side/back sheets, use consistent scale, orthographic-like views, aligned feet, neutral stance, uncluttered background and no overlaps. If the three-panel image drifts, generate individual views through Edit Model and arrange externally. Never guarantee identity consistency.

## Illustration / painting / anime

- Define mark-making, shape language, rendering/material, line behavior, shading approach, palette and compositional rhythm. Preserve stylized proportions; do not add camera metadata unless intentional. V9 can depict illustration; Niji is a separate model only when selected.
- Describe visual properties of references rather than relying on named-artist shorthand or invented style codes.

## Video keyframe craft (cinematic light & mixed-media stills)

Use this section when generating Midjourney V9 stills meant to animate cleanly in downstream I2V models (such as Kling, Seedance, HappyWan or H3):

- **Framing headroom for motion**: Leave clean negative space in the exact direction of planned movement (headroom above a seated character who will look up, lead room ahead of a moving rider or runner) and keep active hands or key props away from the extreme frame border so downstream animation does not clip the top of the head or distort edge fingers. For a planned lateral track, separate existing near and far edges in the still so the video can show parallax. Keep camera instructions in the video brief.
- **Exquisite cinematic lighting without plastic CG sheen**: Preserve requested flat light, clean air and high-key scenes. Only for a motivated dramatic shaft, build depth from one motivated light source cutting through airborne dust, mist or foliage, dark unlit foreground framing elements (doorframe, tree branch, table edge, silhouette crowd), deep unlifted shadows, and restrained warm practical highlights. Pair dramatic light with tactile matte surfaces (coarse linen, worn wood, damp stone, unretouched natural skin texture) and avoid empty quality buzzwords (`8k`, `masterpiece`, `ultra-smooth`) that push faces into waxy game-trailer sheen.
- **Cross-dimensional mixed-media fusion in one frame**: When a brief explicitly pairs a real-world photographic subject/setting with a 2D or 2.5D illustrated character, bind each rendering medium strictly to its own subject/zone, then write one unified physical light-and-contact clause spanning both (same side-window sunbeam, dappled leaf shadows crossing both sleeves and shared tabletop, hair casting a directional shadow onto real paper, sleeves pressing flat against real pages, matched depth of field and subtle halation). Keep the illustrated face stylized. Never use a pure 2D or anime character image as global Styles / `--sref` here. Use only an approved mixed-media frame showing both sides if global guidance is needed. If the media bleed together, follow the [two-step plate and local edit route](reference-routing.md#cross-dimensional-frames).
- **Series consistency without visual fatigue**: If a character montage needs style guidance, use one approved hero still as a Style Reference (`Styles` / verified `--sref`) with moderate `--sw` so lighting and palette stay cohesive while new compositions remain free. Reuse a confirmed style block or verified `--p` profile exactly as supplied. Vary only unlocked details such as crop or gesture. Choose V8.2 Edit Model for face or prop continuity, local insertion of another medium, or protection of an approved background. Verify retained details against the source. Vary the light direction and accent hue only when the scene motivates a change and continuity allows it.

## Product / advertising / typography

- Lock geometry, proportions, color, branding, orientation and label text before aesthetic choices. Describe materials and physically coherent reflection shapes. For transparent/glossy products use intentional backdrop and reflection control; do not demand both mirror finish and diffuse matte appearance on the same surface.
- Specify text hierarchy, exact words in double quotes, relative placements, negative space, legibility, and target ratio. Reduce conflicting decorative motifs. Treat generated branding and legal text as unverified until inspected; use real design/typesetting software when precise placement or text is mandatory.

## Texture / tile

- Describe motif, spacing, repeat direction, material, scale, and border continuity. Use the V9 tile mode only on a repetition task. Inspect a manual 2x2 or 3x3 arrangement for seam, spacing and periodicity defects before accepting.

## Composing other skills

Convert specialist outputs into a minimal shared visual specification, then merge into one MJ prompt. Preserve explicit constraints. Do not stack duplicated clauses, contradictory exposure/lighting assumptions or competing suffixes. If skin, photography and lighting modules are all active, coordinate regional texture with the actual light and crop. If line art and photography are both referenced, ask or resolve from the requested medium; do not merge incompatible media silently.

## Prompt compression and semantic repair

Keep a short visual hierarchy rather than an inventory of every possible property. For simple scenes, subject + distinguishing action + medium + one light/composition decision may be enough. For crowded or technical scenes, spend words on relationships, not synonyms for quality. Remove a clause if it neither preserves a user requirement nor resolves a visible ambiguity.

- Bind attributes: “the tall blue vase on the left, the short white bowl on the right”, rather than “blue, white, tall, short vessels”.
- Replace contradictory light with one intentional setup; do not combine broad overcast illumination and crisp unmotivated noon shadows.
- For clean line work, describe contours, line-weight hierarchy and reserved white space. Do not add photoreal pores, photographic depth-of-field or dramatic light just because another module offers them.
- For exact clothing, describe the desired clothing positively. A phrase like `--no modern clothing` may negate “clothing” separately; use a specific historical garment description instead.
- Keep lettering literal and concise. Separate the words from their placement/hierarchy. Do not translate a Chinese title to English unless asked.
- For an edit, write one change plus critical invariants; for a new generation, describe the intended whole result. Use the same semantic plan with the correct grammatical form.

### Targeted revision example

Unfocused input: “empty old town, masterpiece, cinematic, photoreal, ink drawing, beautiful, 8k, lots of detail, cloudy daylight, hard noon shadows”.

For a clean line-art brief, preserve the empty town and ink medium, define spatial layers and line behavior, and remove photographic and contradictory lighting demands. The improvement is semantic consistency; actual visual benefit still requires a rendered comparison.
