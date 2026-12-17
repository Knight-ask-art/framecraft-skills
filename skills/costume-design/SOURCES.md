# 来源与改编范围

2026-12-17，本目录参考下列开源仓库的方法与结构，以中文按帧造规则重新编写与调整（九项清单、部件核对格式等由所列上游改编）；未整份复制上游源文件，未复制英文或日文成品提示词模板、Danbooru 标签库、代码脚本或图片素材；本目录不包含任何非商用或 AGPL 仓库内容。上游许可仅适用于其原始内容，不表示原作者对本目录的认可或背书。

## 方法与结构参考

- [Miint-Sunny/nai5-prompting](https://github.com/Miint-Sunny/nai5-prompting/tree/a5f3df8eaafe0f4563f64d6165e34c9aa112abb7) · GPL-3.0-only（参考 `oc-costume-design` 的八工具箱与六层上身架构，并改编 `nai5-costume-writing` 的九项视觉意图清单、部件核对格式、Fashionpedia 现实版型校准与部件一次性定义思路；去除 Danbooru 标签输出，改写为自然语言）
- [jijiutong/ai-visual-director](https://github.com/jijiutong/ai-visual-director/tree/b47f664ca00c50539c5365109e9360f82170972d) · MIT（参考 `knowledge/costume-design.md` 的角色服装弧光、轮廓情绪、面料性格与镜头动态映射思路）
- [dlazy-ai/ecommerce-skills](https://github.com/dlazy-ai/ecommerce-skills/tree/1425a534f0fba7a880de9fc2e27ea9a233f16467) · MIT（参考 `clothing-detail` / `material-enhancement` 的缝制交接面、纱线捻向起绒、掠射侧光显凹凸与仅修表面不改廓形思路）
- [tandpfun/wardrobe](https://github.com/tandpfun/wardrobe/tree/75352bb1bb930642246e997b2f0204eb20a13699) · MIT（参考 `outfit-image-prompt.md` 的层叠门襟闭合铁律 Closure Fidelity）
- [hongye007/open-pose-costume-skill](https://github.com/hongye007/open-pose-costume-skill/tree/5004fbdb42487cdfe95351b6a41ee11938b33a23) · MIT（参考身份＋姿势＋服饰三参考职责解耦思路）

## 独立编写部分

- 中国历代冠服与甲胄形制条文（先秦深衣交领右衽、汉曲裾与直裾、唐圆领袍与齐胸襦裙、宋褙子与百迭裙、明袄裙与马面裙、历代实战甲胄拓扑）基于公开历史与文物常识独立编写，不依赖上述仓库。

## 范围说明

- 未整份复制上游源文件，未复制英文或日文成品提示词模板、Danbooru 标签库、脚本、参考图或样片；九项清单、部件核对格式等由所列上游改编。
- 本目录不绑定任何生成平台语法与参数；指定平台时的最终编译交给对应模型模块。
- 编写时未使用生成工具对本目录所述造型做对照实测；文中的验收要点是可复测的待验项目，不是实测胜率或已出图证明。
