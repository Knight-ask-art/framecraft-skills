# Analysis and output contract

Use this contract for the internal analysis record. The record is evidence for prompt compilation, not a prose summary.

## Analysis principles

- Follow time order and cut boundaries.
- Separate observed facts from inferred cinematography.
- Separate subject motion, camera motion, and editing transitions.
- Track invariants across shots: subject archetype, silhouette, wardrobe palette, props, screen direction, relative positions, light direction, palette, and material response.
- For `transfer` or `transform-only` workflows, abstract specific people, brands, logos, dialogue, and story facts while retaining their functional role.
- Copy dialogue only when the user explicitly requests transcription and the content is appropriate to reproduce. Otherwise record `speech_function`, cadence, emotion, and approximate duration.

## Required JSON shape (schema_version 1.3; backward-compatible with 1.2)

```json
{
  "schema_version": "1.3",
  "source": {
    "path": "reference.mp4",
    "sha256": "...",
    "duration_seconds": 8.0,
    "fps": 24.0,
    "width": 1280,
    "height": 720,
    "has_audio": true,
    "sampling_timestamps": [0.0, 1.5, 3.0, 5.0, 7.8]
  },
  "intent": {
    "task_mode": "recreate",
    "generation_mode": "t2v",
    "content_policy": "transform-only",
    "target_models": ["generic"],
    "fidelity": "cinematic"
  },
  "global": {
    "subject_archetype": "",
    "identity_anchors": [],
    "wardrobe_material_anchors": [],
    "environment": "",
    "foreground_midground_background": "",
    "time_and_weather": "",
    "lighting": {
      "type": "",
      "direction": "",
      "intensity": "",
      "color_temperature": "",
      "contrast": ""
    },
    "palette_and_materials": "",
    "visual_style": "",
    "narrative_logic": "",
    "pacing_logic": "",
    "continuity_invariants": []
  },
  "shots": [
    {
      "id": "S01",
      "start": 0.0,
      "end": 2.5,
      "shot_size": "medium close-up",
      "camera_angle": "eye level",
      "focal_length": "inferred normal lens",
      "composition": "",
      "depth_of_field": "",
      "opening_frame": "",
      "subject_action": "",
      "motion_trajectory": "",
      "expression_change": "",
      "camera_motion": "",
      "camera_speed": "",
      "lighting_change": "",
      "ending_frame": "",
      "transition_in": "cut",
      "transition_out": "cut",
      "speech_function": "",
      "subtitle_function": "",
      "sound_and_music": "",
      "effects": "",
      "continuity_anchors": [],
      "confidence": 0.8,
      "evidence_timestamps": [0.0, 1.2, 2.4]
    }
  ],
  "visual_evidence": [
    {
      "id": "E01",
      "shot_id": "S01",
      "timestamp": 0.0,
      "path": "/absolute/path/to/extracted/frame.jpg",
      "role": "opening",
      "caption_zh": "S01起始画面",
      "caption_en": "Opening frame of S01"
    }
  ],
  "negative_constraints": {
    "identity": [],
    "anatomy": [],
    "wardrobe_props": [],
    "environment": [],
    "motion_physics": [],
    "camera_editing": [],
    "rendering": []
  },
  "chinese_prompt": {
    "positive": "Optional fluent agent-authored Chinese positive prompt; if omitted, compile_prompt.py synthesizes one cleanly from structured fields.",
    "positive_i2v": "Optional motion-first Chinese prompt for I2V mode.",
    "positive_flf2v": "Optional transition-focused Chinese prompt for FLF2V mode."
  },
  "english_prompt": {
    "positive": "A complete English positive prompt semantically aligned with the Chinese positive prompt.",
    "negative": "Aligned English negative prompt (may be empty string when all negative_constraints are empty for models without negative inputs)."
  },
  "uncertainties": []
}
```

## Shot table columns

Use: `镜号 | 时间/时长 | 景别 | 机位/角度 | 焦段/景深 | 构图 | 起始画面 | 主体动作/表情 | 运镜/速度 | 光线/色彩/材质 | 字幕/语言功能 | 音效/BGM | 结束画面 | 转场/剪辑 | 置信度`.

If a field is not observable, write `无法从视频可靠判断` rather than filling it from convention.

**短镜与切点。** 原始秒数以 `generation_spec.json` 为准。自动写出的中文稿、逐镜表通常保留两位小数，图集标题保留三位。切点、间隙或证据帧太近，或已知帧率提示原精度不足时，整包提高显示精度；此时表中时长用显示的起止相减。例如 240 fps 里插一帧，可能写成 `0.500000-0.504167s / 0.004167s`。这不改变剪辑点，也不保证生成模型能复现单帧。文件名仍是毫秒级索引，不用它判断同毫秒内的先后。手写稿另核时序，H3 的单镜和对白限制不变。

## Visual evidence & keyframe handoff contract

`visual_evidence` is the curated display set, not every frame used during analysis. Each item must identify an existing unedited source-extracted image, its exact timestamp, the shot it supports, its evidence role, and concise Chinese and English captions. Use stable IDs such as `E01`, `E02`, and keep chronological order.

Select 4–12 items by default. Cover opening and ending states plus the action, expression, camera, or transition changes that materially support the reverse-engineered prompt. Include at least one item per shot when practical. For long or highly cut videos, run `probe_video.py --contact-sheet` so a timestamped contact sheet can count as one display item without flooding the response.

