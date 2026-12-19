# 安装、核验和恢复

从目标项目根目录执行。保留整个技能目录，`scripts/fengchao.py` 内含模板。用 `python3 "/path/to/fengchao-business-memory/scripts/fengchao.py"` 作为外部命令。安装后 `FC` 可用 `python3 .fengchao/skill/scripts/fengchao.py`。

- `init --agents claude,cursor,codex,opencode,agents` 按需选择，默认探测。`--no-hooks` 可省略 Claude 钩子。`--language en` 生成英文记忆。`--memory-root "业务记忆"` 指定项目内目录。`--memory-only` 只建记忆和配置，仍用外部命令。
- 只有用户要求初始化时才安装。已有配置先查 `status`。克隆后缺失工具副本或需要升级时，从完整新版外部目录运行 `upgrade`。保留既有项目记忆。`disable` 摘除宿主入口，`enable` 恢复，默认 `uninstall` 保留记忆。卸载前先检查未完成写入并妥善保存仍需使用的备份。
- Claude 安装时可接入 SessionStart/Stop。其他入口依赖宿主读取规则、调用命令和 Agent 按流程执行。`route`、`remember`、`status` 三个操作始终可通过 CLI 的 `fengwang`、`conversation`、`status` 实现。没有自动执行能力时不宣称已完成维护。

## 写入与回退

- `check` 检查文件、归属、重复和链接，`doctor` 给可疑缺口，`status --format json` 分开报告结构、质量和交付。质量警告只能由实际证据解决。
- `compact --reindex --format json` 预览缺失的导航、记录索引与受管段和原始校验值。核对后才用 `--apply`，保存输出的备份编号。复跑预览应为空。`compact --restore BACKUP` 预览回退，再加 `--apply` 恢复。遇到后续编辑先停止核对。无参数的旧 `compact` 会直接整理路由表。
- 写入中断后，确认没有维护进程正在运行。`compact --recover` 预览未完成事务，再以 `compact --recover --apply` 按清单恢复。并发冲突先保留人工文件和 `.fengchao/tmp/pending/`，核对双方版本，禁止整仓回滚。
- `archive --before YYYY-MM-DD` 依据记录日归档，保留相对引用。`migrate` 用于旧六目录布局。归档或迁移前先备份并核对自定义链接。记忆与工具要分别备份。

## Git 项目可选检查

每次 `maintain` 按项目根逐个传 `--changed-file`，重命名传旧、新两条。`check --strict` 核对工作区内容，`check --staged` 核对暂存文件与一起暂存的交付日志。`check --base REF` 只比对 REF 到 HEAD 的新增日志、声明路径与后续提交。`--warn` 可供非阻断检查。`unknown` 表示证据不足，不能当作已经覆盖。无 Git 项目仍可完整记录业务。

`.fengchao/tmp/` 保存工作区本地摘要、会话基线和防重标记，不提交。自动清理过期会话与交付摘要，恢复备份单独保留。缺失基线、切分支、超时或并行归属不清时人工核对。禁止从 Git 作者推断用户或自动编造业务意图。
