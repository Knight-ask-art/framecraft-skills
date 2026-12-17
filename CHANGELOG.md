# v0.2.0

- 扩展至 **22 个技能**（帧造总导演 + 21 个专业模块）：新增 `$framecraft` 总导演、`$asset-bible` 资产圣经、`$storyboard-director` 分镜导演、`$costume-design` 服化道造型师、`$stylized-art-direction` 多画风风格化美术、`$graphic-poster-and-typography` 平面海报与版式字体、`$character-and-commercial-sheets` 角色设定与商业视觉、`$action-choreography` 动作编排、`$seedance-director`、`$kling-video`、`$cinematic-sound` 电影声音与 `$video-roughcut-qc` 视频粗剪质检。
- 全仓 22 技能去模板化清理：移除动作编排、服化道、二维动画、风格化三维、写实摄影、真人肤质、H3 单片段及商业海报中的硬写单一模板与固定配色套路，改为按题材、媒介和角色语境定制。
- 角色三视图默认采用纯白无缝背景、左侧三视图加右侧大尺寸头部特写、无色卡圆点与自然放松站姿；二维原画区分商业半厚涂立绘与番剧赛璐璐，补强体块、闭塞暗部与材质高光分化。
- 视觉风格库扩至 44 组色卡并新增显式 LUT 与 BT.709 路径；Sunburst 与 Midjourney V9 补充场景补偿、参考职责隔离与局部修图几何规则；视频粗剪与音频轨道绑定、打包校验与 FFmpeg 兼容修复（F001–F028）。
- 在 [来源说明](NOTICES.md) 完整登记全部上游项目与署名，保留各上游模块原许可，自研部分采用 GPLv3。统一 22 份宿主元数据并通过 Windows、Linux、macOS 三平台 CI 与媒体测试。

# v0.1.2

修复缺失预览图阻断规则检索和状态计数。移除历史研究入口、会话熔断指令及不可运行的原图审计命令。保留当前知识库，补充实际运行测试。共享协议与人物协作脚本单源同步，CLI 提供帮助，目录源码哈希统一文本换行。统一元数据目录，增加跨平台色卡渲染。自研部分按用户授权采用 GPLv3。v0.1.0 原发布保留作为历史版本。
