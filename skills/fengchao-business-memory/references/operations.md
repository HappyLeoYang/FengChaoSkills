# 安装、核验和恢复

从目标项目根目录执行。保留整个技能目录，`scripts/fengchao.py` 内含模板。用 `python3 "/path/to/fengchao-business-memory/scripts/fengchao.py"` 作为外部命令。安装后 `FC` 可用 `python3 .fengchao/skill/scripts/fengchao.py`。

- `init --agents all` 接入所有支持的项目工具。也可按需选择，如 `init --agents codex,kimi-code,pi`。省略时探测项目文件。`--no-hooks` 可省略 Claude Code 钩子。`--language en` 生成英文记忆。`--memory-root "业务记忆"` 指定项目内目录。`--memory-only` 只建记忆和配置，仍用外部命令。
- 只有用户要求初始化时才安装。已有配置先查 `status`。克隆后缺失工具副本或需要升级时，从完整新版外部目录运行 `upgrade`。保留既有项目记忆。`disable` 摘除宿主入口，`enable` 恢复，默认 `uninstall` 保留记忆。卸载前先检查未完成写入并妥善保存仍需使用的备份。
- `agents --format json` 只读列出入口。用新版外部脚本执行 `upgrade --agents all` 或 `upgrade --agents claude-code,qoder` 追加工具。原 `upgrade` 保留原选择。Codex、Antigravity、DeepSeek Harness、Kimi Code、ZCode、Pi 与 `agents` 共用一份项目入口。Qoder、Cursor、OpenCode、Claude Code 使用各自的项目目录。
- Claude Code 可接入 SessionStart/Stop。其他入口依赖宿主读取规则、调用命令和 Agent 按流程执行。`route`、`remember`、`status` 三个操作始终可通过 CLI 的 `fengwang`、`conversation`、`status` 实现。没有自动执行能力时不宣称已完成维护。
- 普通 Claude 和 Kimi 分别用 `export-client claude --out claude.zip`、`export-client kimi --out kimi.zip` 生成独立导入包。仅含技能说明，也可选择 `.md`。导入和移除由用户在客户端完成。先取得资料访问授权，无权写回时仅给出草稿与证据。`--agents claude-app,kimi` 只列出导入提示，旧 `--agents claude` 仍接入 Claude Code。

## 写入与回退

- `check` 检查文件、归属、重复和链接，`doctor` 给可疑缺口，`status --format json` 分开报告结构、质量和交付。质量警告只能由实际证据解决。
- `compact --reindex --format json` 预览缺失的导航、记录索引与受管段和原始校验值。核对后才用 `--apply`，保存输出的备份编号。复跑预览应为空。`compact --restore BACKUP` 预览回退，再加 `--apply` 恢复。遇到后续编辑先停止核对。无参数的旧 `compact` 会直接整理路由表。
- 写入中断后，确认没有维护进程正在运行。`compact --recover` 预览未完成事务，再以 `compact --recover --apply` 按清单恢复。并发冲突先保留人工文件和 `.fengchao/tmp/pending/`，核对双方版本，禁止整仓回滚。
- `archive --before YYYY-MM-DD` 依据记录日归档，保留相对引用。`migrate` 用于旧六目录布局。归档或迁移前先备份并核对自定义链接。记忆与工具要分别备份。

## 核对历史资料

1. 先查 `check` 的严重程度、文件行号与来源。需要汇总时用 `doctor`。若同时有错误，优先处理真实冲突。`--warn` 只改变退出码。
2. `legacy_domain_mismatch` 表示旧任务和现行规则的名称、确认正文一致且来源唯一。回答现状用当前领域，追溯时说明任务里登记的原领域。若要解释改分类的原因，先找明确的变更依据。
3. `missing_optional_plan` 表示已保存的任务缺少关联计划。仍可用任务回答已交付的内容。解释当时的方案或取舍时先查原件、归档和版本历史，找不到就说明缺口。不得根据落地结果倒推原计划。
4. 只有上述警告时，正常维护和重建索引均可继续，原警告会保留。新交付只能链接实际存在的来源。出现 `invalid_source`、`duplicate_current` 或 `broken_link` 时，对照现行条目、任务或对话原文及版本记录。不能确认的结论标明待核实。
5. 提出修复建议时列明证据、拟改文件和对现行结论的影响。修复原始资料需要明确授权，修改前保留可恢复副本。切勿改写旧领域、删链接或编造计划来消除警告。修复后重新核对来源和 `check` 输出。

## Git 项目可选检查

每次 `maintain` 按项目根逐个传 `--changed-file`，重命名传旧、新两条。`check --strict` 核对工作区内容，`check --staged` 核对暂存文件与一起暂存的交付日志。`check --base REF` 只比对 REF 到 HEAD 的新增日志、声明路径与后续提交。`--warn` 可供非阻断检查。`unknown` 表示证据不足，不能当作已经覆盖。无 Git 项目仍可完整记录业务。

`.fengchao/tmp/` 保存工作区本地摘要、会话基线和防重标记，不提交。自动清理过期会话与交付摘要，恢复备份单独保留。缺失基线、切分支、超时或并行归属不清时人工核对。禁止从 Git 作者推断用户或自动编造业务意图。
