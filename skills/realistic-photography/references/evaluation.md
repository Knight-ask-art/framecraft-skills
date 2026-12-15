# 验收证据、基准与回归记录

## 质量状态

- 通过：已看到成品，按该项预期检查有正面可见证据且无重大冲突。
- 待修：有可定位的矛盾或与用户目标不符的证据；先识别上游原因。不能用其他高分平均掩盖它。
- 不适用：该项与任务无关，例如不含运动物体的图无需运动拖影验证。
- 未验证：缺少图像、匹配参考、信息或工具能力；不等于失败，也不等于通过。
- G6 部分可比：如用夜间自拍评价人物细节、用专业雨夜街拍评价湿路与空间；分别标明哪些结论可支持。完整实拍匹配未验证。

## 两阶段观看

1. 普通显示尺寸：图是否符合用户要求的普通随拍、纪实、风景、商业等目的；整体亮暗是否可信，是否明显像精修剧照。不要先被高分辨率细节说服。
2. 局部：看最重要的三至六个区域，和光源账本、曝光预算、细节预算逐项核对。区分事实（某侧眼窝较亮）、推断（可能有画外补光）、未知（是否存在真实补光灯/实际算法）。不因看不到某个灯就断言不可能，不从 JPEG 精确猜测 ISO。

## 可复用记录

```text
用例 / 版本 / 任务 / 模式：
保护项与重大默认：
基准 A、候选 B（路径或可追溯来源）：
实际模型、真实支持的控制项、未知参数：
参考 A/B 条件与不可比性：
G0 合约：状态 / 可见证据
G1 世界与几何：状态 / 可见证据
G2 光场：状态 / 可见证据
G3 成像链：状态 / 可见证据
G4 色调：状态 / 可见证据
G5 整体：状态 / 可见证据
G6 参照：状态 / 可见证据
最早失效层 / 下一轮唯一主轴及必要连带变化：
用户反馈、停止原因、尚未执行的测试：
```

## 批次策略

- 文本行为测试：检查路由、合约必填项、冲突、保护项与输出。允许将文本检查标为设计检查通过，不将其等同于媒体生成通过。
- 视觉测试：实际生成或编辑、观察可见结果、记录门禁。无法看到图像、工具不支持或用户未认可时如实标注。
- 核心复测：先 R37（雨夜基准）、R38（前侧光）、R41（细节预算）、R43（无额外补光）、R49（高质量日光）、R03（编辑保护）、R16（产品字样）、R25（人物真人化交接）；覆盖弱光、正常光、非人像和编辑，避免优化雨夜却破坏其他类型。
- 验收不输出任意数字评分，除非用户专门要求定性评分；如果给分应明确是主观量表并说明依据。不能伪造人眼识别率、物理仿真精度或实测通过率。

## G7 新增记录与防退化状态

每次修复记录 O、B、C 的实际文件名/引用、轨道（edit / generate / pixel_adjustment）、能力确认、已查看状态、目标改善证据、用户是否认可，以及 `protection, overall, subject, geometry, light, material, imaging, color` 各维度的比较值 `improved / same / regressed / unknown / not_applicable`（关键维度不可设不适用）。同时记录 G0–G6。按 [anti-regression.md](anti-regression.md) 决策。任何候选未晋级时保留当前 B；不要向用户声称“已锁定”“已通过”或覆盖原图。

开发事实：此前固定雨夜生成与编辑尝试已实际失败，用户认为新图不如初始样张；本修订的状态规则与文件结构测试可以单独验证，修订后的实际生图、真实照片校准、用户验收仍未完成。无样张或无能力不是视觉通过。

## 2026-12-14 第一次复核（历史图像实查）
同尺度对比 B0、两张拒绝候选 C1/C2 和像素调整 E0：B0 头顶空间较多，带轻微微笑，外套有少量不连续高光；C1/C2 面部更靠上且表情变为无笑，头部/近肩比例变化，发丝亮线增多，外套密集高光，街灯与路面反光更抢眼。G0/G5/G7 未通过，C1/C2 均保留拒绝，未晋级；E0 仅作编辑对照，不计生成通过。真实对照：Amy Davies 2024-07-05 手机测试的 iPhone 15 Pro Max 无闪低光及人工光、Samsung S24 Ultra 无闪低光三张图实际查看，面部有方向性受光及亮暗区域细节差，不能把所有肤质强制做成均匀清楚；三图为室内且与雨夜户外条件不同，G6 部分可比。已找到两张店铺实拍出处（详见 sources），但图片链接本次无法打开，不能计作视觉对照完成。尚未执行本修订后的新生成和用户验收。

### 自主验收与用户确认的独立状态
用户要求自主复测且只接收成功候选时，允许在 G0–G6 实际通过、G7 全项有证据且未退步、目标实质改善、无用户拒绝的条件下记录「内部技术候选通过」。仍保留 B，不将内部结论写成用户认可或正式晋级。脚本分别输出 technical_candidate_pass 和 visual_pass（用户认可）；独立生图亦分别记录，像素调整永不计入。整套回归均达到技术标准后方可送交成功候选包与证据，由用户确认是否正式发布。不得因无人值守而降低视觉门槛或绕过过去明确拒绝。


## 第八轮探索性生成记录

当前对话产生两张新候选，未核实工具隐式输入范围。雨夜竖幅候选保留随拍构图与自然浅笑，但局部湿润高光和路面反光仍偏强；跨场景正午半身任务却输出横幅夜雨，直接拒绝。两图均不晋级，不算正式视觉通过。按 [场景切换](scene-transfer.md) 修订执行；当前修订尚未实图复验，保留 0/17 正式槽位、视频未验证的状态。

## 第九轮探索（2026-12-14）
以 B0 的可见构图与材质取舍缩短了雨夜复测提示。当前原生上下文工具产生一张白天河边自拍（目标场景失败）、一张横幅雨夜自拍（场景返回正确，但 3:4 画幅不满足，湿润反射仍突出）。两图拒绝，不将白天错误结果改标成日光正式用例，不将横幅裁剪后冒充独立竖图。实际隐式输入、执行提示和身份绑定均未核实；不宣称纯文本/同身份/严格编辑测试已通过。固定 B0 未修改。复测须真正独立输入，不再重复本次同一上下文路径。

## Round 10 exploratory results (2026-12-14)

R10-A: intended rainy store and 3:4 framing returned. Compared to B0 and the rejected ninth-round horizontal image, foreground pavement is less uniformly reflective; however the face still reads as comparatively polished and the directional light contrast remains insufficient for the intended ordinary phone capture. No promotion. R10-B/C did not establish the requested new lighting/environment; R10-C returned a different scene entirely. No formal release slot is filled by these exploratory images. No new real-photo comparison or video test was completed. The source-route guard is corrected; the new prompt recipe has not been generated on a verified isolated path.

## Round 11 observation

The gym output is a scene-level improvement in exploration: the expected shirt, seated setting, high windows, and strongly asymmetric daylight appear. The framing remains close to a self-shot rather than a clearly independent observer viewpoint; the very bright near cheek and shoulder cannot be reliably partitioned into wetness versus illumination from the image alone. Do not label it an exposure failure simply for being bright. The kitchen attempt returned unrelated media including a grid with generated approval badges. Reject the output type and task match before judging skin or photography. No new formal pass or B promotion; the new camera-authorship and single-output instructions remain untested.
