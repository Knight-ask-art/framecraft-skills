# 方法来源与核验边界

本技能为 Framecraft Skills 原创编写的平台适配模块，无上游复制提示词或外部素材。

## 规格来源待核（2026-12-24 离线记录）

- 阿里云百炼（Alibaba Cloud Model Studio / Bailian）HappyWan 与 HappyWan-Prime 原记录列出的候选规格包括 2–45 秒单次直出、480P/720P/1080P（Prime 另含 4K/HDR）、24 fps 默认帧率、原生 21:9 支持、单首帧 I2V / 首尾帧 FLF2V / 多模态参考与原生音画同步能力。
- 原记录未附官方链接、模式分表或实际回执，不能当作已核规格。实际可用档位、单次提交计费、模式互斥与参考上限随官方版本及第三方接入渠道动态变化，提交前须以当前实际界面和接口回执为准。
- 高质感首帧交接、微叙事停止规则与回片缺陷分级均承接整包内部规范（`skills/framecraft/references/video-audio-core.md`、`skills/framecraft/references/short-form-recipes.md`、`skills/video-roughcut-qc/references/qc-standards.md`），各项动态保护效果仍需通过实际回片持续验证。
