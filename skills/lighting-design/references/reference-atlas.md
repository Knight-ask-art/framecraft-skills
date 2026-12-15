# v0.4 参考图谱：关系族而非固定色调模板

来源来自本轮开发前深度研究报告的具体作品与论文。以下为研究提示和可复查原始链接；外部图片不打包。外部样例不是本轮重新生成或独立实测证据；使用时必须实际打开图像，核对所选帧/版本与观察，不能只读标题就签发指纹。作品图像版权/许可按原站；Met Public Domain / CC0 仅适用于标有相应授权的图像（[Open Access](https://www.metmuseum.org/hubs/open-access)）。电影及论文图例仅链接用于研究，不假定可再分发。

| 参考 | 可学习的光色关系（报告所述，须按实际图核查） | 举一反三：独立目标 |
|---|---|---|
| [Blade Runner 2049 / ASC 制作记录](https://theasc.com/article/uncanny-valley-blade-runner-2049/)；[ARRI](https://www.arri.com/news-en/lighting-blade-runner-2049-/45572-45572) | 高密度橙色介质、局部光池、低填充剪影，保留层次而非橙膜 | 工业厂房、风沙公路、剧场后台 |
| [Vermeer, Young Woman with a Water Pitcher](https://www.metmuseum.org/art/collection/search/437881) | 大侧窗柔光、浅墙回光、深蓝材质与局部暖色锚 | 厨房静物、现代办公室、肖像 |
| [Caravaggio, The Denial of Saint Peter](https://www.metmuseum.org/art/collection/search/437986) | 关键手/脸局部光区，暗背景，窄亮度范围保持语义色差 | 黑匣子舞台、修理台、多人谈话 |
| [Hiroshige, Two Horses Beneath the Moon](https://www.metmuseum.org/art/collection/search/55812) | 大面积深蓝色块与留白月亮，图形明度拓扑不依赖写实照明 | 平面插画、极简室内设计、版画式雪景 |
| [LumiNet 论文](https://openaccess.thecvf.com/content/CVPR2025/html/Xing_LumiNet_Latent_Intrinsics_Meets_Diffusion_Models_for_Indoor_Scene_Relighting_CVPR_2025_paper.html) | 新几何重新计算光照，目标固有色/结构保留 | 两种室内布局、展厅、工作台 |
| [TransLight](https://hustvl.github.io/TransLight/) | 光束、斑驳、镜面等结构性光效与内容解耦 | 树荫、玻璃光斑、人体局部光 |
| [SwitchLight 论文](https://openaccess.thecvf.com/content/CVPR2024/html/Kim_SwitchLight_Co-design_of_Physics-driven_Architecture_and_Pre-training_Framework_for_Human_CVPR_2024_paper.html) | 肤质与表面法线、漫反射/镜面分离；条纹影、墨镜和彩绘是反演难例 | 多肤色人像、眼镜、表演 |
| [LineArt 论文](https://openaccess.thecvf.com/content/CVPR2025/html/Wang_LineArt_A_Knowledge-guided_Training-free_High-quality_Appearance_Transfer_for_Design_Drawing_CVPR_2025_paper.html) | 结构控制独立于基础明暗及材质/颜色 | 建筑线稿、产品线稿、授权角色上色 |

## 随包实际样例（本对话 AI 生成图，不是实拍或用户批准的基准）
- vermilion-reference.jpg：由此前 v0.3 朱红传统戏台庭院的生成图缩小，保持源图可见关系；观察：红柱侧面亮带、石地投影、灰蓝屋面、深檐、局部暖灯。三种新内容：红工业设备、红外套人物、朱红釉面静物。重建几何与材料，不继承戏台/灯笼/红柱。来源：本对话生成图 `a_highly_detailed_cinematic_architectural_scene_o.png`。
- navy-reference.jpg：由此前 v0.2 藏青车窗人像的生成图缩小；观察：右侧窗、较亮脸侧和手、深蓝衣物、冷背景与局部暖灯、低调明暗。三种新内容：书籍修复师、暗蓝器物展台、音乐工作者。依据新人物肤色与姿态或新物体重新表达，不复制列车/人物。来源：本对话 `navy_reflections_on_the_night_train.png`。
- 缩小副本仅为轻量可重复测试输入，JPEG 转码可能改变细小色彩与端点；随包统计只对副本有效。未包含用户私人照片、电影帧或外部研究图片。两组签名是人工图像观察与推断，合约是设计好的再生计划。实际目标尚未生成、对照或晋级。统计文件是脚本实际测得，不是测得真实灯具数据。

扩展图谱时，收集不同媒介、色域、光质、光比、色彩密度、题材、空间复杂度与材质，包含高调、低彩、单色、饱和彩光、冷暖反向、光色冲突与自然纪实；不要用同一题材绑定固定颜色。训练/分发原图须另核许可。每个案例记录来源、授权、实际观察和不确定性，至少设三类新目标和一个反例；只有在真实输出复核后标注视觉通过。