In `shots[].opening_frame` and `shots[].ending_frame`, write a visual description or reference a `visual_evidence` ID for the same shot, such as `E01`. For an evidence ID, the compiler uses the caption in its generated Chinese prompt and the corresponding asset for the slot in I2V or FLF2V. Existing specs can also reference evidence by path. Keep full image paths in `visual_evidence[].path`.

Assign each evidence timestamp to its own shot: a cut instant belongs to the next shot, and a final duration marker is accepted. Keep review images such as a `contact_sheet` or `extraction_only` layout in the gallery, not in the generation inputs. T2V still accepts a sparse gallery.

For each shot, mark a clean first frame with `role: "opening"` for I2V or FLF2V. FLF2V also requires a later `role: "ending"` frame. Check the actual images first: the compiler checks the declared roles, not pixels or filenames. Legacy labels like `keyframe` need review before use.

- With a descriptive slot, keep the description and use the sole frame with the matching role in that shot. With several candidates, pin the intended one by evidence ID or path. Gallery order never decides. [H3](model-adapters.md) still requires explicit IDs.
- Outside H3, a label with just an ID, such as `首帧：E01`, `首帧：“E01”。` or `opening frame: E01.`, also pins that ID. Exact declared IDs take priority over removing quotes or a single final period. A field like `首帧：令牌 E01 在右侧` still describes the picture, not an attachment.
- An explicit ID or path must resolve uniquely in that shot and have the requested role. A file marked `contact_sheet` or `extraction_only` cannot double as a conditioning image under another ID. This checks local file identity, not copies or visual similarity. Missing, conflicting or ambiguous bindings stop the export before any files are written, even with `--overwrite`.

Compilation copies selected images into `evidence_frames/`, writes `evidence_gallery.md` and `visual_evidence.json`, and records each image hash in `reproducibility.json`. In `i2v` or `flf2v` mode, `compile_prompt.py` also exports per-shot clean keyframes into `keyframes/` (`S01_first.jpg`, and `S01_last.jpg` for `flf2v`). When the user wants to restyle or swap the subject of an opening frame before running I2V, hand `keyframes/S01_first.jpg` to `$image-prompt-reverse` and pair the regenerated opening image with the `--mode i2v` motion prompt.

Use a fresh output directory for a different export layout. The compiler checks all evidence file locations and suffixes before copying. The --overwrite option permits replacing matching outputs, but refuses a change that would leave older negative prompts, evidence images or keyframes beside the new plan. It does not delete prior files. This is a preflight check, not atomic recovery from a mid-write disk failure.

## Bilingual final-prompt package

Write fluent, generator-ready natural prose (avoid injecting meta-disclaimers like “不复刻具体人物” or empty field labels into the video prompt itself):

- **T2V order**: (1) duration, aspect ratio, overall visual style; (2) subject and immutable visual anchors; (3) environment, depth layers, time, light, palette, and materials; (4) chronological shot blocks with opening state, action path, expression, camera movement, ending state, and transition; (5) pacing, effects, dialogue/SFX/ambience intent; (6) continuity requirements.
- **I2V / FLF2V order**: Lead directly with motion trajectory, expression/lighting evolution, camera choreography, audio cues, and transition pacing without repeating static appearance already fixed by the reference keyframe(s).

**首尾对，途中也要对。** 例如创作者说“竖屏慢慢推近，她抬眼时帽檐别切掉，给左上方留口气”，逐镜核对人物的屏位、视线前方和动作最大幅度时的裁边。已经确定人物在画右，就写成“镜头缓缓推近，人物仍在画右；抬眼时左上留空，帽檐始终完整”。按画面左右，不按演员自身左右；有意贴边或反向留白时保留原意。不要让创作者填表。

For `recreate` (default), put only confirmed spatial relations in `shots[].composition`. The synthesized Chinese I2V/FLF2V copy carries them after that shot's camera move, skipping exact repeats of global invariants after trimming. Leave unknowns, evidence IDs, image paths, source identities and style notes out of this field; it is prose, not an attachment slot. For transfer, repair or optimization, write the approved **target** framing directly in the mode-specific prompt. Check authored Chinese, English and target overrides separately; the compiler does not rewrite them or infer safe margins from pixels.

For `--target h3`, the only final copy surface is the six-section `prompt_native.txt`, following the [H3 handoff](model-adapters.md). The following bilingual outputs remain local review aids in that mode.

For other targets, compile the final copy surfaces as exactly two files and two fenced blocks in this exact order:

1. Chinese block/file `prompt_zh.txt`: `中文正面提示词` (followed by `中文负面提示词` when negative constraints are present).
2. English block/file `prompt_en.txt`: `English Positive Prompt` (followed by `English Negative Prompt` when negative constraints are present).

For bundle profiles where `supports_negative_prompt` is `false` (Seedance, MiniMax, Veo, Sora), prefer folding essential stability guards into positive visible outcomes and leaving `negative_constraints` empty unless the user explicitly asks for negative prompts.

The English pair must be a faithful semantic rendering of the Chinese pair, not a shorter summary. Preserve measurable timing, subject and camera trajectories, audio intent, continuity anchors, and explicit uncertainties. Do not add details unsupported by the evidence.
