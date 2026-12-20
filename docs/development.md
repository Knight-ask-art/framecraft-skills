# 开发与验证

[返回创作入口](../README.md) · [持续集成命令](../.github/workflows/runtime.yml) · [历史 QA 记录](qa100/README.md)

下列命令从源码根目录执行。使用 Git 和 Python 3.13 与 CI 对齐。读图、制卡使用 Pillow，结构化交接使用 jsonschema，开发测试还用 PyYAML。日常写提示词不需要这些依赖。

## 本地检查

```sh
python -m pip install -r requirements-dev.txt
python tools/sync_shared.py --check
python tools/audit_knowledge.py --strict
python -m unittest discover -s tests -v
python skills/midjourney-v9/scripts/test_lint.py
python skills/visual-style-library/scripts/test_export_lut.py -v
python skills/video-prompt-reverse/scripts/test_video_prompt_reverse.py
python skills/video-roughcut-qc/scripts/roughcut_qc.py --self-test
```

粗剪自检只检查标准库逻辑。LUT 检查覆盖内置卡的 17³ 网格、单调和差分边界，以及 33³ 恒等顺序、重复导出和拒绝覆盖。两个结构化合约没有自动桥接。

## 解压包与本地短片

```sh
python -m unittest discover -s tests -p test_director_package.py -v
python skills/video-roughcut-qc/scripts/test_roughcut_qc.py
python skills/video-roughcut-qc/scripts/test_roughcut_color.py
python skills/video-roughcut-qc/scripts/test_roughcut_cadence.py
```

包级测试把当前候选文件提交到临时 Git 仓库，打包后解压。源码中的 H3HandoffTests 通过 FRAMECRAFT_TEST_REVERSE_DIR 读取解压目录的模块并执行其中的脚本，核对原句、双人对白、首尾与通用海螺对照。单跑 `python skills/video-prompt-reverse/scripts/test_video_prompt_reverse.py H3HandoffTests` 只查源码。包级测试也从解压后的色卡导出 LUT，再经粗剪做 BT.709 往返检查。

媒体测试用 FFmpeg 和 ffprobe 在临时目录合成短片，核对音视频方向、帧节奏、混合色彩标签、解码色块、灰阶、奇数尺寸边缘、LUT 摘要与错误输出保护。工具缺失时部分检查会跳过。要严格验收，在环境中设置 `FRAMECRAFT_REQUIRE_MEDIA=1`。需要 libx264、mpeg4、AAC、lavfi、setts、colorspace、scale、format、lut3d、setparams、blackdetect、silencedetect、ebur128、loudnorm 等组件。历史节奏测试使用 FFmpeg 7.1.6，其他版本按实测记录。

## 创作评测

- [原创简报与判据](../benchmarks/README.md)收录 20 题。运行 `python benchmarks/brief.py L01` 取题。题数不代表实图次数。
- [跨作品的创意多样性评测](../benchmarks/diversity/README.md)用 `python benchmarks/diversity/review.py brief D01` 取题，分别检查跨题重复和系列连续。
- [换场时保留主体的案例](scene-continuity.md)和[历史验收记录](qa100/README.md)供排障。实图与失败案例统一从[首页对照](../README.md#同题实图对照)查看。真人双人照的小样仍可能带入参考照姿势与光线，无法据此推断稳定胜率。

## 构建与发布前核对

```sh
python tools/build_runtime.py framecraft-local.zip
```

构建读取已提交的 HEAD，目标文件名需为新名称。构建不发布。共享源与技能副本不同步时先核对差异，再运行 `python tools/sync_shared.py` 并确认提交范围。运行包带六个根文件和技能资源。六个测试驱动留在源码，清单见[构建脚本](../tools/build_runtime.py)。保留各模块单独安装所需的协议、许可与资源。下载后单独安装也要带上根目录 LICENSE 和 NOTICES.md。

发布前检查 README 的下载版本与线上指南地址。仓库简介建议用“帧造 · 中文 AI 影视创作技能包，涵盖分镜、图像、视频与后期”，具体数量随发布记录更新。
