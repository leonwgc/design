# design 仓库升级

任何版本升级都要交付单一完整版 design.zip。仅评审或咨询不触发打包。不要自动安装或同步到 Codex，不改 Figma。

1. 保留现有修改。升级 design/ 或交付说明时，递增 design/VERSION，更新 distribution/版本说明.md 的第一行和变更点。同步维护 README、教程、安装指引、示例和测试。打包内容只来自 design/ 与 distribution/ 的四份说明。
2. 在仓库根目录执行 python3 -B tools/release.py --check，运行完整测试与隔离解压验证。用仓库现有 Skill 校验和实际任务检查行为。运行时不需要额外生图，除非用户要求实测。
3. 完成升级后必须执行 python3 -B tools/release.py 自动打包到当前用户桌面的 design.zip 并回读。对应实际桌面重定向时使用 --desktop 指定已经核实的目录。旧包备份到桌面外。只在明确的其他交付范围下调整。失败要报告，不要用 git archive 替代。发布目标不属于本项目或旧包异常时不要覆盖。
4. 报告版本、整包 SHA-256、说明和文件数、备份位置、测试范围及未验证项。不要将 ZIP、原始图片或备份加入 Git。提交和推送仍需用户授权。

## 安装请求和正式发布

用户要安装或检查更新时先读 INSTALL.md。不要触发仓库维护或生图；仅用户明确要求才安装。当前维护工作不得安装到操作人的 Codex。
正式升级的步骤 2 前，用 python3 -B tools/release.py --pin 生成并审查 release.json，提交到同一版本中。正式版本号只用递增的三段数字。推送 master 的 design/VERSION 变化会触发受限于本仓库的发布工作流。仅在已获发布授权时执行。核对 Actions 结果、Release 标签、附件摘要与桌面包。若失败先核对已有标签、草稿及版本，不重发覆盖。
