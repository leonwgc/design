# design-skill

用 Codex 自带的图像工具制作商品图和活动视觉。当前维护一个 Skill，调用名为 `$ecommerce-image`。只要有内置生图权限就能出图，无需额外图像服务或 API 密钥。每次生成和改稿会消耗 Codex 额度。

[使用手册](ecommerce-image/README.md) · [Skill 入口](ecommerce-image/SKILL.md) · [全文件索引](ecommerce-image/references/atlas.md) · [天猫画板导览](ecommerce-image/references/art-direction.md) · [活动规范](ecommerce-image/references/campaign.md) · [研究依据](ecommerce-image/references/sources.md) · [回归示例](tests/scenarios.md)

## 直接使用

在 Codex 打开本仓库，附上商品照片，发送以下请求即可，无需全局安装。

> 请先读取 ecommerce-image/SKILL.md。图 1 是在售商品，图 2 只参考光线。做一张方形主图，把正标和瓶肩留清楚，不加宣传字。只用 Codex 内置生图，完成后对照原图确认件数和包装。

如果已经装到个人 Skills，使用 `$ecommerce-image` 替代第一句。需要安装时只复制完整的 `ecommerce-image/` 目录到本机 Skills 目录，保留现有同名修改并先备份。仓库本身无需进入扫描目录。

## 查找参考

[60 页设计索引](ecommerce-image/references/atlas.md)覆盖日常、季节、大促、联名与派样。10,469 条候选可按画板名、尺寸和页面检索，含模板与素材。已查看各页总览和 136 张不同节点样图。选定基准前仍要打开具体画板。

```sh
python3 -B ecommerce-image/scripts/find_board.py 大白罐 身体油 --size 750x1000 --page 54
```

脚本只查询本地清单并列出 Figma 链接。页号对应索引顺序。名称有简称或缺容量时用较短的词检索，不能只凭名称确认商品、版本或赠品。

## 交付标准

每张图先找到当前同类稿。按相同浏览尺寸和原尺寸逐项对照，商品、摄影、商业表达、构图、色彩、文字任一退步就修。没有可核对的基准或仍有关键差异时，只交付待核预览。不能用总分盖过单项退步。生成结果有随机性，验收结论只对看过的版本有效。

## 按用途选入口

| 想做什么 | 看哪里 |
|---|---|
| 白底、棚拍、玻璃、金属、织物与多件套装 | [图型与光线](ecommerce-image/references/shots.md) |
| 多图参考、换背景、单改标题、透明图 | [内置生图方法](ecommerce-image/references/builtin.md) |
| 借日常设计做新创意 | [17 张画板中的构图选择](ecommerce-image/references/art-direction.md) |
| 双11三波、11.03 底栏、赠品、标记、对比图 | [丝塔芙活动规则](ecommerce-image/references/campaign.md) |
| 评审和修正 | [逐图验收](ecommerce-image/references/review.md) · [常见问题](ecommerce-image/why.md) |

本仓库交付位图。需要可编辑 Figma 图层时沿用 [design-work](https://github.com/leonwgc/design-work) 的独立流程。私有画板链接依赖原账号权限，仓库未复制设计原图、实际交易表或人物素材。

## 维护

只改一处权威规则，正文按条件引用。修改前确认上游版本、可见画板和历史修订是否仍适用。更新后运行 `python3 -B tests/check.py` 与 `python3 -B tests/test_quality.py`（Python 3.9+），用本机 skill-creator 的 `quick_validate.py` 校验 `ecommerce-image`，再走读对应[行为场景](tests/scenarios.md)。静态检查不代表视觉验收。
