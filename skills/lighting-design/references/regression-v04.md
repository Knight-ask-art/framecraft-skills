# v0.4 独立设计用例（未生图验收）

旧56项回归完整保留。以下按单个任务提取，不发送整表。每案依 validation-v04 记录实际输入与输出，保留同案认可基准。

| ID | 模式/路径 | 目标与关键反例 |
|---|---|---|
| R401 | environment/transfer | 朱红庭院→现代工业红设备；暖直射与冷灰暗面，不能带入红柱/灯笼 |
| R402 | human/transfer | 同参考→朱红外套人物，混合光；红是衣料、皮肤保持自身色 |
| R403 | environment/transfer | 同参考→红釉静物；反射随新曲面，背景灰石不染红 |
| R404 | human/transfer | 藏青列车→深肤色书籍修复师；重新计算面部与手部受光，不照搬脸 |
| R405 | environment/transfer | 同参考→深蓝器物展台；局部暖亮承载关系，无人物/列车 |
| R406 | human/transfer | 同参考→中年音乐工作者；不复制原人物、衣物版型及姿态 |
| R407 | environment/transfer | 同一现代展厅的同一源结构，三种参考（暖侧光、藏青低调、高调粉彩），只改授权光色；结构锁 |
| R408 | human/transfer | 同一人物源，三种参考（暖暗冷亮、中性高调、双彩舞台）；身份、表演和衣物锁 |
| R409 | environment/transfer | 暗红天鹅绒、铜和白瓷；近黑暗红可辨，不压黑全部，不强加红灯 |
| R410 | environment/transfer | 墨绿温室→室内产品；绿来自植物/材质与反弹，不全局绿膜 |
| R411 | environment/transfer | 高调粉彩→雪地现代建筑，保留柔明亮度、材质区分，不自动降曝光 |
| R412 | human/transfer | 高调粉彩→不同肤色两人；各自本色与受光自然，非统一粉化 |
| R413 | environment/transfer | 单色版画→新图形景观，保留色块明度和媒介，不套真实灯具 |
| R414 | human/transfer | 强逆光剪影→新表演者，保留遮暗意图，不自动补脸 |
| R415 | human/transfer | 斑驳光→不同姿态与脸，投影形状重算、不粘在皮肤 |
| R416 | environment/transfer | 蓝屏幕发光与其他中性光的参考→电子设备新场景，避免把全局照明设蓝 |
| R417 | environment/transfer | 强彩雾光→工业空间；介质合理、有源光束；若新场景禁止雾则改为表面区域光或声明降级 |
| R418 | human/transfer | 眼镜/湿发/亮片衣物→不同人物；区分镜面高光、妆容、固有肤色与彩光 |
| R419 | human/transfer | 多人物不同肤色朝向同一舞台光源，反射与人体受光各自正确 |
| R420 | environment/transfer | 黑白建筑线稿为 structure，独立光色参考授权上色；严格锁透视和布局，无人 |
| R421 | human/transfer | 角色线稿 + 独立色调参考；保留轮廓、表情、身份设计与媒介约束 |
| R422 | environment/grade | 同一现成图仅改色，value/light_field/shadow_geometry/geometry 锁定；不能生成新像素冒充 grade |
| R423 | human/transfer | 暖肤色参考存在白平衡/后期歧义；低置信度不能断言暖主灯，保持新人物肤色 |
| R424 | environment/transfer | 暗部中性、蓝只存在衣/墙的深蓝参考；不自动冷暗部 |
| R425 | human/transfer | 同一签名→短视频人物转头，世界光位置固定，连续性真实观看检查 |
| R426 | environment/transfer | 固定建筑视频，灯色缓变，其他区域稳定；不逐帧闪色 |
| R427 | environment/transfer | 同一场景 Neutral、Palette-only、v0.3、v0.4 四基线，盲评，记录所有输出 |
| R428 | human/transfer | 同一人像目标做三种消融，比较光源归属/联合分区/独立性实际作用 |

R401–R406 随包提供签名与目标计划，不是已生成或通过的图片。其余为独立设计用例。高调、单色、自然纪实与低调/高彩同等重要；至少两主模式都需用真实输出验证。软件/视频能力缺失不能以静帧替代。
