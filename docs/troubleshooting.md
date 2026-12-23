# 按诊断排查

以下 `FC` 代表项目内的 `python3 .fengchao/skill/scripts/fengchao.py`，或来自独立技能目录的同版脚本。

| 现象 | 先做什么 |
|---|---|
| `legacy_domain_mismatch` | 按提示核对现行领域、旧领域和唯一任务。规则名与确认正文一致时可继续使用，保留历史分类 |
| `progress_review` | 上次记录已满 30 天、分支或来源变化时，先比对当前成果和授权，再登记真实进展 |
| `progress_conflict` | 保留双方证据。重新查 `progress --id 编号` 并对照月日志。冲突未核实前不要覆盖或继续执行 |
| `progress_index` | 核对月日志后用 `compact --reindex` 预览，确认范围再加 `--apply`，留存回退编号 |
| `missing_optional_plan` | 任务仍在，缺的是辅助计划。核实原件、改名或归档情况。暂时无法查证时保留引用，不创建空文件 |
| `broken_link`、`index_dead_row` | 先确认原文件是否归档、改名、被误删。核对实际路径再修正，最后重新 `check` |
| `rule_already_exists`、`rule_not_found` | 打开目标领域的现行段。新增用 added，修改或废除复用原键。不要用改名掩盖冲突 |
| `duplicate_current`、`invalid_source` | 对照范围、正文、前后值和来源记录。先保留双方资料，不凭最新日期挑选赢家 |
| `ambiguous_match` | 用 `--domain` 或 `--scope` 限定。仍不确定时询问用户 |
| `index_gap`、`index_fallback`、`orphan_record` | `FC compact --reindex` 预览。修复需显式加 `--apply`。应用后核对新旧目录和备份编号 |
| `empty_context`、`incomplete_evidence`、`incomplete_coverage` | 根据已确认材料补证。保留旧任务原文，未验证项不要标为通过 |
| `stale_anchor`、`missing_impact_source` | 人工核对路径、流程和真实证据。CLI 不联网探测地址 |
| `uncovered_changes`、`missing_changelog_for_changes` | 确认真实交付、涉及文件以及是否和暂存版本一致，用 `maintain --changed-file` 逐个声明。纯讨论无需伪造日志 |
| `coverage_unknown` | 核实 Git、工作区、分支、会话基线与提交历史。无 Git 项目不影响业务记忆使用 |
| `unsafe_managed_block` | 保留人工内容。检查缺失、重复、交叉的标记及表格冲突 |
| `write_conflict`、`recovery_required` | 暂停并行写入，确认没有正在运行的维护进程。保存相关文件和 `.fengchao/tmp/pending/`，按下文预览 |

## 恢复中断或回退索引

执行 `FC compact --recover` 查看需要恢复的文件。确认后运行 `FC compact --recover --apply`。若要回退一次已经完成的索引修复，使用 `FC compact --restore backup-编号`，核对后再加 `--apply`。后续人工编辑会被保护。出现冲突时先比较备份和当前内容。恢复后运行 `FC check`、`FC doctor`。不要删除整个工作区或强制重置分支。

## 其他常见情况

- 老布局或版本不符，按 [升级步骤](existing-projects.md) 操作。干净克隆没有工具副本时，用外部脚本 `upgrade`。安装在项目内的旧脚本自身无法下载更新。
- 没有 Stop 提醒时，先确认宿主有无执行 hooks、`enabled`、`hook_mode` 和设置文件。已有脏文件、仅改记忆、已覆盖、重复提醒、缺基线和无 Git 均可能静默。
- 自定义 `opencode.json`、用户写的命令和改动过的薄入口会保留，按需自行核对指令。
- 路由被截断或没有命中时，使用稳定名称、领域和别名。`--intent history` 看旧证据，`--as-of` 只回放带日期和版本依据的记录。旧文档中未留存的值无法由索引恢复。
