# 方法来源与核验边界

本技能为 Framecraft Skills 原创编写的平台适配模块，无上游复制提示词或外部素材。

## 规格来源待核（2026-12-24 离线记录）

- 阿里云百炼（Alibaba Cloud Model Studio / Bailian）HappyWan 与 HappyWan-Prime 原记录列出的候选规格包括 2–45 秒单次直出、480P/720P/1080P（Prime 另含 4K/HDR）、24 fps 默认帧率、原生 21:9 支持、单首帧 I2V / 首尾帧 FLF2V / 多模态参考与原生音画同步能力。
- 原记录未附官方链接、模式分表或实际回执，不能当作已核规格。实际可用档位、单次提交计费、模式互斥与参考上限随官方版本及第三方接入渠道动态变化，提交前须以当前实际界面和接口回执为准。
- 高质感首帧交接、微叙事停止规则与回片缺陷分级均承接整包内部规范（`skills/framecraft/references/video-audio-core.md`、`skills/framecraft/references/short-form-recipes.md`、`skills/video-roughcut-qc/references/qc-standards.md`），各项动态保护效果仍需通过实际回片持续验证。

## 方法参考（2026-12-26）

- [lixiaoxiao9888-create/happywan-director](https://github.com/lixiaoxiao9888-create/happywan-director/tree/52536a460d412cfd29f7d8f5f08a5503603f0dd7) · [MIT](https://github.com/lixiaoxiao9888-create/happywan-director/blob/52536a460d412cfd29f7d8f5f08a5503603f0dd7/LICENSE) · Copyright (c) 2026 漫剧老李 (lixiaoxiao9888-create)。仅参考其多参考集中声明与绑定去重、多镜防穿帮六条、单一方位权威、长段防空间过载与唯一主光跨景别锁方法，以中文按帧造规范独立重写。未复制上游提示模板、固定机位配额、段末长负向清单、脚本或夹具；其所列 70 路引用槽位与原生声音符号线索均标为待按实际接口核实。
