---
name: video-prompt-reverse
description: "Reverse-engineer a supplied video into a shot-by-shot generation specification, timestamped evidence frames, and paired Chinese-English prompt packages (T2V, I2V, FLF2V). Use for requests such as 视频反推提示词, 视频转提示词, 从视频生成提示词, 连续抽帧核对短动作与片尾、逐镜头反推, 分镜拆解, 借运镜与剪辑节奏, 根据生成视频修词, or video-to-prompt; supports generic, Seedance (即梦), MiniMax (海螺), Veo, Kling (可灵), Wan (万相), Sora, with HappyWan via handoff only, and both interactive repair and bounded optimization loops. Do not use for ordinary video summaries or basic transcription."
---

# 参考视频拆镜与提示词反推

## 影视包入口

先区分“从视频提取什么”和“最终交给哪个模型”。只借运镜时交付镜头起止、移动相对方向、速度变化、遮挡和切点，把新人物动作对齐节奏。没有新主体时提供可替换模板。只给台词或摘要的任务不启动反推。用户只要中文或只要单镜时，保留完整内部证据，面向用户只交对应部分。

长稿对照源片逐镜核验，分别记录看见的事实、听见的声音和用户想改的部分。不能访问音轨时不得猜台词。未提供必要源片时索取素材，不编造时间戳。抽帧、生成接触表前检查本地 Python、FFmpeg 和 ffprobe。只有静帧时仅分析静态内容。回片修词按动作事件对齐时间，不把整体延迟误判成每镜动作错误。

短动作与片尾叠影先在原速定位，再对照前后连续帧。速览没有拍到松手、抓握或火星离开，不能据此判漏演。分别核起点、接触对象、相对位移、脱离与下一镜状态。仅诊断就给证据和最小修复建议，不继续编译双语提示词。

**分清切点、动作证据与生成参考。** 等距中帧只作抽样，显著区域不直接当人物框。遇到倒置、遮挡或甩镜，逐帧核切前切后的方向、遮挡范围和主体何时可辨。切点落在模糊过渡中时，另记最近的清晰构图和动作帧，保留原剪辑帧界。分列原片所见与改编目标，前后景对调或新增遮满画面的要求只写入改编。首尾都看不清主体时，先找段内清晰锚点，按获准模式拆出过渡或留给剪辑，不让两张空景承担人物连续性。

在本技能目录使用 [probe_video.py](scripts/probe_video.py)，每次给新目录。以下两种抽法任选，均保留闪白帧。只限制抽图窗口，场景分析和可选音轨仍覆盖全片。

```sh
python scripts/probe_video.py clip.mp4 --output-dir detail --frame-range 96 120 --contact-sheet
python scripts/probe_video.py clip.mp4 --output-dir end-check --tail-frames 24 --contact-sheet
```

从 0 起按解码显示顺序取帧，前例含 f96 至 f119。按 `video_manifest.json` 的 `frames[].source_index` 与 `timestamp` 查源帧号和时间，文件序号仅为本次抽取次序。片尾不足指定帧数则取全片。超出预算时缩小区间或明确提高 `--max-frames`，不稀疏抽取。区间外镜头可能没有配图。变帧率看实际时间戳，几何信息不明先核实来源，不擅自指定像素比例。

**整包交接**：下面的相对链接只适用于完整技能包。只传所选镜头的依据、获准借用的部分和明确要改的内容。只要反推就停在本模块，不多交一份正向稿。

