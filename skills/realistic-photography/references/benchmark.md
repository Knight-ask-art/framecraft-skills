# 参考照片分析与对照

## 原则

真人照片/真实实拍的价值是解释成像结果，而不是把照片中某种具体状态定为普遍真实。真实参考与目标尽量匹配拍摄用途、景别、机位、光型、材质和输出尺度。对比不匹配时说明差异可能来自条件，而非AI。来源不明确的参考只作风格参考；不要断言其是真实实拍。EXIF、设备、实际灯位、后期过程不明时标未知，不从视觉结果反推精确数值。不得把生成图作为真实性唯一基准。

## 可复用分析卡

| 项目 | 可见观察 | 可能解释 | 可迁移控制 |
| --- | --- | --- | --- |
| 拍摄目的 | 随拍/棚拍/环境记录等可见风格 | 不确定时写可能 | 目标配置 |
| 空间和机位 | 主体占比、背景范围、透视、水平线 | 距离或机位的相对判断 | 等效视角/机位意图 |
| 光源 | 受光面、阴影边、反射、可见窗/灯 | 主光、环境补光、可能混合光 | 方向、软硬、色偏 |
| 曝光 | 重要亮部、暗部、亮暗差 | 测光偏向/可能HDR | 高光与暗部取舍 |
| 成像 | 焦点、焦外变化、细节密度、运动 | 可能的相机模式或后期 | 清晰度层级、运动意图 |
| 色彩 | 主要色调、局部色差 | 光源或后期影响 | 白平衡、对比、饱和度 |
| 锁定 | 身份、内容、风格中不应迁移的部分 | 不涉及推断 | 明确保护项 |

输出观察、推断、未知，不要混写为事实。若用户要模仿照片滤镜，只迁移最后色彩层；若要复现拍摄观感，可迁移空间、光场与成像关系，但不复制他人身份。不得将某人的参考照片加入通用 Skill 包或自行保存为长期人物资产。

## 本项目的开发复盘（只保留规律）

开发阶段，一张用户提供的近距离真人自拍与之前的窗边生成肖像构成了对照。可见差异包括：自拍的近摄透视、局部皮肤反光与发束粘连、非统一清晰度、可辨认的日常背景；生成肖像的光影、焦外与面部细节更理想化。自拍的设备、曝光、光源细节及实际后期不作确定判断。两张图的条件不同，不能将这些差异全部归因于生成技术，也不能要求每张写实照片复制自拍的状态。

从中抽取四个可复用规则：
- 使用明确的拍摄距离和视角，而不是默认商业肖像焦段。
- 由实际材质和光线决定局部反射；湿润状态不是通用特征。
- 局部清晰度应随焦点、照度、距离等变化，不要求全局同锐。
- 背景与主体共享可解释光场与空间，不依靠美化虚化掩盖场景。

用户照片不随包分发；无需依赖该图片才能运行 Skill。

## 验收比较

保持用途/视角/光照尽可能一致，先用正常显示尺度判断是否像该类别摄影，再检查局部光源、透视、焦点、阴影、色差与反射。一次比较只改变一个主要控制层。结果可写“更符合目标 / 仍待修 / 因参考不足无法比较”，禁止把观察性判断称为科学检测或虚构准确率。

## v2.0 实拍校准优先级

优先匹配拍摄用途、前后摄、普通/人像/夜景模式、闪光或屏幕补光、拍摄距离、光源及动作；再匹配展示尺寸和处理状态。复杂任务至少查一个主要成像问题及一个环境/材质问题的参考（有合适可访问来源时）。使用可追溯评测原图或摄影师样张；不把来源不明的图片断言为实拍。只部分匹配时按维度分别比较，G6 标部分可比；不以风景样张的清晰度推断前摄能力。无法联网或无合适实拍仍可执行，标 G6 未验证。参见 rain-night-selfie.md 的实际失败复盘及 sources.md 的评测链接。

