# design

用 Codex 自带的图像工具制作商品图和活动视觉。当前维护一个 Skill，调用名为 `$design`。只要有内置生图权限就能出图，无需额外图像服务或 API 密钥。每次生成和改稿会消耗 Codex 额度。

[使用手册](design/README.md) · [Skill 入口](design/SKILL.md) · [全文件索引](design/references/atlas.md) · [天猫画板导览](design/references/art-direction.md) · [活动规范](design/references/campaign.md) · [研究依据](design/references/sources.md) · [回归示例](tests/scenarios.md)

## 直接使用

在 Codex 打开本仓库，附上商品照片，发送以下请求即可，无需全局安装。

> 请先读取 design/SKILL.md。图 1 是在售商品，图 2 只参考光线。做一张方形主图，把正标和瓶肩留清楚，不加宣传字。只用 Codex 内置生图，完成后对照原图确认件数和包装。

如果已经装到个人 Skills，使用 `$design` 替代第一句。需要安装时用下文的完整版 ZIP，保留版本清单。不要把整个仓库放入扫描目录。

## 查找参考

[60 页设计索引](design/references/atlas.md)覆盖日常、季节、大促、联名与派样。10,469 条候选可按画板名、尺寸和页面检索，含模板与素材。首轮查看各页总览和 136 个不同节点。本轮另核对 20 个实测题的参考图，包含部分重合节点。选定基准前仍要打开具体画板。

```sh
python3 -B design/scripts/find_board.py 大白罐 身体油 --size 750x1000 --page 54
python3 -B design/scripts/find_board.py 大白罐 --style 礼盒 --density 密 --signal 赠品 --details --limit 3
python3 -B design/scripts/find_board.py 大白罐 1100g --similar 6398:28570 --details --limit 3
```

[特征索引](design/references/profiles.md)补齐全部 10,469 个候选的文字量、小字与活动线索，页面风格根据视觉样图归纳。脚本只查询本地清单并列出 Figma 链接。页号对应索引顺序。名称有简称或缺容量时用较短的词检索，不能只凭名称确认商品、版本或赠品。

## 交付标准

每张图先找到当前同类稿。按相同浏览尺寸和原尺寸逐项对照，商品、摄影、商业表达、构图、色彩、文字任一退步就修。没有可核对的基准或仍有关键差异时，只交付待核预览。不能用总分盖过单项退步。生成结果有随机性，验收结论只对看过的版本有效。

## 按用途选入口

| 想做什么 | 看哪里 |
|---|---|
| 新提案与跨品牌研究 | [创意选择](design/references/creative-direction.md) · [九个品牌案例](design/references/brand-library.md) |
| 精确保真与密集文字 | [商品身份](design/references/product-fidelity.md) · [中文排版](design/references/typography.md) |
| 同题复测与失败定位 | [20 个真实画板](tests/benchmark.md) · [返工方法](design/references/failure-cases.md) · [评分核算](design/references/review.md) |
| 白底、棚拍、玻璃、金属、织物与多件套装 | [图型与光线](design/references/shots.md) |
| 多图参考、换背景、单改标题、透明图 | [内置生图方法](design/references/builtin.md) |
| 借日常设计做新创意 | [17 张画板中的构图选择](design/references/art-direction.md) |
| 双11三波、11.03 底栏、赠品、标记、对比图 | [丝塔芙活动规则](design/references/campaign.md) |
| 评审和修正 | [逐图验收](design/references/review.md) · [常见问题](design/why.md) |

本仓库交付位图。需要可编辑 Figma 图层时沿用 [design-work](https://github.com/leonwgc/design-work) 的独立流程。私有画板链接依赖原账号权限，仓库未复制设计原图、实际交易表或人物素材。

## 维护

只改一处权威规则，正文按条件引用。修改前确认上游版本、可见画板和历史修订是否仍适用。更新后运行 `python3 -B tests/check.py` 与 `python3 -B -m unittest discover -s tests`（Python 3.9+），用本机 skill-creator 的 `quick_validate.py` 校验 `design`，再走读对应[行为场景](tests/scenarios.md)。静态检查不代表视觉验收。

## 交付给其他人

个人使用的收件人无需 GitHub 账号。拖入完整 design.zip 并说「安装这个 Skill」。参考[安装或升级](distribution/安装说明.txt)、[使用教程](distribution/使用教程.md)、[常用指令](distribution/常用生图指令.md)、[版本说明](distribution/版本说明.md)。客户端需能读附件、运行本机 Python 3.9+ 并获得必要写权限。版本清单检测损坏，不是发布者签名。只安装可信来源。

维护时遵循[升级流程](AGENTS.md)。修改版本与说明，运行 `python3 -B tools/release.py`。这一个命令会运行离线回归、打包、在隔离目录逐项解压对比并备份旧版，最后替换桌面 design.zip。只做检查请加 `--check`。脚本不安装 Skill，不监听文件变化，不触发网络或 Git 操作。清单由构建时生成。解压后仅一个 design/，旁边四份中文说明；禁止再次嵌套仓库目录。
