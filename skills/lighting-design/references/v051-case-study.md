# v0.5.1 固定压力测试：在 v0.5 改善基础上修复亮端与色貌

本次依据用户再次上传的三张同案显示图：原参考、v0.4 小提琴工匠及 v0.5 药师。作品、拍摄参数及真实调色链未知。用户认为 v0.5 确实好一点；仅作为本案相对最佳，不是视觉全通过。未将用户提供的参考图或生成候选原像素打包。`assets/v051-diagnostic-summary.json` 保存实际图像哈希、选区、测量结果和诊断边界。旧 v0.5 失败案留档。

## 证据与缺口

- 全图 OKLab L 深暗部(<0.2)面积：参考 17.1%、v0.4 36.3%、v0.5 11.5%；中间调(0.4–0.6)：19.2%、7.4%、17.6%；亮端(≥0.8)：5.1%、2.6%、2.7%。相同显示编码下统计，仅描述面积，跨构图不能硬匹配。
- L 中位数 0.28661、0.22175、0.29554；P95 0.80387、0.63797、0.67448；说明整体中位数不需继续抬高，而亮端层次仍不足。P95–P50 分别为约 0.517、0.416、0.379；不是物理光比或锐度。
- 右袖/胸前选区差：+0.31589、−0.03912、+0.24323；空气/背景混合区域相对顶部暗部：+0.29168、+0.04484、+0.30542。侧光关系及空气过渡恢复。不能把空气/背景混合区看作纯雾测量。
- 全图彩度中位数：0.04160、0.03441、0.03156。参考右袖与胸前 b 轴差 +0.03770；v0.4 −0.00593，v0.5 +0.02339，关系改善但整体色彩密度未完全恢复。a 轴源差仅 +0.00465，不能据此宣称有可靠绿向变化。
- 参考面部手选区 L P95 0.83415，v0.5 对应可见面部选区 0.51091，提示可见高亮面不充分；肤色、角度、选区内容不完全一致，不能直接当曝光补偿量。参考强亮焦点是近中性的镜面反射，v0.5 为手/木桌亮区，不能直接用材质相同的指标判合格；相对局部亮度、偏黄暖和高光注意力需视觉检查。不要复制刀具才能得到高光。
- 原图有更多暗部遮挡和灰绿空气层、亮度/纹理不均匀、显著明亮锚点；v0.5 清晰精致的布料、密集道具和较暖的强光更接近生成式电影风格。无法由这几张图确认真实胶片、粒径或后期参数。不能把“脏”直接转译成给人物加汗、皱纹、污渍或暴力道具。

## 同案下一轮生成：固定药师题材，保留改善，修改光色关系

如果执行同案重照明，实际编辑源为 v0.5 药师图，参考为用户的原图；锁定人物身份、姿态、服装、手与石臼、背景物件、画幅和机位，允许重照明、分区色调及必要的呈现变化。不替换道具。不同目标材质缺少同类镜面时，只作可实现的视觉锚点迁移，并保留不可比说明。若只做纯文本新图，先把此目标完整独立描述，不声称严格编辑。

独立视觉目标示例（仅用此案例，不是全局模板）：

> A wide cinematic still of an herbalist working at a mortar in a dim old workshop. Keep the existing composition and subject when editing. The left opening supplies a near-neutral brighter plane and soft local facial light. A separate stronger directional opening from upper right grazes the right sleeve and cheek and illuminates a broad, uneven gray-green layer of air behind the subject. The chest and nearby foreground remain deep green and distinctly darker than the right-facing sleeve; several middle-value surfaces connect those dark areas to the bright regions. Preserve the sleeve's olive-green illuminated folds, deeper cooler green chest, desaturated green-gray atmosphere and natural warmer skin as distinct colors. Increase the small pale, nearly neutral highlight on a physically plausible surface already in the scene, with a clear luminance distinction from its adjacent midtone; keep the remaining lit wood and hand surfaces subordinate rather than broadly amber. Allow bright opening cores and a few small light edges to approach white while keeping the rest of the image low-key and textured. Keep light transitions uneven and plausible, with softer distant detail and restrained local contrast rather than uniform crispness; do not add grime, grain, smoke or change objects solely to manufacture authenticity.

如做跨内容独立验证，选择与原图构图和行业明显不同的目标，例如无人物的旧水电站检修通道（环境模式，双向开口、金属阀门的近白反射、灰绿空气层、暗绿承重构件）或现代剧院幕后站立的演奏者（人类模式，两个方向光、面部侧缘和衣料明暗、乐器允许的高光与空间灰绿层）。仅提取光色，不复制原人、动作、历史衣装、道具或具体场景。禁止在日常任务自动加载此例。还要复测无雾高调粉彩、无彩黑白和高彩舞台反例。

## 验收

1. 继续使用原参考与 v0.5 当前相对最佳对照，不能以超过 v0.4 就宣布成功。保持双向光与明度桥接的已改善项。
2. 重点对比脸部受光、右袖相对胸前的差异、空气与背景的过渡、同色族分层和视觉亮端；不能用全图提亮/统一暖调/加烟掩盖关键差距。保持实际目标和保护项。
3. 当前本案阈值为后验探索性诊断（最小源差 L=0.04、a/b=0.01，保留比 0.5–1.6），不是已标定感知标准。下一轮固定关系与有界容差后再生成，语义选区需复核并保留记录。任何关键不可比保持待验证；禁止从单次目测宣布全版本通过。

本轮 v0.5.1 是基于已有真实图的修订；目前还没有用修订后的 Skill 生成新候选或完成正式视觉验收。
