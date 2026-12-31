# 设计依据与更新范围

2026-12-31 整理。下列条目说明各来源实际影响的决策。外链仅供追溯和有针对性的更新，常规使用不需要重新调研。官方说明、案例观察、本 Skill 的建议分开使用。

| 资料 | 采用范围和边界 |
|---|---|
| [OpenAI 桌面与 Codex 生图](https://learn.chatgpt.com/docs/image-generation) | 附参考、明确多图角色、短文案、局部修正。工具字段以当次会话为准 |
| [GPT Image 提示指南](https://developers.openai.com/api/docs/guides/image-prompting) · [生成局限](https://developers.openai.com/api/docs/guides/image-generation#limitations) | 用途、构图、编辑不变量、单项迭代，复查文字、品牌和布局。只借提示方法，不引入接口、模型切换或参数承诺 |
| [Profoto 美妆套装摄影](https://www.profoto.com/pt/en/studio-solutions/tips-tricks/how-to-photograph-beauty-product-sets) | 正面辨认、侧面厚度、减少膜反光、组合避免过度遮挡。镜头分工见[摄影指南](shots.md) |
| [broncolor 暗瓶暗背景，Urs Recher](https://broncolor.swiss/news/how-to-photograph-a-black-object-on-a-dark-background) | 从实拍的背景渐变、瓶侧柔光与瓶盖局部补光提炼可见效果。器材和曝光数值不作生成参数 |
| [Baymard 商品列表研究](https://baymard.com/blog/product-listing-page-plp-ux) · [Shopify 商品摄影](https://www.shopify.com/blog/12206313-the-ultimate-diy-guide-to-beautiful-product-photography) | 列表图要准确表达选项与件数。白底、场景和近景各有目的，道具帮助理解尺度和用法。未采纳为天猫硬规则 |
| [天猫画板](art-direction.md) · [design-work 固定版本](https://github.com/leonwgc/design-work/tree/3752b4935ce02e8b76116d42b523194aa57e44b7/output/tmall-cetaphil-campaign-images) | [全文件索引](atlas.md)涵盖 60 页，逐页抽图再选 17 个重点样本，与仓库的[活动规则](campaign.md)分别记录。历史图不提供当前交易事实。11.03 基准、应用样本和测试副本三个旧节点均未能读取 |

[验收权重和重试次数](review.md)为内部建议，无行业基准含义。完整遍历页面目录和候选结构，视觉检查为逐页总览及节点抽样。后续若指定模板变更，先核对画板和仓库对应章节，更新受影响的案例及验收项，记录替代关系。保持源稿、原始表格、授权素材和临时资源链接在仓库之外。

## 第二轮增量

- [案例与设计推论](brand-library.md)按九家品牌的产品页或演示材料分别标明依据，补充 Baymard 的尺度、附属物与描述性图片研究。以信息组织和可见证据作类比，未将品牌案例写成统一风格规范。
- [混合材质摄影](shots.md)新增白底白物、抛光与纹理共存、彩色透射与流体遮挡。OpenAI 透明素材案例只借深浅底验收，不启用额外生成、合成或图像处理途径。
- [版式特征](profiles.md)记录全索引的逐节点统计口径与视觉抽查边界。保留原[画板目录](atlas.md)和活动指定例外。规则冲突时当期用户确认稿和实际素材优先。
