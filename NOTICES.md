# 许可与来源

本项目自研代码、提示流程与文档按 GNU GPL version 3 发布，见 [LICENSE](LICENSE)。保留第三方文件中的版权与来源；不授予第三方商标、远程作品或服务的权利。

## 随包保留的上游作品

- [图片反推](skills/image-prompt-reverse/SKILL.md)基于 [LunarXuan/image-prompt-reverse](https://github.com/LunarXuan/image-prompt-reverse)，保留其 [GPLv3 许可](skills/image-prompt-reverse/LICENSE)。2026-12-15 修改交付、验收与模块协作方式。
- [视频反推](skills/video-prompt-reverse/SKILL.md)基于 [LunarXuan/video-prompt-reverse](https://github.com/LunarXuan/video-prompt-reverse/tree/bec3e4474f95f3995ed2ec720ad9cb9d3073a812)，保留上游 Copyright (c) 2026 LunarXuan 及完整 [MIT 许可](skills/video-prompt-reverse/LICENSE)。2026-12-16 本地工程适配包括单镜 H3 交接、校验与测试。上游 MIT 声明不为后续新增内容或其他模块另行授予许可。

修改后的源码随包提供。上述适配日期不替代各文件已有的历史记录。

## 方法参考

以下仅参考工作方法，不随包复制这些项目的代码、提示词、示例或媒体。链接指向核对过的版本。

- [DirectorSKILL](https://github.com/wuwangzhang1216/DirectorSKILL/tree/c65ae0d14457053efb1e354c7e7f7e120d97fad1)（wangzhang-wu，[MIT](https://github.com/wuwangzhang1216/DirectorSKILL/blob/c65ae0d14457053efb1e354c7e7f7e120d97fad1/LICENSE)）：先看人物走位、受力与遮挡，再决定镜头取景和交付范围。
- [superpowers](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195)（Jesse Vincent，[MIT](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/LICENSE)）：用具体反例和修订前后的复核检验工作规则，而不是只检查说明文件是否存在。
- [ARIS-Movie-Director](https://github.com/wanshuiyin/ARIS-Movie-Director/tree/fe285ef410141f616d42f57f016746c70d21c1c9)（Ruofeng Yang，[MIT](https://github.com/wanshuiyin/ARIS-Movie-Director/blob/fe285ef410141f616d42f57f016746c70d21c1c9/LICENSE)）：先固定角色与场景依据，将生成和独立复核分开。不表示随包提供多模型渲染服务。

人物方法参考 Foyege 教程，由本项目独立整理。各模块所列教育资料属于方法来源，并未随包再分发课程、照片或原视频。
