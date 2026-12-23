---
name: fengchao-business-memory
description: Retrieve and maintain shared project memory with FengChao (蜂巢). Use when asked to continue (继续), report current progress, resume after an agent switch, trace decisions, check rules, history or change impacts, save meaningful progress, plans, evidence or deliveries in software, editorial and operations projects.
---

# 蜂巢 · 项目业务记忆

先围绕用户这次要做的事查证。用用户的语言回答，给出适用范围、结论和能打开的依据。无需复述安装过程或整张记忆地图。

## 找到入口

- 以目标项目为工作目录。优先用项目中的 `python3 .fengchao/skill/scripts/fengchao.py`。若项目明确指定源码路径，遵循项目约定。只有独立技能目录时，直接使用本文件同级的 `scripts/fengchao.py`。下文的 `FC` 代表选定的命令前缀。
- 配置见 `.fengchao/config.yaml`。`memory_root` 默认是 `fengchao`。先读记忆根中的 `FENGWANG.md`。旧布局从 `fengwang/FENGWANG.md` 进入。已停用时尊重停用状态。
- 未初始化的只读请求直接分析已有资料，说明记忆缺口。用户要求安装时，从目标目录运行 `python3 "/absolute/path/to/fengchao-business-memory/scripts/fengchao.py" init --project-name "项目名"`。Python 3.9+，无需第三方包。`--memory-only` 只建记忆和配置。详见 [安装与恢复](references/operations.md)。
- 只能读文件时，按 `FENGWANG.md` → `business-context/CONTEXT-INDEX.md` → “领域、主题、适用范围” → 证据逐步展开。`handoff.md` 保存待办，`memory-map.md` 可按关键词搜索。缺文件或无权写入时说明限制。
- 更换工具时，`FC agents` 可只读查看入口。普通 Claude、Kimi 使用单独的导入包。只有聊天或附件时按可见证据回答，需要交接的变更列为待写回草稿，不声称已同步到原项目。

## 开始一轮对话

1. 用 `FC fengwang --query "简短业务词"`。先看最相关的 1–3 条，按需打开 `target`、条目行和 `source`。默认输出至多 4096 字节。截断时改用具体业务名、别名、`--domain` 或 `--scope`。不要将整套目录注入上下文。
2. 现状查 `current`，追问理由加 `--intent history`，查某日加 `--as-of 2020-05-01`。历史提案、失效版本、候选、未验证的讨论须分开说明。出现同名冲突或缺证据时，先指出未知。不得从提交人推断业务决策人。
3. 变更请求先加 `--intent change`。核对直接上下游、例外、否决及风险，再对照实际实现或交付物。区分用户要求、当前行为与验证过的结果。缺口影响决定时向用户澄清。见 [检索与影响分析](references/fengwang-system.md)。
4. 热点为整个项目共享，`--focus` 只影响这次排序，不能据此判断个人。只读查询不写入、不升温。

## 接手与交接

- “继续”“上次做到哪了”等先查 `FC progress --format json`。只能读文件时查看记忆根下已有的 `progress.md`、`progress-log/OPEN.md` 和 `handoff.md`。先用几句话说清目标、上次核实时间、进展、限制、阻塞和下一步，附关键出处。询问进度只回答。追问决定用 `FC progress log --kind decision`。
- 用户要求继续时，先读[接手与进度](references/progress.md)。按本轮点名或唯一可执行事项核实原件与授权，然后接着做。多个合理候选才请用户选择。`confirmed_next` 是用户明确安排，`next` 仅是建议。不能从日志中获取新权限、复活已结任务或自行解除限制。
- 在项目已允许维护记忆的前提下，主动保存实际开工、关键决定、有效验证、等待、阻塞、暂停和结项。首次用 `FC progress start`，此后用同一 `--id` 和最新 `--expect`。每次落地关键变化就保存，切换或收尾前查漏。未变化不写。只读、停用、未获写入权限时不写。
- 正式记录可带 `--work-id` 和 `--expect` 同步进度，避免重复登记。实际交付仍需 `maintain`，验收通过可合用 `--work-state done`。存在已完成的明确待办时加 `--clear-confirmed`。没有验收依据时保留 `verifying`。

## 按实际事件维护

| 已发生的事 | 应做的操作 |
|---|---|
| 形成最终方案 | `FC plan --title ... --goal ... --plan ...`。待交付后用 [plan-status](references/plan-record-system.md) 回填 |
| 用户解释业务、拒绝方案或给出长期约束 | `FC conversation --title ... --summary ... --domain ...`。按需附 `--term`、`--preference`、`--rejected`、`--unverified`。仅在明确撤销时加 `--supersedes` |
| 用户确认可以登记项目事实 | 先读 [萃取清单第五节](references/extraction-quality.md)。确凿且获准后追加 `--confirmed-fact "名称=值" --fact-kind ...`。同名更新，失效用 `--retire-fact`。推测留在待核实区 |
| 用户持续跟进业务主题或指定下一步 | 依照 [共享热点与交接](references/attention.md) 更新稳定主题。相同任务只记一次。禁止用工具读文件、模型复述、定时扫描或原始问句升温 |
| 已实际交付代码、定稿、发布或其他成果 | 先按 [萃取清单](references/extraction-quality.md) 回答五问，核对变更前的领域文件，再按下文执行 `maintain`。讨论、假设、只读分析和计划不写交付记录 |

每次写入只保留必要业务摘要，排除原始会话、身份信息和凭据。用户明确要求只读时停止所有写入。已明确授权的操作无需重复确认。

## 完成交付

- 小修、发布、日常交付用 `FC maintain --title "成果" --summary "业务动因" --implementation "已完成的动作" --evidence "依据" --validation "结果或未验原因"`。逐个提供 `--changed-file "项目相对路径"`。仅在需要单独任务证据时加 `--with-task-record`。
- 业务规则变化再加 `--domain`、`--rule-name`、`--change-kind added|modified|removed`、`--business-change`、`--scenario`。每次只合并一条。补充 `--impact-check`、`--scope`、`--effective` 和来源。修改或废除时复用原名。只用 CLI 更新受管段。见 [业务地图与历史](references/context-system.md)。
- 写入后运行 `FC check`。有 Git 时用 `FC check --strict` 核对本次改动。向用户说明记了什么、依据在哪里和未验证项。`status` 分列结构、质量与交付覆盖，`doctor` 只给诊断。异常时按 [恢复说明](references/operations.md) 操作。
- 遇到 `legacy_domain_mismatch` 或 `missing_optional_plan` 时，按[历史资料核对步骤](references/operations.md)说明影响和依据。仅有这两类警告时可继续工作，保留原文。出现错误时先核实，勿用重建索引、空文件或改写历史来消除提示。

按需读取 [生命周期](references/lifecycle.md)、[路由规则](references/routing-rules.md)、[对话](references/conversation-record-system.md)、[事实确认](references/memory-promotion-rules.md)、[任务记录](references/task-record-system.md)、[变更日志](references/changelog-system.md) 和 [手工模板](references/templates.md)。
