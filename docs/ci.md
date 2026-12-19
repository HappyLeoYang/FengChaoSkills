# 检查工作区、暂存区和 PR

在已安装 v0.4 的项目根运行。示例中的 `FC` 是命令行脚本路径。

```bash
FC=.fengchao/skill/scripts/fengchao.py
python3 "$FC" check
python3 "$FC" check --strict
python3 "$FC" check --staged
python3 "$FC" check --base origin/main --format json
```

| 检查 | 对照内容 | 不能证明的内容 |
|---|---|---|
| 默认 | 必需文件、链接、现行值、来源归属、中断状态 | 具体业务语义和线上行为 |
| `--strict` | 当前工作区变化与成功维护时保存的路径和内容摘要。旧参数 `--require-records-for-git-changes` 仍可用 | 谁修改了文件、每项实现是否符合真实业务 |
| `--staged` | 暂存的文件和新增日志，按本地交付摘要比对版本 | 本机缺少对应摘要时无法确认版本 |
| `--base REF` | REF 到 HEAD 的变更文件、新增日志声明的范围、日志之后的提交 | 同一提交内每次中间改动、在其他机器上的本地摘要 |

`delivery.state` 取 `clean`、`covered`、`uncovered` 或 `unknown`。`proof=declared` 表示只证实了声明范围。`--staged` 和 `--base` 的覆盖判定取各自 Git 视图，常规结构检查仍读取当前检出文件。PR 建议在干净检出上运行。

`check` 结构错误和确认漏记返回 1。警告和范围未知默认返回 0，`--warn` 输出诊断并允许继续。团队可按 [JSON 契约](DESIGN.md) 单独处理 `unknown`。每次实际交付提供项目相对路径，重复 `--changed-file`，重命名同时列出旧、新路径。

## CI 示例

将 [fengchao-memory-check.yml](ci/fengchao-memory-check.yml) 放入目标项目的 `.github/workflows/`。默认以 PR 的 base SHA 与检出的合并结果比较。检查任务只读，单独的提醒任务仅为同仓 PR 留一次提醒。若不需要评论，删除 `remind` 任务。开启拦截前先核查项目是否在 CI 中提供工具副本和完整提交历史。团队使用其他安装位置时相应调整脚本路径。

## 可选本地钩子

```bash
python3 "$FC" install-git-hook
python3 "$FC" install-git-hook --remove
```

安装和移除二选一。钩子运行 `check --warn --staged`，只提醒。原有 pre-commit 内容保留。Claude Stop 的会话规则见 [团队协作](team-workflow.md)。
