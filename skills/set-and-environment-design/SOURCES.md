# 来源与改编范围

2026-12-17，本目录参考下列开源仓库的方法与结构，用中文按帧造规则重新编写与调整（剧本因果先行、场景主图与空间核对图分工、四步置景法、同空间多机位守恒、跨场道具状态与材质老化等思路由所列上游改编）；未整份复制上游源文件，未复制英文成品提示词模板、标签关键词表、脚本或媒体素材；本目录不包含任何非商用或 AGPL 仓库内容。上游许可仅适用于其原始内容，不表示原作者对本目录的认可或背书。

## 方法与结构参考

- [62656456/ai-film-skills](https://github.com/62656456/ai-film-skills/tree/5fda5740853969c3dcb690b5b386dd1acc4c5f02) · [Apache-2.0](https://github.com/62656456/ai-film-skills/blob/5fda5740853969c3dcb690b5b386dd1acc4c5f02/LICENSE)（原始 LICENSE 为标准 Apache License 2.0 全文，未含单独 Copyright 行；仓库属主 62656456。参考 `skills/scene-asset/SKILL.md` 与 `skills/prop-asset/SKILL.md` 的剧本/叙事因果先行、后文损坏与揭示不提前剧透、场景主图与空间核对图分工、同空间反打与多机位一致性、九宫格是同空间多机位而非多种装修、道具材质与跨场状态变化思路；去除其平台字段、JSON 资产合同与参数模板，改写为自然语言规则）
- [apekshik/anyscene](https://github.com/apekshik/anyscene/tree/88c1daf0b47b122359c357eb502cfc1b960609a5) · MIT · Copyright (c) 2026 Apekshik Panigrahi · [LICENSE](https://github.com/apekshik/anyscene/blob/88c1daf0b47b122359c357eb502cfc1b960609a5/LICENSE)（参考其从建筑外壳与功能家具出发、由大到小置景、检查落点与悬浮、再做污渍做旧与湿度控制的顺序，以及“空间真实感来自结构分层、生活使用和物理接触痕迹”的思路；未复制其 Blender 脚本、资产清单、生成流程、调色节点或任何具体场景素材，本目录不依赖 Blender 或任何生成服务）
- [jijiutong/ai-visual-director](https://github.com/jijiutong/ai-visual-director/tree/b47f664ca00c50539c5365109e9360f82170972d) · MIT · Copyright (c) 2026 AI Visual Director Contributors · [LICENSE](https://github.com/jijiutong/ai-visual-director/blob/b47f664ca00c50539c5365109e9360f82170972d/LICENSE)（参考 `knowledge/materials.md` 的材质表面物理老化痕迹与 `knowledge/historical-eras.md` 的中国历代及欧美建筑、器物时代锚点思路；未采用 `environments.md` 的套路关键词表或任何英文提示词模板，年代与材质条目为中文独立重写并按帧造边界裁剪）

## 独立编写部分

- 四步置景法的中文操作规则、前中后景分层方法、现代居住与商业/自然地貌/工业科幻/奇幻世界各自的去样板间结构锚点、场景主图与空间核对图区分、共用场所记录、九宫格同空间守恒、只置景与只做旧保护边界及失败排障表，均为结合公开美术常识与帧造规则独立编写。
- 中国历代建筑门窗、家具坐姿演变、室内照明与炊事燃料、近现代生活锚点，以及潮气、油烟、磨损、灰尘、日晒、热作用与修补等材质老化物理反应，基于公开历史与生活常识独立整理；所有例子仅作可选参考，具体项目按用户指定年代、地域、阶层与参考资料核实。

## 范围说明

- 未整份复制上游源文件，未复制英文或日文成品提示词模板、Danbooru 标签库、关键词映射表、脚本、参考图或样片；目录结构与条目由所列上游思路改编并独立重写。
- 本目录不绑定任何生成平台语法与参数；指定平台时的最终编译交给用户指定的模型模块。
- 编写时未使用生成工具对本目录所述场景做对照实测；文中的验收要点与排障表是可复测的待验项目，不是实测胜率或已出图证明。
