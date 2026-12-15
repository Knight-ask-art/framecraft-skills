# 辅助像素分析：显示参考、局部统计与局限

可选程序 `scripts/image_evidence.py` 需要 Pillow 和 NumPy；在已有 Python 环境运行，不自动安装、不联网。无依赖时用视觉分析路径，不伪造统计。读取普通 8-bit 显示图像，应用 EXIF 方向，ICC 可读时经 LittleCMS 转换 sRGB；缺 ICC 的 RGB/L/P 作为 assumed_srgb，未标记 CMYK、16-bit/float、已识别 cICP、动画等不支持就显式停止。未标记 ICC/sRGB 但携带 PNG gamma/原色的输入直接停止；其他 HDR 标志仍需确认，不把输出统计当原始色彩管理。转换后的数值仅适用于所声明 SDR 解释，可能已发生色域压缩/剪裁；不声称还原场景光谱。默认只统计全不透明像素，不把透明黑背景污染结果。

```
python scripts/image_evidence.py reference.png
python scripts/image_evidence.py reference.png --regions regions.json --max-samples 200000
```

regions.json 是助手或评审者指定的列表，示例：`[{"id":"wall","box":[0.1,0.2,0.4,0.7]},{"id":"face","mask":"face-mask.png"}]`。box 是 EXIF 校正后图像的归一化左上右下坐标；mask 应匹配相同方向与分辨率，阈值 128；它们只是指定区域，绝非自动分割或材质识别。不要用跨物件大框声称精确肤色。区域允许重叠，不合并为全图百分比；空区明确标记。

输出：线性相对 sRGB Y（0–1）与 OKLab L/C 的 p5/p25/p50/p75/p95；OKLab L 固定五个区间的面积比例、中位彩度、中性色比例与彩色像素 30° 色相直方；全图与各区域的端点比例。近中性色 C<0.025 不统计色相；该阈值为诊断约定而非视觉科学定律。OKLab L 是近似感知明度，不是曝光档、绝对亮度或 CIECAM16/JzAzBz/ACES 实现。Y 是解码后的相对显示 RGB 加权结果，不能直接反演真实照度、固有色、光源色温、原始曝光、LUT 或动态范围。255/0 端点只说明显示编码端点，不证明相机剪裁。

不使用全图平均色或色板作为完整签名，不直接追求不同场景相同像素分布。辅助比较：同目标区域亮度排序是否保留、暗部材质区分、同类材质在相似受光关系中的色相/彩度趋势；不对不同内容使用全图像素距离作为成败。数据只进入证据记录，不把所有统计塞入生图提示。若要 JzAzBz/CAM16、真实 HDR 或 ACES 转换，必须另有确切模型参数、输入编码及实际运行；本版不内置这些完整算法。
