# 本地粗剪操作卡

以下命令从技能目录运行。在包根目录运行时，把 `scripts/roughcut_qc.py` 换成 `skills/video-roughcut-qc/scripts/roughcut_qc.py`。Python 3.9+ 标准库，媒体命令另需 PATH 中的 FFmpeg 与 ffprobe。只读分析和预演不写媒体文件。工具只接受本地路径，不接网址、播放列表、任意滤镜或自定义命令。使用可信本地磁盘和素材，不使用映射的网络盘。

## 先查一镜

```text
python scripts/roughcut_qc.py probe A.mp4
python scripts/roughcut_qc.py verify A.mp4 --expect-duration 4 --expect-size 1920x1080 --expect-fps 25 --expect-audio present
python scripts/roughcut_qc.py verify mix.mp4 --expect-stereo-signal
python scripts/roughcut_qc.py verify cue.mov --expect-mono-window 1.500 1.750 4
python scripts/roughcut_qc.py verify A.mp4 --expect-fps 25 --expect-cadence 25
python scripts/roughcut_qc.py verify phone.mp4 --expect-size 1920x1080 --expect-display-size 1080x1920
```

预期条件都可省略。无声片可指定 `--expect-audio absent`。时长以视频轨为先，缺失时标明容器回退；容差一帧加 1 ms。帧率比较精确分数，例如 `30000/1001` 而非四舍五入的 29.97。支持 MP4、M4V、MOV、MKV、WebM、AVI 的单视频、至多单音轨文件。

