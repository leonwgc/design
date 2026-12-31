# design

用 Codex 内置生图做商品主图、活动海报和同系列套图。安装后，上传商品照片，直接用日常语言描述需求即可，不需要前缀。生图和改稿会消耗 Codex 额度，无需另配图像服务密钥。

## 一句话安装

**当前仓库为私有。** 没有仓库权限时，请向提供者取得完整的 `design.zip`，拖入 Codex 并说「安装这个 Skill」。这条路径无需 GitHub 账号。

以下在线口令要求官方仓库和稳定发布能够匿名读取。私有期间请使用 ZIP。

```text
帮我安装 https://github.com/leonwgc/design 里的 design Skill
```

**手里已有 `design.zip`？** 把完整压缩包拖进 Codex，发送「安装这个 Skill」。如果客户端读不到附件，附上 ZIP 的本地路径即可。安装需要本机 Python 3.9 或更高版本，写入时可能需要确认权限。[安装说明](distribution/安装说明.txt)

## 一句话升级

装好支持在线更新的版本且稳定版可匿名访问时，说下面这句话。有新版时先备份再升级，版本和文件都一致时跳过。

```text
升级 design
```

只读可以说「查看 design 版本」或「检查 design 更新，先别安装」。若没有自动识别，请说「请读取已安装的电商摄影与活动设计 Skill，按其中的版本流程检查更新」。[在线流程与备用方式](INSTALL.md)

早期离线版或无法联网时，把新版 `design.zip` 拖进 Codex，同样说「安装这个 Skill」。[查看版本说明](distribution/版本说明.md)

## 常用生图指令

上传清楚的商品正面照后，说「帮我做一张电商主图」或「把这个产品拍得高级一点」。有两张图时可以说「图一是我的商品，参考图二的风格重新设计」。继续改同一张图时可以说「产品再大一点，背景简单一点」。想先听建议就说「这张主图有什么问题？先别改图」。如果上下文不足，请说明对象或重附图片。

**第一张白底主图**　上传一张商品正面照，复制这句。

```text
用我上传的商品照做一张 1:1 白底主图。保留包装比例、商标和容量，瓶底有轻微接触阴影，不加宣传字。完成后对照原图检查包装。
```

**商业摄影换景**　上传商品照，按实际商品替换材质和场景。

```text
把图 1 的琥珀色精华瓶放到浅灰石台上，做一张 3:4 商业摄影图。左后方透光，正标清晰，保留泵头和液位。只换背景与光线。
```

**双 11 活动主图**　依次上传本期原稿、正装商品图和赠品图。

```text
图 1 是本期双 11 原稿，图 2 是两罐共用的正装素材，图 3 是实际赠品。重新设计蓝色礼盒舞台，生成一张方形主图。保留标题、价格、日期和赠品条件，逐项核对包装和脚注，列出看不清或有变化的地方。
```

**同系列多款商品**　每款上传一张原图。

```text
图 1 和图 2 各是一款商品。分别生成一张方形主图，统一机位、光线和背景，每款沿用自己的包装和容量。分两张交付，不拼图。
```

**只改标题**　上传要修改的成图。

```text
只把图 1 顶部标题改成“冬日礼遇”，深蓝色单行。改完对照原稿复查商品、价格和底部小字，标出其他变化。
```

精确包装、价格和密集小字可能在生成时改变，投放前请对照原稿核实。[更多指令](distribution/常用生图指令.md) · [使用教程](distribution/使用教程.md)

## 进阶参考

[使用手册](design/README.md) · [Skill 入口](design/SKILL.md) · [全文件索引](design/references/atlas.md) · [天猫画板导览](design/references/art-direction.md) · [活动规范](design/references/campaign.md) · [研究依据](design/references/sources.md) · [回归示例](tests/scenarios.md)

### 已在 Codex 打开本仓库

在 Codex 打开本仓库，附上商品照片，发送以下请求即可，无需全局安装。

> 请先读取 design/SKILL.md。图 1 是在售商品，图 2 只参考光线。做一张方形主图，把正标和瓶肩留清楚，不加宣传字。只用 Codex 内置生图，完成后对照原图确认件数和包装。

安装后可以直接说需求。需要安装时用下文的完整版 ZIP，保留版本清单。不要把整个仓库放入扫描目录。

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

### 正式版维护

发布人先更新三段式版本号与四份说明，运行 `python3 -B tools/release.py --pin` 生成待审查的 [release.json](release.json)。再运行 `python3 -B tools/release.py` 验证并更新桌面包。只有正式版本号文件随获准变更推到 master，或维护者手动触发时，[发布工作流](.github/workflows/release.yml)才会运行。它会重新测试、比对整包摘要、检查标签和已有发布，验证单一草稿附件后再发布，最后下载复验。相同提交和摘要不重发，冲突和未完成草稿保留供检查。不要删除标签或覆盖已有附件来修复错误。

[稳定发布列表](https://github.com/leonwgc/design/releases)的可见性与仓库一致。私有期可在授权范围内使用 ZIP；不能通过匿名安装访问私有内容。当前设计资料和历史公开前需另行确认发布权限。