- 文戏、微表情和对白按证据交 `$performance-and-acting` 对齐节拍。仅明确指定 H3 时交 [MiniMax H3 单片段提示词](../tudou-single-h3/SKILL.md) 编译，未选平台保留自然语言。
- 虚构武戏、追逐和高速位移交 [动作编排](../action-choreography/SKILL.md) 对齐起始屏位、轨迹、借位和非接触反应。
- 明确指定即梦 Seedance，交 [Seedance 导演](../seedance-director/SKILL.md) 整理镜头顺序、分镜板时序或排障；明确指定 Kling，交 [可灵视频](../kling-video/SKILL.md) 整理运动变化与声画关系；明确指定 HappyWan / HappyWan-Prime，交 [HappyWan 视频](../happywan-video/SKILL.md) 整理单首帧运动、长单条分段与原生音画。只按指定平台合并一次。
- 本地实片的多段合成、规格、黑场、静音或响度检查交 [粗剪质检](../video-roughcut-qc/SKILL.md)，按已确认顺序先预演，不把技术检测当作表演复核。

单独安装时只用宿主可用的同名模块。缺少协作模块就按已有证据交本模块能做的反推稿或首帧要求，说明缺口，不假称已调用、生成或测量。外部生成、自动循环和上传素材须有用户授权，示例配置不直接执行。