## 2026-12-14 第二轮新增实际查阅
- [大阪夜间便利店，Wiki.cullin，2025-12-28，CC0](https://commons.wikimedia.org/wiki/File:7-Eleven_convenience_store_at_night_in_Osaka,_Japan.jpg)。[实际查看原图](https://upload.wikimedia.org/wikipedia/commons/7/79/7-Eleven_convenience_store_at_night_in_Osaka,_Japan.jpg)。公开 EXIF iPhone 14 Plus、1/60s、f/1.5、ISO320、无闪，非前摄雨夜自拍；只作环境曝光对照。可见近店灯箱很亮、暗天空和楼体仍暗、货架区域呈自然有限可读性，背景不是统一虚化。停靠车辆和停车线自然进入画面。相比固定 B0，白灯高亮及深街暗部的取舍有一定可比性；该图不能证明 B0 的人物受光或湿材质正确，路面未确认湿润。
- [京都雨后 7-Eleven，Julien，2026-06-26](https://unsplash.com/photos/7-eleven-convenience-store-illuminated-at-night-on-a-wet-street-g7dzrBKuX3M) 页面可访问，媒体未打开；页面标 Panasonic DC-S5M2，非手机。
- [泰国雨夜 Mini Big C，PattayaPatrol，2026-11-07](https://commons.wikimedia.org/wiki/File:DFC_6246_Late-night_rain_a_lone_shopper_with_an_umbrella_walks_toward_a_brightly_lit_mini_Big_C_convenience_store_its_neon_reflecting_on_the_wet_pavement.jpg) 页面与 EXIF 可访问，Nikon Z fc，75mm 等效；媒体预览访问失败。
- [奈良雨傍晚 FamilyMart，2016-10-26](https://commons.wikimedia.org/wiki/File:FamilyMart_Nara_Koinokubo_store_at_rainy_evening.jpg) 页面可访问，Panasonic DMC-TZ60，闪光灯触发；媒体未打开。
后 3 项不得作为已看图记录。不得将专业长焦街景或商店外观照片当普通前摄人脸的证据；仅在相同可见物理维度有可比性时使用。G6 整体仍待核实，缺完整同类自拍。


## 2026-12-14 第三轮：已查看的部分匹配参考
- [雨夜手机照片，Nadinviki，2022-05-15，CC BY-SA 4.0](https://commons.wikimedia.org/wiki/File:RAINY_NIGHT.jpg)，实际看过 [500px 预览](https://thumb.wikimedia.org/wikipedia/commons/thumb/8/87/RAINY_NIGHT.jpg/500px-RAINY_NIGHT.jpg)；公开 EXIF realme 3 Pro，1/10s、f/1.7、ISO 6400、4.28mm。隔挡风玻璃拍摄，玻璃水滴在近光照处最显眼，远灯局部发白，近暗区及远背景细节较弱。仅校准弱光高亮与雨水局部可见性，不迁移隔玻璃炫光或视角，不用于前摄人脸验收。
- [Rio 雨后街角，Wilfredo Rodríguez，2025-07-02，CC0](https://commons.wikimedia.org/wiki/File:Street_corner_at_night_in_the_rain,_Rio_de_Janeiro.jpg)，实际看过 [960px 预览](https://thumb.wikimedia.org/wikipedia/commons/thumb/5/5a/Street_corner_at_night_in_the_rain%2C_Rio_de_Janeiro.jpg/960px-Street_corner_at_night_in_the_rain,_Rio_de_Janeiro.jpg)；来源标 Nikon Z7II。店铺投光形成明确局部亮区；湿沥青的颜色反射有断续、道路标线和粗糙表面仍可辨。只校准空间/反射，不将专业相机及俯拍清晰度用作前摄门槛。
- [DXOMARK iPhone X 前摄评测](https://www.dxomark.com/apple-iphone-x-front-camera-review/)：实际查看其 55cm、[100lux](https://www.dxomark.com/wp-content/uploads/2018/12/IMG_3687-e1545414615824-550x732.jpg) 与 [10lux](https://www.dxomark.com/wp-content/uploads/2018/12/IMG_3697_ref_-e1545414984327-769x1024.jpg) 两张实验图。较弱照度版本的背景图案、胡须与面部细节明显更软且暗，眼部仍可辨；实验对象不是自然雨夜真人，不以此证明皮肤生理或要求所有手机都产生同样噪声。不同设备/照度不允许数值硬套。
- B0 实际重新查看：店灯高亮、远街暗、左侧店面可辨、路灯反射在局部延伸，已有较自然的空间与曝光层次，保留它；脸部及湿衣高光仍需同条件真人前摄比较。不得因雨夜实拍中有强反光就全面放大 B0 衣料和发丝光泽；也不因弱光实验图细节软就全图模糊。G6 整体仍 unknown。以上仅为部分可比实拍观察，没有将公开人物照片加入安装包。
