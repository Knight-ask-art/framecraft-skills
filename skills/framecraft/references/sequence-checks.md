# 序列检查范围

只在需要离线校验时使用。运行 `python -B skills/framecraft/scripts/validate_spec.py --sequence plan.json --json`。沿用 `framecraft.sequence/1`，只含版本号也可以是草稿。下列细化字段是可选的协作约定。完整性、实际附件、画面和混音另核。

- `shots` 按剪辑顺序排列，使用唯一非空字符串 id。每镜一项。节拍用 `beats` 和 `beat_ids` 多对多对应，子拍可在节拍说明中标明触发与反应。定剪交接写根级 `edit_complete: true`，第二镜起把每刀动机写在接收镜的 `cut_reason`，用短句或含非空说明文字的对象（如 `why`、`reason`、`description`、`motivation`、`text`、`说明`、`理由`，不能仅填编号等元数据；兼容别名 `cut_motivation` 仅在未写 `cut_reason` 时生效）。局部定刀可只在接收镜写 `cut_in: true`，连续镜内分段用 false。开场不算切入。
- 相邻唯一镜号且场号相同（或都省略）时，比前镜 `state_out` 和后镜 `state_in` 的同名实体。简单值直接比较，细分用实体到属性的映射，只比共有属性。属性值作为完整 JSON 事实，未知用 null 或省略，别用自然语言近义改写同一状态。顶层散文、列表和异形记录由人读。镜内改变写到本镜末态。时间或空间不连续可在后一镜标 `continuous: false` 并注理由，仍核对切点和绑定。
- 刀间变化在根级 `state_transitions` 写 `from_shot`、`to_shot`、`entity`（字符串或含 id 的对象）、`attribute`（简单值省略）和 `cause`。给出 `before` 或 `after` 时必须匹配。故意断开可在同范围写 `intentional_exception: true`，或在 `continuity_exceptions` 按同样定位写 `reason`。不得用一个例外放行整场。
- 只把需要在交界保持的方向写入 `screen_direction`。同向定义的 `axis_id` 配 `axis_side` 表示机位在有向轴的哪侧。若还要锁同一人的屏位，用 `entity` 字符串和 `screen_side`。方向写 left / right 或画左 / 画右。换对手或重定轴就更新轴号。受控调度、跳切、主动越轴可在接收镜的方向对象内写 `intentional_exception: true` 并另记理由。眼神落点、转头与出入画边缘不能直接当屏位。
- 核根级、镜条目和内嵌 `shot_spec` 的 `references`。完整记录含 reference_id、role、allowed_attributes、forbidden_attributes、verified_attached 和 grounding_status。真正核过该请求的附件才确认。显式承诺 `claims_identity_binding: true` 却声明未附图为错误。仅拟用作身份参考会沿用未核验警告。
- 两轨用事件数组或带 events 的对象。一个事件只用一组 in/out 或 start/end，成片同一时基，数字为秒，未定时可写非空事件名。事件 id 在本轨唯一，声音的 shot_id 指声源所归镜。J 或 L 声明放根级 audio_overlap（对象或数组）或轨内 overlaps 数组。只核能确定的归属与硬切交点。并轨、底声、叠化、全静音范围、轨内 tracks 细节和未定时刻由人复核。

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
