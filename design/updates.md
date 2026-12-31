# 查询版本和升级

先分清用户问的是个人已安装的 design，还是要改一张设计图。只有明确安装或升级个人 Skill 才写文件。仓库开发、评估、只查更新均不触发安装。使用运行时可访问的 Python 3.9+，无需用户开终端。

- 「查看 design 版本」只读当前入口旁的 VERSION。用已安装的 scripts/update.py 加 --local 验证版本和清单，不联网。
- 「检查 design 更新」「有新版吗」运行 scripts/update.py --check，查最新稳定版和本地版本，不下载 ZIP、不写入。若网络异常或服务限流，说明暂时无法判断。
- 「升级 design」用安装位置的 scripts/update.py --upgrade。先验身份、正式标签、校验值和发布清单，只取更高版本。每项都用 `python3 -I -B 脚本绝对路径 参数`，Windows 可使用 py -3。使用前确认脚本来自可信包。备份和恢复遵循 [安装器](scripts/install.py)。升级完成后用新版再做 --local，报告结果与备份。异常时保留原件，不绕过冲突。
- 初次在线安装请读取[官方入口](https://github.com/leonwgc/design/blob/master/INSTALL.md)，审查同一版本的 [更新脚本](scripts/update.py) 和安装器后用 --install。在线安装和升级无需 GitHub 账号，不索取令牌，不自动改用其他仓库。
- 附件安装或更新遵循包根目录的安装说明。即使在线不可用也可离线安装。来自未知发布者的文件不能仅靠内部清单证明可信。安装后在下一轮或新对话用「只写一条商品主图提示词，先别生图」验证。
