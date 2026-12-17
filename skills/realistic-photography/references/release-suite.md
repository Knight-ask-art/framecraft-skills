# 两套独立 Skill 的整版静态验收协议（第六轮）

此协议只用于用户要求同时交付摄影 v2.0 和真人化 v3.0 的版本测试，不改变单独安装、单独使用能力。先用真实可审阅的合成候选和实拍参考完成各案的视觉门禁，再审计完整覆盖。程序仅核对记录、解码图像、哈希与跨案关联，不测量真实感、不证明生成来源、不替用户确认。未生成的测试不要补造记录。

## 命令与适用范围

- 探索题与正式槽位分开。单装后在技能根目录运行 `python scripts/select_probe.py --list` 只列本包题号；将 `--list` 换为一个完整题号时，只输出对应提示词。完整仓库根目录的 `python shared/select_probe.py --list` 同时列出 H12 和 P12，题号不同不代表题目内容一定不同。
- 整版审计必须提供清单、摄影目录和人物目录。运行 `python scripts/release_suite.py --help` 查看参数；没有 `--self-test` 模式。参数或输入文件读取失败时检查错误提示；成功读出审计结果仍须检查 JSON 中的 `ready`，不能凭退出码断定通过。

## 固定槽位

| 槽位 | 摄影用例 / 轨道 |
| --- | --- |
| rain_text | rain-night-selfie / generate（不传源图，R37/38/41/43 四项证据均通过） |
| rain_reference | rain-night-selfie / reference_generate（固定原图身份；独立于文本轨道） |
| rain_edit | rain-night-selfie / edit（工具确实支持源图定向编辑） |
| daylight | R49 / generate（普通日光清楚，不把雨夜规则套给日光） |
| edit_protection | R03 / edit（原图保护） |
| product | R16 / edit（包装字样和结构保护，非人像回归） |
| combined | R25 / reference_generate（人物真人化交接） |

真人化槽位 H01–H08、H10，另加 H07_second 对照另一原创角色。H01–H06、H08、H10 共用可验证身份锚点（选用已有虚构 B0 或同一已允许的虚构人物；本轮联合验收选 B0）。H07 与 H07_second 使用另外两个不同虚构角色，覆盖不同年龄、肤色、性别等用户所需变化，不迁移真人评测照片身份。H04 与 rain_reference 必须对同一参考图生成轨道的实际候选分别作人物和摄影门禁审阅，不得把 H04 标为独立生成或定向编辑；H07 两个多样性身份锚点还须与共同角色锚点解码像素各异（改元数据不算新角色，像素不同也不自动证明不同身份）；其余槽位不能重复使用同一解码像素。H09 动态/视频另行实测；静态整版审计永不输出视频通过。

## 执行

1. 分别解包两套当前候选；在真实生图前记录两个源目录的 `tree_hash`。保留原包和基准，不把版本更新前的试验当更新后成品。
2. 每案在自己的证据目录存放实际授权图像与评审 JSON。遵循原有单案门禁的完整格式，追加 `skill_tree_sha256`，自主测试须明确 `autonomous_test: true`。rain_text 额外写 `rain_subchecks`，键 R37、R38、R41、R43，每值含 `state: pass` 与实际 `evidence`；分别检查固定任务、侧光与光源关系、区域细节预算、无额外补光。未见图不写 pass。
3. 根目录 manifest.json 含 `skill_hashes`（photo、human 两个源目录哈希），`photo` 和 `human` 两组槽位映射，值为相对根目录的真实记录 JSON 路径。执行 `python scripts/release_suite.py /path/to/manifest.json /path/to/realistic-photography /path/to/realistic-human-skin`。不允许路径越界。程序所需依赖与单案脚本相同（Pillow）。
4. 只有所有槽位的实际证据通过且整版审计 ready，才可送出内部技术候选及双方完整安装包；仍需用户确认正式验收，不能自动覆盖历史最佳。不以人为填写的程序夹具、哈希一致或 `ready` 单独证明实际真实感。

第五轮决定：先冻结已完成的单案规则，除非发现真实新候选导致的具体漏洞，不再反复增加提示词或程序门禁。后续需要可证明无额外费用、仅指定合成图输入、且能内部审阅候选的生成路径，才能执行固定测试。重复检查同一不可用路径不算新测试。
