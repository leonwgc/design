# 安装、升级和只查版本

**无需 GitHub 账号。** 打开能联网、能访问本机文件的 Codex，复制下面对应的一句话发送即可。

## 一句话安装

```text
帮我安装 https://github.com/leonwgc/design 里的 design Skill
```

## 一句话升级

```text
升级 design
```

有新版时先备份再升级。版本和文件都一致时跳过，发现本地修改时保留原文件。只想查版本可以说「查看 design 版本」或「检查 design 更新，先别安装」。

**也可以用 ZIP 安装或升级。** [下载最新版 design.zip](https://github.com/leonwgc/design/releases/latest/download/design.zip)，把完整文件拖进 Codex，说「安装这个 Skill」。如果读不到附件，就提供文件的本地路径。

本机需要 Python 3.9+，写入时可能需要授权。无需自己开终端或提供令牌。早期版本不支持在线升级时也可以使用 ZIP。[查看完整离线步骤](distribution/安装说明.txt)

如果 Codex 没有识别安装请求，补充「请先读取 https://github.com/leonwgc/design/blob/master/INSTALL.md，按官方稳定版流程安装 design」。

## 给 Codex 的首次在线安装步骤

1. 用户只问版本时不要安装。确认目标恰好是 leonwgc/design，GitHub 仓库 ID 为 1519066480。只使用 HTTPS 和官方仓库的稳定发行渠道。不能匿名读取时说明原因，保留本地文件。收件人不需要上传令牌。
2. 读取官方仓库的 [latest release](https://api.github.com/repos/leonwgc/design/releases/latest)，核对为已发布的正式版且标签严格匹配 v数字.数字.数字。取同一标签下的 design/scripts/update.py 和 design/scripts/install.py，在本地全新的临时目录里用固定文件名保存并审查。原始文件地址格式为 `https://raw.githubusercontent.com/leonwgc/design/<正式标签>/design/scripts/<文件名>`。禁止从其他域名、分叉或未知分支取得可执行文件。不要直接复制仓库开发目录，安装必须保留包内清单。
3. 比对客户端真实扫描位置，按[更新器](design/scripts/update.py)执行。Mac 使用 `python3 -I -B "<临时目录>/update.py" --install`，Windows 可用 `py -3 -I -B "<临时目录>\update.py" --install`。所有路径使用独立参数。只有明确要求安装才能用 --install。该流程会二次查询官方最新版、校验标签记录与 GitHub 提供的摘要，再按需取包和[安全安装](design/scripts/install.py)。未知来源、无法读取或校验出错，停止写入。
4. 在实际安装目录用新版 scripts/update.py --local 复验。说明版本、路径、备份及未测试项。第一次安装后，在下一轮让用户上传原片，说「帮我做一张电商主图」。不自行调用生图。真实新会话选择受客户端和其他 Skill 影响。
5. 后续直接用已安装的脚本与[查询及升级说明](design/updates.md)。--local 不联网，--check 不取 ZIP，--upgrade 仅为已安装版本升级。仅在用户要求时运行，不设置后台任务。

## 可信边界

核对指定版本时以包内 VERSION、清单和版本说明为准，在线渠道只提供已发布的稳定版。2.6.1 随包提供 104 个场景、六种工作模式、包装与精修检查、多稿排序及只读像素测量。运行仍只依赖 Python 3.9+ 标准库。安装后可另开会话说「用场景库筛年货节、三件商品、竖版，排除列车，只给三个构图，不出图」。应返回三种不同手法，不能据此认定已生图或已验收。

[GitHub Release 资产元数据](https://docs.github.com/en/rest/releases/assets)提供附件摘要。校对该值、发行标签中 release.json 的值与实际下载内容，另校对 ZIP 内部清单。信任边界是 GitHub 和官方仓库维护者，未设置独立发布者签名或第三方背书。离线收件人可通过可信的另一渠道比对整包 SHA-256。不要执行未经审查的陌生附件。