本地适配基于 [LunarXuan 原版](https://github.com/LunarXuan/video-prompt-reverse/tree/bec3e4474f95f3995ed2ec720ad9cb9d3073a812)，保留 [MIT 许可](LICENSE)。

Turn a reference video into an executable, evidence-linked generation package. Distinguish semantic recreation from exact reconstruction: a text prompt preserves scene logic, action, camera language, pacing, and style, but cannot guarantee frame-identical output. Escalate to I2V/FLF2V keyframes or control signals when identity, geometry, or motion fidelity matters.

## Invocation cues

Treat “视频反推提示词” and equivalents (“视频转提示词”, “从视频生成提示词”, “视频逆向提示词”, “逐镜头反推”, “分镜拆解并生成提示词”, “借运镜/节奏”, “对照生成视频修词”, “video-to-prompt”) as direct requests to use this skill. The user may specify a target model (`seedance`/即梦, `minimax`/通用海螺, `h3`/中文单镜, `veo`, `kling`/可灵, `wan`/万相, `sora`, or `generic`) and a generation mode (`t2v`, `i2v`, or `flf2v`). HappyWan / HappyWan-Prime 仅走整包交接，取证后交 `$happywan-video`，不使用 `--target wan` 或编造 `--target happywan`。

## Choose the intent & generation mode

1. **Task intent (`intent.task_mode`)**:
   - **Recreate (`recreate`, default)**: Preserve subject logic, scene, motion, camera choreography, pacing, and visual style.
   - **Transfer (`transfer`)**: Borrow camera choreography, editing rhythm, lighting, or visual style for a new subject/story; strip original people, brands, logos, copyrighted dialogue, and story facts.
   - **Interactive Repair (`repair`)**: When a user brings back a generated video (e.g., from Seedance, Kling, Veo, or Hailuo web UI) alongside the reference and previous prompt, probe both clips, inspect matching timestamps side by side, pinpoint the 1–2 root-cause shot/motion/camera deviations, preserve working clauses, and emit surgical prompt revisions without rewriting from scratch.
   - **Bounded Automated Optimization (`optimize`)**: When callable CLI generator and evaluator adapters are authorized, run `scripts/closed_loop.py` per [references/optimization-loop.md](references/optimization-loop.md).
2. **Generation mode (`intent.generation_mode` / `--mode`)**:
   - **`t2v` (default)**: Full text-to-video prompt including scene, appearance anchors, lighting, motion, camera, and audio.
   - **`i2v`**: Image-to-video from an opening frame — export per-shot opening keyframes (`keyframes/S01_first.jpg`) and write **motion-first** prompts without wasting tokens repeating static appearance.
   - **`flf2v`**: First-last-frame-to-video — export opening and closing keyframes per shot and focus the prompt on transition trajectory, intermediate beats, camera path, and pacing.

If the target model is absent, use `generic`. If the requested fidelity is unclear, default to semantic and cinematic similarity, not pixel reconstruction.

## Synergy with `$image-prompt-reverse` (optional I2V handoff)

When the user wants to **swap subjects or restyle a video while keeping high visual and camera fidelity**, recommend the two-skill I2V pipeline:
1. Run `$video-prompt-reverse` with `--mode i2v` (or `flf2v`) to split shots, extract clean `keyframes/S01_first.jpg`, and produce a motion-first prompt.
2. Hand the opening keyframe to `$image-prompt-reverse` (style or composition transfer) to generate a clean, original opening frame.
3. Feed that new opening frame + this skill's `i2v` prompt into the target video generator.

## Analyze the source

1. Inspect the source without altering it. Record its SHA-256, duration, frame rate, resolution, audio presence, and sampling timestamps. Run `scripts/probe_video.py` with `--contact-sheet` when `ffprobe` and `ffmpeg` are available:
   ```text
   python scripts/probe_video.py VIDEO.mp4 --output-dir work/probe --contact-sheet
   ```
2. Use the generated timestamped contact sheet(s) and `shot_intervals` to map scene cuts, pacing, and motion trajectories efficiently. Select a concise final evidence set (4–12 unedited source frames by default, covering opening states, key action/expression/camera changes, transitions, and ending states; use contact sheets when >12 frames are essential). For videos longer than 30 seconds, analyze scene-aligned chunks; use short 3–10 second subclips for dense action, then reconcile into one timeline.
3. Inspect enough frames to distinguish subject motion from camera motion. Use `--extract-audio` or a transcript when dialogue, SFX, or music beats drive cuts.
4. Build the structured record per [references/analysis-contract.md](references/analysis-contract.md). Write fluent, generator-ready Chinese prose into `chinese_prompt` (optional but preferred over mechanical stitching) and semantically aligned English prose into `english_prompt`. Never inject meta-disclaimers or empty field labels into the video prompt text. Validate with `scripts/validate_spec.py` before compiling.
5. Mark uncertain or inferred attributes explicitly. Never fabricate focal length, lighting rigs, off-screen action, or dialogue when evidence does not support them.

The probe follows decoded frame timestamps, including for variable-frame-rate sources. Use the opening and ending timestamps from each shot interval as the first choices for keyframe evidence. The sampler prioritizes those frames within `--max-frames`. For a densely edited clip, raise the limit or probe shorter sections if you need more evidence. For an ambiguous flash, inspect `sampling.scene_candidates` and rerun with `--flash-corr-threshold 1` to review the raw FFmpeg cuts. `--min-shot-duration` is opt-in and defaults to zero.

**多轨先确认要听哪一轨。** 原声、译配和解说可能在同一刀前后给出不同提示。用 `ffprobe -v error -select_streams a -show_streams -of json VIDEO.mov` 查每条音轨的全局 `index`，核对用途后用 `--extract-audio --audio-stream-index 2` 指定索引为 2 的轨（不是第二条音轨），清单记入 `audio.source_stream_index`。逐轨复核用不同输出目录。不指定时仍由 FFmpeg 自动选一轨，不会混合各轨，也不能把自动结果当指定原声；归属不清先问。

**先对齐声音再判切点。** `--extract-audio` 不补静音，WAV 自身不保留原片时间码。按 `video_manifest.json` 的 `audio.timeline_start_seconds + WAV 内秒数` 对照 `shot_intervals`，不再加容器起点或画面起点。例如偏移 0.60 秒时，WAV 的 0.10 秒对应片内 0.70 秒。这里对齐的是样本，不代表首个响声或台词。多音轨未指定、所选轨时间戳断裂或无法核实时偏移为 `null`；旧清单缺字段也不能当 0，先对照原片确认。

**先分清查阅图与条件帧。** 接触表（`contact_sheet`）留作查阅，构图样例（`extraction_only`）只借布局，不用作首尾帧。图生视频逐镜核对干净首帧，标作 `opening`；首尾帧模式再标出稍后的 `ending`。同一职责有多张候选时，按已确认用途指定同镜证据 ID，不按图库顺序猜。旧记录只写了 `keyframe` 时先核对实际画面；未能确认就暂停交接。

**宽银幕先核显示比例。** 720×576 不一定是 5:4。像素宽高比为 64:45 时，应按 16:9 看主体占幅、对称轴与两侧保护区，别用居中裁切补救。探测脚本对已核实的恒定非方像素输出方像素查阅帧，保留整个画面；接触表只供查阅。把 `video_manifest.json` 的 `source` 整段沿用到逐镜记录，原宽高仍是存储尺寸。编译时复核其中的 `verified_geometry` 与源摘要、时间和尺寸是否一致，不会重新读取原片。旧记录没有此字段仍按存储尺寸，已知或疑似变形宽银幕先重新探测。像素比不明、非方像素叠加旋转或显示几何冲突时，先核原片，不猜比例或改动用户原稿。

探测会额外逐帧核对一次尺寸与像素比，`--max-frames` 只限制导出的帧数，不减少核对时间。几何中途变化时先确认分段再分别分析，不按首帧套全片。

## Compile the deliverables

HappyWan 跳过本节 CLI 编译。Read [references/model-adapters.md](references/model-adapters.md) only for requested target models (`generic`, `seedance`, `minimax`, `h3`, `veo`, `kling`, `wan`, `sora`). Run:

```text
python scripts/compile_prompt.py SPEC.json --target generic --mode t2v --output-dir OUTPUT
```

Check `supports_negative_prompt` in `references/model_profiles.json`:
- For targets that support dedicated negative prompts (`kling`, `wan`, `generic` when tool supports it), populate targeted `negative_constraints` grouped by failure risk (`identity`, `anatomy`, `wardrobe_props`, `environment`, `motion_physics`, `camera_editing`, `rendering`) plus aligned `english_prompt.negative`.
- Where this bundle folds stability into positive prose (`seedance`, `minimax`, `h3`, `veo`, `sora`), fold critical stability guards into positive visible descriptions and leave `negative_constraints` empty unless the user explicitly asks for negative prompts.

**指定 H3**：按[动作预算与单镜交接](references/model-adapters.md)核对角色、起落、声画、画幅和时长。日常直接交给 `tudou-single-h3` 编排；已有单镜记录可选 `--target h3`，只交 `prompt_native.txt` 的六段正文。无法核对就停在所缺事实，不补造对白，也不用通用 `--target minimax` 的英文草稿顶替。

For other reverse-engineering packages, return:

- a chronological shot table (exact interval, size, angle, composition, camera motion, action/expression, lighting, audio cue, transition, confidence);
- narrative and pacing logic, visual invariants, and shot-to-shot continuity anchors;
- an inline visual-evidence gallery placed immediately before the prompt blocks, displaying every curated frame (or contact sheet) with shot ID, timestamp, and absolute compiled path;
- for `i2v` / `flf2v`, list the exported keyframe paths in `keyframes/`;
- exactly two directly copyable fenced blocks in order: first the Chinese block (`prompt_zh.txt`), then the English block (`prompt_en.txt`), keeping each language's positive and optional negative prompt together;
- a reproducibility summary referencing `reproducibility.json` (hashes, target/profile version, generation mode, duration, aspect ratio, and unresolved uncertainties).

Do not claim that a prompt is the source video's original prompt. Call it a reverse-engineered generation specification.

## Optimize against a target model

- **Web-UI / Interactive Repair**: Compare frames from the reference and generated `.mp4` at aligned timestamps, diagnose 1–2 concrete gaps (e.g., reversed pan direction, cut-off subject, slow pacing), keep working clauses intact, and return the patched prompt.
- **Automated Bounded Loop**: Read [references/optimization-loop.md](references/optimization-loop.md) before running `scripts/closed_loop.py`. Lock one target model/version and explicit generator/evaluator command adapters. Preserve every candidate and score. Stop on target score, max iterations, plateau, or adapter failure; escalate to keyframes or control workflows when text-only optimization plateaus.
