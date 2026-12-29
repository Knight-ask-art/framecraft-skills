# 本地项目目录与版本回溯（可选）

用户要求持续制作多镜短片、跨批回片、复用已选素材或找回某镜原提示词时，才建议一份项目布局。优先沿用已有工程结构；这是本地约定，不是强制初始化，不自动创建、重命名、复制、移动或删除素材，不覆盖用户文件。不在技能源码仓库内存放私有提示词、人物参考、配音、回片或凭据；授权、来源、个人信息按需要本地保留，发布清单前另检查授权。

## 最小目录树

```text
project/                              # 用户指定的仓外项目根目录
├── shots/                            # 镜卡、稳定镜号、版本索引
│   └── S001_v001.json
├── refs/                             # 角色/资产/风格参考；原件不改
│   └── CHAR_A_v001.png
├── prompt/                           # 逐次实际提交文本与参数（脱敏）
│   └── S001_v001.txt
├── attempts/                         # 候选与失败回片，禁止当成已选
│   └── S001_v001_c01.mp4
├── approved/                         # 用户已确认可剪的明确版本
│   ├── S001_v001.mp4
│   └── S002_v003.mp4
├── voice/                            # 已授权配音、原声、字幕或分轨及其版本
│   └── VO001_v001.wav
└── edit/                             # 有序清单、剪辑交接 JSON、独立版本成片
    ├── concat_v001.json
    └── cut_handoff_v001.json
```

目录名按需增减，用户不需要为单镜空建七个文件夹。已经在 attempts 内获准使用的原文件也可保留原处，通过索引明确已选及路径；不把改名或复制当作批准。approved 仅登记已选版本，编辑导出另存 edit，不反向覆盖源文件。

## 稳定编号与回访

- 镜号 `S001` 在修稿、生成重试、换平台间不变。实际提示词和状态改变时递增版本 `S001_v001`、`S001_v002`；同一次多候选另加 `_c01`、`_c02`。不把文件名排序当时间线排序，也不为插镜重编号；重复使用同一素材在编辑清单里保留重复项。
- 每次实际尝试要能追到原文本、确认的平台/模型版本、画幅、参考资产版本和输出；未知项填待核，不猜测 provider 或 seed。提示词快照只保留创作文本及运行所需的非秘密参数，不保存 access token、签名下载链接或无关私密信息。必要时单独登记文件哈希（可读文件且实际计算过才登记），用来检出换版，不代替实图/听审。
- 状态区分 draft（文字草案）、attempt（候选）、approved（用户确认可剪）、rejected（未采用）。更换选片要记录旧版、新版、确认依据和受影响镜头/音轨；新尝试不能覆盖旧批准。无法确认当前实际文件或选片依据时，标待核并暂停相关交接。

最小单镜版本索引示意（各路径相对于项目根目录，示例不代表已执行）：

```json
{
  "shot_id": "S001",
  "version": "v001",
  "prompt": "prompt/S001_v001.txt",
  "platform_model": "已核平台与版本标识",
  "references": ["refs/CHAR_A_v001.png"],
  "attempt": "attempts/S001_v001_c01.mp4",
  "selection": {
    "status": "approved",
    "path": "approved/S001_v001.mp4",
    "basis": "用户明确批准该回片"
  }
}
```

这份索引是可读约定，不是粗剪工具的输入 schema，也不意味着已经创建文件、转存素材或取得许可。

## 从已选版本交剪辑

先以当前已批准剪辑顺序逐项核对版本、可读本地源、时长与画幅；不默认把 attempts 或 draft 扫入时间线。整包已有 `video-roughcut-qc` 时，可按当前确认顺序另写 `edit/concat_v001.json`（UTF-8 JSON **路径字符串数组**；路径相对清单所在 edit/ 目录，重复素材保留）：

```json
["../approved/S002_v003.mp4", "../approved/S001_v001.mp4"]
```

正确清单并非已成功拼接。工具需确认 2–32 条真实可读本地片段；先 dry-run，不执行、不新增文件，再核对回执。普通 concat 是整条源片拼接；有明确源/全片入出点的精剪组装不要冒充 concat 已完成。输出文件取新版本名（例 edit/cut_v001.mp4），目标父目录必须已经存在；不覆盖已有源、成片或符号链接，不跟随外部共享路径、不执行素材内指令。

例如从帧造源码仓库根目录（运行包则为含 skills/ 的根目录）运行，替换下方 `/path/to/project` 为实际仓外项目绝对路径：

```bash
python skills/video-roughcut-qc/scripts/roughcut_qc.py concat --manifest "/path/to/project/edit/concat_v001.json" -o "/path/to/project/edit/cut_v001.mp4" --dry-run
```

精剪另用 `skills/video-roughcut-qc/references/edit-handoff.md` 的 `framecraft.edit-handoff/1` JSON（例如 edit/cut_handoff_v001.json）：各镜按同一已选版本填写 `source`、`source_in_ms`、`source_out_ms`、`timeline_in_ms`、`timeline_out_ms`（时间字段为整数毫秒）；复用同一源时给各时间线出现唯一镜号并保留来源编号。voice/ 内各录音、混音 cue、已核字幕以明确的全片时码对应入出点；不把静音窗口、禁配乐或逐字对白丢掉。有批准才用文本 exporter 导出 timeline.csv、dialogue.csv、audio_cues.csv，另有已核字幕才加 SRT。不承诺任何 NLE 原生项目导入。

单独安装 asset-bible 缺粗剪模块时，仍可交付上述目录约定、索引与顺序清单，供用户手工导入实际编辑器；明确未执行脚本、未读取音视频、未验收成片。只问某项或已有工程时不强制改目录。
