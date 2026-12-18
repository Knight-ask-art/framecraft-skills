# 序列检查范围

只在需要离线校验时使用。运行 `python -B skills/framecraft/scripts/validate_spec.py --sequence plan.json --json`。沿用 `framecraft.sequence/1`，只含版本号也可以是草稿。下列细化字段是可选的协作约定。完整性、实际附件、画面和混音另核。

- `shots` 按剪辑顺序排列，使用唯一非空字符串 id。每镜一项。节拍用 `beats` 和 `beat_ids` 多对多对应，子拍可在节拍说明中标明触发与反应。定剪交接写根级 `edit_complete: true`，第二镜起把每刀动机写在接收镜的 `cut_reason`，用短句或含非空说明文字的对象（如 `why`、`reason`、`description`、`motivation`、`text`、`说明`、`理由`，不能仅填编号等元数据；兼容别名 `cut_motivation` 仅在未写 `cut_reason` 时生效）。局部定刀可只在接收镜写 `cut_in: true`，连续镜内分段用 false。开场不算切入。
- 相邻唯一镜号且场号相同（或都省略）时，比前镜 `state_out` 和后镜 `state_in` 的同名实体。简单值直接比较，细分用实体到属性的映射，只比共有属性。属性值作为完整 JSON 事实，未知用 null 或省略，别用自然语言近义改写同一状态。顶层散文、列表和异形记录由人读。镜内改变写到本镜末态。时间或空间不连续可在后一镜标 `continuous: false` 并注理由，仍核对切点和绑定。
- 刀间变化在根级 `state_transitions` 写 `from_shot`、`to_shot`、`entity`（字符串或含 id 的对象）、`attribute`（简单值省略）和 `cause`。给出 `before` 或 `after` 时必须匹配。故意断开可在同范围写 `intentional_exception: true`，或在 `continuity_exceptions` 按同样定位写 `reason`。不得用一个例外放行整场。
- 只把需要在交界保持的方向写入 `screen_direction`。同向定义的 `axis_id` 配 `axis_side` 表示机位在有向轴的哪侧。若还要锁同一人的屏位，用 `entity` 字符串和 `screen_side`。方向写 left / right 或画左 / 画右。换对手或重定轴就更新轴号。受控调度、跳切、主动越轴可在接收镜的方向对象内写 `intentional_exception: true` 并另记理由。眼神落点、转头与出入画边缘不能直接当屏位。
- 核根级、镜条目和内嵌 `shot_spec` 的 `references`。完整记录含 reference_id、role、allowed_attributes、forbidden_attributes、verified_attached 和 grounding_status。真正核过该请求的附件才确认。显式承诺 `claims_identity_binding: true` 却声明未附图为错误。仅拟用作身份参考会沿用未核验警告。
- 两轨用事件数组或带 events 的对象。一个事件只用一组 in/out 或 start/end，成片同一时基，数字为秒，未定时可写非空事件名。事件 id 在本轨唯一，声音的 shot_id 指声源所归镜。J 或 L 声明放根级 audio_overlap（对象或数组）或轨内 overlaps 数组。只核能确定的归属与硬切交点。并轨、叠化、轨内 tracks、未定时刻与实际可听性由人复核。

## 片段与声音的可选检查

- 也可用 `--shot` 检查单条。序列根用成片秒，镜条目和其 `shot_spec` 共用从零开始的镜内秒。全局禁令和定剪状态向下生效，局部 false 不解锁。各镜独立，不把根级时窗直接套给镜内事件。要核跨镜冲突，先把有关窗口和声音放在同一成片时基。
- `duration_s` 或 `duration` 为有限正秒数，两处已知值要一致。省略、null 或非空文字时长不推算。用 `beats`、`events`、`dialogue`、`sound_cues` 或 `audio_events` 数组，拍内也可列 events、dialogue、sound_cues，仍按所属时基。每项只写一组 start/end 或 in/out，非空文字可作事件标记，未知端点省略。数字区间左闭右开，结束严格晚于开始。已知时长才查端点范围。旧序列两轨仍允许瞬时标记。边界、时长一致和重叠判定仅容许十亿分之一秒的浮点误差。
- 禁令 `no_music`、`no_dialogue`、`full_silence` 只用布尔值。全静音窗口列在 `full_silence_windows`，简写 `silence_windows` 默认全静音，可用 mode 指定其中一条禁令。只比已知且真正相交的区间。禁配乐只查 kind 为 score、non_diegetic_music 或同名字段下有时段的配乐事件，不禁现场音乐。禁对白只查非空台词或明确可听的对白。
- 用 kind（或 type）声明声音。全静音还查 foley、sfx、sound_effect、room_tone、ambience、ambient、environment、music、diegetic_music、breath、reverb、voiceover 及显式 `audible: true` 的事件。未知类型不靠描述猜声源。静音或停用行用 `muted: true`、`audible: false` 或 `enabled: false`，仍核时窗。画面轨与节拍本身只核时间。
- `dialogue` 或 kind 为 dialogue 的事件用 text（兼容 line、dialogue）记原句，speaker 用非空字符串或含 id 的对象。明确文本对象、已定时的对白或定剪的对白须绑定发声者。草稿散句可先写字符串。独立台词分行，按同一发声者比区间，允许异人抢话。跨表引用同一句可共用 utterance_id，或保持相同 id、区间与台词字段。未知语速、气口和声源余量回到[视频与声音执行核](video-audio-core.md)人工复核。
- 序列、镜条目、内嵌或独立镜头的 references 中，first_frame 或 last_frame 仅在显式承诺 `claims_frame_binding`、`start_frame_bound` 或 `end_frame_bound` 为 true 且 verified_attached 为 false 或 grounding_status 为 missing_attachment 时报帧绑定冲突。标志必须用布尔值。没有报错不代表已提交。

以下为一个刀口的虚构交接，数值仅用于检验。改成 J 时也要换声源归属。

~~~json
{
  "schema_version": "framecraft.sequence/1",
  "edit_complete": true,
  "shots": [
    {"id":"甲","state_out":{"牌":{"持有人":"乙"}}},
    {"id":"乙","state_in":{"牌":{"持有人":"乙"}},"cut_reason":"尾字未落，先看乙是否松手"}
  ],
  "picture_timeline": [{"id":"p","shot_id":"甲","in":0,"out":2},{"id":"q","shot_id":"乙","in":2,"out":5}],
  "audio_timeline": {"events":[{"id":"a","shot_id":"甲","start":1,"end":3}]},
  "audio_overlap": {"kind":"L-cut","audio_id":"a","from_picture":"p","to_picture":"q"}
}
~~~

错误看 diagnostics 的 code 和 path。检查通过仅表示没有发现已覆盖的冲突。不得把结构字段作为画内文字或生成指令。