- **平均帧率与固定节奏分开验**：`--expect-fps` 只比对 [avg_frame_rate](https://ffmpeg.org/doxygen/7.1/structAVStream.html)（`fps` / `fps_fraction`）。例如每帧 40 ms 与 20/60 ms 交替都能平均 25 fps。要核对每一帧的呈现间隔，用 `--expect-cadence 25`；交付同时要求平均值时，两项并用。不能用 `nominal_fps`、包的解码顺序或容器时长代替。
- **怎么看回执**：只有指定节奏才额外逐帧读 [PTS 与 duration](https://ffmpeg.org/doxygen/7.1/structAVFrame.html)。`cadence` 里的 `time_base` 表示每刻度的秒数；`min_ticks` / `max_ticks` 是最短和最长呈现间隔（含尾帧）。`mismatch` 时按 `first_mismatch` 的帧号（从 1 起）、相对秒和刻度数定位首次无法对齐的间隔。`compatible` 只说明观测时间与目标相容，不证明画面内容无重复、实际播放流畅或可直接拼接。
- **量化与暂停**：整段帧起点和视频轨终点须能由同一匀速网格按同一相位取整；例如 1 ms 时基的 `30000/1001` 可出现 33、34 ms，不逐帧放宽误差。末帧报告时长与轨末减末帧 PTS 若只因非整数步长存在向下、向上两个相邻取整值且全程合网格，列为 `review`（`cadence_tail_rounding`），同时给出 `last_duration_ticks` 和 `last_interval_ticks`。其余尾部证据冲突、时间戳重复或倒退、时基过粗、缺视频轨起点/时长/帧数、帧记录不全或解码计数不符均 `hold`，不靠估算放行。须完整核对 3–2,304,000 帧；部分封装或旧版 ffprobe 不提供所需字段。
- **手机竖片**：`--expect-size` 仍核对编码宽高；`--expect-display-size` 独立核对方像素、按已核实方向播放的宽高。例中横向编码、竖向显示可以同时通过。两者都不能判断人物是否站正。`probe` 的 `stream_rotation_ccw` 只读流信息，0 不代表帧内一定没有转向。
- `verify` 的 `display` 报告逐帧检查、逆时针角度和显示宽高。仅接受无变换或完整的纯 ±90° 矩阵；只报整数角度、镜像、偏斜、平移、重复变换、仅帧内转向或中途变化都需复看。方像素未证实时不报显示宽高。请求核对显示尺寸但无法确认返回 `hold`，明确不符返回 `mismatch`。这不是对所有播放器的兼容承诺。

- `verify` 完整解码，按各轨起点的相对秒报告候选区间。近黑检测使用 FFmpeg blackdetect：像素阈值 0.10、画面比例 98%、持续至少 0.12 秒。尾部容许一帧加 2 ms，因为末帧时间戳不含帧宽；单帧闪黑不在此检测范围。
- 静音阈值 −50 dB，连续 0.20 秒，尾部容差 25 ms。音轨时长未知时尾部位置标为未知。AAC 填充可能令检测终点稍超标称时长。缺轨不是一段静音。
- **排查单边无声**：`--expect-audio present` 只核对音轨存在。明确要求立体声两边都有信号时，另加 `--expect-stereo-signal`。它要求已确认的 stereo 布局，整轨解码中左右各至少一次采样峰值**大于 −50 dBFS**（按 astats 报告精度）。两边不必同时响，也无最短持续时间；正常停顿和双单声道可以通过。单个脉冲、噪声或串音也可能过线，不能据此证明音量平衡、内容不同、相位正确、整段均有声或听感合格。
- 看 `stereo_signal.sides` 里的 `sample_peak_dbfs`，不是整轨真峰值。零峰值以 `zero_peak: true` 和空数值表示；低于或等于门槛的侧别列在 `at_or_below_threshold`。任一侧未过线、缺音轨或不是两声道都只对这项显式要求报 `mismatch`。
- 启用此项时，额外逐音频帧核对声道布局和解码样本总数。与 `--expect-audio absent` 冲突、两声道布局不明、缺 aformat / astats、统计缺失或重复、采样计数不符、采样数不足以覆盖已知音轨时长（容差一个样本）均 `hold`。编码填充计入解码样本；时长未知时仍标记 `audio_end_unknown`，不推断应有尾长。未启用此项时，不改变原有静音、响度或拼接检查。
- **指定时段的单声道折叠**：两侧都有峰值，叠加时也可能抵消。例中要求音轨第 [1.500, 1.750) 秒等权折叠后功率损失不超过 4 dB。4 是示例约定，不是通用阈值。每次只查一个已确认时段，最多 10 秒；起止和上限用非负十进制数。起点计入，终点不计，须精确落在采样边界（48 kHz 时为第 72000 到 83999 号样本，从 0 起）。
- `mono_window.loss_db` 比较窗内两侧平均功率与 (L+R)/2 的功率：10 log₁₀(2Σ(L²+R²)/Σ(L+R)²)。大于约定上限才不符；完全抵消时 `zero_fold: true`、数值为空，也报 `mismatch`。环境声仍在时个别声音也可能消失，整窗能量不能分辨声部、证明可懂度、确定抵消原因或预测具体设备的混音。按原时段复听，不自动改音频。
- 此项仅支持零起点、两轨均不超过 600 秒的立体声 PCM16LE MOV，采样率不高于 192 kHz。按 FFmpeg 可见时间线，用 ffprobe 逐帧比对应用与忽略剪辑列表时的音频时间戳、包位置、布局及样本数，再用 atrim 解出指定窗口。任一侧窗内能量为零、时间或样本证据不完整、错位、超界、重复指定、与无音轨要求冲突等均 `hold`。不推测画面里的提示时刻，不代替播放器验收。
- `loudness` 是 ebur128 对整条音轨的综合响度和真峰值。仅 `measured` 视为已测到综合值。`no_audio`、`filter_unavailable`、`no_summary`、`below_gate_or_too_short` 不填假数字。没有测到综合值不能据此断言音轨静音。
- 返回 UTF-8 JSON。退出 0 表示完成当前操作，`review` 值得复看，`dry_run` 没有导出；1 表示用户明确要求的规格不符；2 表示缺工具、参数错误或处理暂停。命令行语法错误由 argparse 打印用法。工具不会判断镜头表演、内容或平台验收。

## 按顺序拼接

```text
python scripts/roughcut_qc.py concat A.mp4 B.mp4 -o cut.mp4
python scripts/roughcut_qc.py concat --manifest edits.json -o cut.mp4 --dry-run
python scripts/roughcut_qc.py concat --manifest edits.json -o cut.mp4 --normalize --canvas 1920x1080 --fps 25
python scripts/roughcut_qc.py concat left.mp4 right.mp4 -o portrait.mp4 --normalize --canvas 1080x1920 --fps 25 --bake-rotation
```

位置参数与 `--manifest` 二选一。清单是 UTF-8 的 .json 文件，最多 256 KiB，示例：`["镜头/02.mp4", "镜头/01.mp4", "镜头/02.mp4"]`。相对路径从清单所在目录解析。输出从当前目录解析。预演读取文件参数和必要的包时序，返回 `inputs`、`argv`、`expected`。不要粘贴执行 argv：`<LIST>` 是工具内部生成的 UTF-8/LF 清单，`<STAGED_MP4>` 是临时文件。确认方案后原命令加 `--execute`。在目标目录暂存，复测通过后用硬链接只创建新文件；文件系统不支持或目标已存在则停止，另选位置。不会替换源片或已有输出。

| 情况 | 处理 |
|---|---|
| 流可原样拼 | 只允许恒帧率 H.264，可带完整对齐的 AAC。比对轨序、编码私有数据哈希、色彩格式、时基和音频布局，还核实首关键帧、包步长、时间戳与尾包。普通 AAC 可能有负起点预卷，参数相同也不能直接拼。 |
| 尺寸、帧率、时基或预卷不兼容 | 经确认才使用 `--normalize --canvas 宽x高 --fps 帧率`。等比缩放加黑边，不裁画面；逐段按目标帧率取整（正好半帧向上），优先用视频轨刻度与时基，缺精确时钟才按报告秒数预估，仍复核实片帧数。H.264、yuv420p；有声时转 48 kHz 双声道 AAC，按取整画长补齐或截断音尾。会重编码，帧取整可能改变切点。 |
| 把播放方向写入像素 | 额外确认 `--bake-rotation`，只配合归一化。各镜须为方像素，至少一镜有纯 ±90° 转向，允许混入无转向镜头。对有转向的镜头关闭自动旋转，去掉方向矩阵，按各自方向转一次再缩放。复测要求输出画布尺寸正确、无待应用的变换。画面上下方向仍需人工复看。 |
| 有声与无声混合 | 在归一化参数之外另加 `--fill-silence` 才能在缺轨处补静音。全无音轨时保持无音轨。 |
| 用户明确要 −14 LUFS | 归一化时另加 `--lufs -14`。执行前至少一段必须测得综合响度。整条粗剪单遍 loudnorm，目标 −14 LUFS、真峰值设为 −2 dBTP；编码后实测偏差超过 1 LU、真峰值高于 −1 dBTP 或无法复测则不发布。不是双遍母带处理或平台保证。 |

限 2–32 段，每段不超过 600 秒的零起点 MOV/MP4 系素材，只含画面和可选音频；章节、额外轨道、未获准的流侧数据、声画起点不同或尾差超过 50 ms 需先处置。归一化默认限定相同色彩标签、逐行方像素 SDR yuv420p、单声道或双声道；元数据不全不能证明色准。画布边长取 16–8192 的偶数，帧率 1–120。每次子进程上限 600 秒。导出不保留原文件级元数据，不是归档备份。

源片预检和成片复测都允许声轨比画面恰好短或长 50 ms。例如 1 秒画面配 48 kHz 的 PCM，45,600 到 50,400 个采样（每声道，含两端）通过尾差检查，界外一个采样也不放行。按各轨时基与时长刻度比较，缺刻度才用报告的十进制秒；两者矛盾时暂停。这不放宽起点或流复制的包对齐要求，也不代表对白口型已对齐。

预演也要解码检查源片方向，流复制只省去重编码。按每段最多 72,000 帧、单片 `verify` 和成片复测最多 2,304,000 帧逐行核对；同路径在一次预演内只查一次。依赖本机 ffprobe 的帧级矩阵输出，格式无法识别、解码报错或超出检查预算时不据此导出。方向测试使用 FFmpeg/ffprobe 7.1.6、H.264 MP4 合成片，另需 `transpose`、`sidedata` 及测试夹具用的 `-display_rotation`、`h264_metadata`。

## 统一色彩与套卡

先把不同回片变到同一 SDR 编码，再决定全片是否需要同一个风格。只统一编码用第一条；第二条多加一份已认可的帧造色卡。都只预演，不发布视频。

```text
python scripts/roughcut_qc.py concat H3.mp4 Seedance.mp4 Kling.mp4 -o base.mp4 --normalize --canvas 1920x1080 --fps 25 --bt709
python scripts/roughcut_qc.py concat H3.mp4 Seedance.mp4 Kling.mp4 -o styled.mp4 --normalize --canvas 1920x1080 --fps 25 --bt709 --lut look.cube
```

1. **先核对源片。** `--bt709` 对照 ffprobe 流标签与每一帧。要求 8 位逐行 SDR yuv420p，范围为 tv 或 pc（pc 也接收 yuvj420p）。矩阵、原色、传递三者均为 bt709、均为 smpte170m、均为 bt470bg，或矩阵与原色为 bt709 而传递为 iec61966-2-1。信息缺失、中途变化、其他组合、PQ/HLG 或范围冲突则暂停。标签可能误写；已知是 Log、HDR 或与回片规格相冲突时，即使探测显示 SDR 也先核实，不能猜测或直接改标。
   如果源片宽或高是奇数，按获准播放方向，在色彩转换前只把亮度平面的最右列或最下行临时延展一格，沿用原有色度采样。转换和可选套卡完成后只移除临时边，再按原构图缩放补边。输出画布仍须为偶数。此路径另需 `extractplanes`、`pad`、`fillborders`、`mergeplanes` 与 `crop`，缺滤镜时预演即暂停。
2. **再核对风格。** `--lut` 只接受 `$visual-style-library` 导出的 Framecraft v1 17³/33³、红最快、全范围 BT.709 RGB 单表，文件路径相对当前目录，最多 1,300,000 字节。检查声明、端点、精确样本数、范围及逐轴单调性；不代验来源。全片只用一份，不支持遮罩或分镜强度。需保护商品、肤色或局部不变时，只做第一条或交给分区调色。
3. **确认后导出。** 先比对 `inputs[].source_color` 和 `color.target`，有 LUT 时比对 `color.lut.sha256` 与制卡回执。复用同一条命令，附 `--lut-sha256` 加预演回执的 64 位小写摘要，再加 `--execute`。带 LUT 预演可省略摘要，实际执行必须提供，缺失或内容变更一律停止；需要换卡就重新预演。仅转换不套卡时只加 `--execute`。FFmpeg 只读临时目录内已核验的同一份字节，固定文件名 `look.cube`，不是直接拼接原路径。
4. **看实片。** `colorspace` 按源矩阵、原色、传递、范围实际转换，非快速改标。套卡时先转 10 位 BT.709 限幅 YUV，再以 709 矩阵展开为全范围 16 位编码 RGB，经 `lut3d` 四面体插值一次后转回限幅 YUV；这一步在各镜缩放、补边之前。强度 0 必须是恒等网格，校验后旁路 RGB 往返。仅转换时直接输出 8 位 YUV。两条路径均为 BT.709、tv、yuv420p 的 H.264；写出前复核流和逐帧证据，见 `postcheck.color`。有损编码可能引入量化、溢出或色带，限幅标签不保证每个采样都在播出范围。对照切点两侧的中性物、肤色和暗部；同 LUT 不能修复源片曝光、白平衡、场景光向或模型风格差异。

## 多幕成片收尾与净尾核对

下列检查面向多段长单条合剪成片，属于人工与后期流程核对，不改变 `roughcut_qc.py` 的只读预演与显式 `--execute` 边界：

- **片尾净尾核对**：接续下一幕或并入总剪前，先抽检每幕最后 12–24 帧有无白底设定图回吐或异常定格。发现脏尾先裁净并以最后有效战场/场景帧补齐成净尾版，再抽取末帧交下一幕，不盲取原片末帧。
- **低清与高清跨幕对齐**：480p 与 1080p 等跨规格回片混剪时，先按目标画布统一分辨率与像素比例；手绘或动漫类低清源经用户同意可先做线条修复与超分再并流，不靠简单拉糊硬拼。
- **分幕调色保护黑白冲击段**：统一色调或叠加空间暗角渐变时，跳过全片黑白水墨与低彩度冲击段，保留冲击帧原本的明暗反差。
- **计划字幕与实片字幕分离**：分镜阶段的计划 SRT 仅作制作参考，不可直接烧录。压入硬字幕前须逐句听实片原声重校入出点、在手机小屏核对字号与底边安全区，并始终保留一份无字幕母版以便后续改字。
- **回片缺陷三层分级与有效秒数记录**：审片和返修按实际播放观感分三层处理，避免在不影响观感的细节上盲目重抽烧预算：
  - **必须修（阻断使用）**：对照认可首帧，插画角色真人化或其他锁定媒介丢失、角色分身、核心人物认错、台词归属错误、关键动作方向反转、片尾混入白底设定图；优先局部裁净或替换。
  - **优先修（先试剪辑与调声，再决定是否重抽）**：开场前戏过长、雷同正面站桩对白反复出现、动作因果看不清、配乐遮盖对白。I2V 对照首帧正常播放，查固定光下光斑随脸漂移、暗部整体抬亮变平光、发丝与衣料纹理闪烁涂抹。逐帧定位首次偏差，破坏锁定项就升为必须修。
  - **可容忍（结合播放速度与画面位置放行）**：高速运动背景短暂变形、非重点远景杂字、被叙事与文案自然兜住的非焦点微瑕；若为用户明确锁定项或商品特写，则自动升为必须修。
  - 实战迭代同步记录生成总秒数、最终采用有效秒数、单有效秒成本及损耗归因（身份、动作、台词、声音或剪辑），按同一批次已核总费用（含失败和重试）除以最终采用有效秒数。费用不明标待核，采用为零时不计算单价。仅提出改剪或重抽建议，执行另核授权。

## 自检和来源

导出后复查色块、灰阶与画面边缘。使用 LUT 时核对文件摘要。色彩流程参考 [kajisho5/color-grading-skill 固定版本的 FFmpeg 接口说明](https://github.com/kajisho5/color-grading-skill/blob/07e40a42ea7ae62d25174fd83cbd732a4f40ff5a/docs/ffmpeg-skill.md) 中的 LUT、单独改标和成片复查；本地独立实现，不调用上游程序。[MIT 原文](../LICENSE) 与下方同作者许可逐字节相同。

`python scripts/roughcut_qc.py --self-test` 仅验证标准库逻辑，不会生成素材。实际素材用 `verify` 检查，需 FFmpeg 和 ffprobe。合成片回归和工具依赖见源码中的开发指南。

上游 [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill/tree/041d3f3a8ef97c76a248ea68db72eff2271f3cf9) 固定提交 `041d3f3a8ef97c76a248ea68db72eff2271f3cf9`，参考其 `scripts/join.py` 和 `scripts/loudness.py` 关于流兼容、时间偏移和编码后复测的处理思路。这里独立实现有限的本地流程，不携带或调用上游程序。[原始 MIT 许可](../LICENSE) SHA-256：`7522b29e4d6e90f2a8fab15f07d224b1064c70692a872be9996ac1a88cf474e9`。
