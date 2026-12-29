# 精剪交接：从确认的切点到编辑时间线

此入口只在用户要把已确认素材/切点交给剪辑软件或后期协作者时使用，独立于 `concat`，无需重编码或再次生成。助理整理，用户确认仍有待核的项；不要根据文件名、预估时长或字幕自动猜入出点。先核读源文件时长与实际播放方向/帧率，再锁顺序、镜号、源素材入出点、全片入出点。源素材不足、变速、叠画、过渡或多视频轨先标给编辑，不造假的精确时间。

已有资产编号或工程布局时沿用；整包可参考 `skills/asset-bible/references/project-layout.md` 的可选目录、版本索引与已选顺序清单。不要按文件名自动选片；独立使用本页即可。

## 最小交接

- 画面：镜号、素材标识/本地路径、源 in/out、全片 in/out（半开区间）；保留重复素材但镜号不同。需要变速/转场/贴字/分区调色另列镜号、时间、倍率或待核、图层位置与遮挡、保留项及复验，不混进视频模型词。
- 对白：说话人、逐字原句、全片起止、露嘴同期（on_camera）/场内画外（OS）/非现场叙述（VO）。从声音设计交来已核对的声线、原声许可及拟音、声桥余量；先按声音原速核实音节和收尾。不得把合成声线冒称人物原声；TTS、对口型另需宿主有实际工具、授权与确认，不能用质检代替。
- 字幕：只将实际核对过的文字与起止输出 SRT；没有音频或无法实听时给待核清单，不把拟定台词当自动转录。压制字幕前先区分已有字幕、编辑轨与新轨，不重复叠加。
- 音乐/混音：仅交已获准的现有音轨及 cue/编辑备注，含进入、退出、淡化、人声避让和真实听审；不代做混音或生成音乐，不把无配乐误作全静音。全静音窗口切净底声、尾响、音乐和人声，注明恢复首声；未经批准不补声。

## 本地文本导出（手工 NLE 交接，不是原生工程）

从包根目录运行：

```sh
python skills/video-roughcut-qc/scripts/export_edit_handoff.py confirmed.json --output-dir handoff
# 另有已核实字幕时才加 --srt
python skills/video-roughcut-qc/scripts/export_edit_handoff.py confirmed.json --output-dir handoff_with_subtitles --srt
```

技能独立安装时用 `python scripts/export_edit_handoff.py ...`。输出为 UTF-8 BOM CSV，分别是 timeline.csv、dialogue.csv、audio_cues.csv；可选 UTF-8 SRT（无 BOM）。CSV 为通用后期清单，不保证剪映、Premiere、Resolve、FCP 原生导入、帧精确对齐或重建工程；需实际在编辑器核对时基、源素材与最终播放，必要时手工导入/对齐。保持原媒体和工程。脚本不读取源媒体、不检查字幕与音频同步、不联网、不转录。源路径列仅作本地素材标识，不接受协议或网络路径；冒号文件名以 `./take:01.mp4` 明示本地，避免被解释成协议。以毫秒整数输入，禁止浮点、布尔、负数、超24小时；不同镜号可复用同一素材，单画面轨不能重叠，允许明确空档；无变速的源长度须等于时间线长度。音频可跨切、彼此重叠；字幕单轨不重叠。CSV 公式开头的文本加单引号防表格执行（不是对白改写）；逐字字幕用 SRT。新输出目录父目录须已存在，不覆盖既有文件。

经用户确认的 JSON 示例（时码仅示范）：

```json
{
  "schema": "framecraft.edit-handoff/1",
  "approved": true,
  "duration_ms": 5000,
  "no_bgm": true,
  "clips": [
    {"shot_id": "S01", "source": "take01.mp4", "source_in_ms": 1000, "source_out_ms": 6000, "timeline_in_ms": 0, "timeline_out_ms": 5000}
  ],
  "dialogue": [
    {"in_ms": 800, "out_ms": 2000, "kind": "OS", "speaker": "甲", "text": "走吧。"}
  ],
  "audio_cues": [
    {"in_ms": 0, "out_ms": 4000, "kind": "ambience", "note": "室内底声，实听核对"}
  ],
  "silent_windows": [{"in_ms": 4000, "out_ms": 5000}],
  "subtitles": [
    {"in_ms": 800, "out_ms": 2000, "text": "走吧。", "verified": true}
  ]
}
```

`approved` 与字幕的 `verified` 不是自动授权或听审证明，由真实确认结果填写；错误/未确认不要置 true。对白可选 `voice_ref`（已授权声线标识或待选）与 `sync_note`（口型/停顿复核备注）；音频可选 `track`（编辑轨标识）和 `source`（本地已授权素材标识，脚本不打开）。音频 kind 为 BGM、ambience、foley、sfx 或 mix_note；mix_note 仅标操作备注、不视为可听轨。全静音区间自动列入 audio_cues，可用 `resume` 填确认的恢复首声（非片末且未填写则标待核）；`no_bgm: true` 自动增加全片禁配乐 cue。未知字段与重复JSON键不静默忽略。没有某项可省略；`--srt` 仅处理独立已核对字幕行，不从 dialogue 推断字幕；同一字幕可有多行，但不能含空行、时码分隔符或控制字符。确认信息不足时先交文字待核表，不执行导出。
