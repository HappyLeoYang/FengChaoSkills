# 不同 AI 如何接手同一个项目

能打开项目目录的工具从同一份记忆读写。只能访问聊天或附件时，先导入客户端技能，再提供与问题相关的资料。两种接入方式可以同时使用。

## 已有项目只需一次升级

在已有 `.fengchao/config.yaml` 的项目根目录执行。

```bash
uvx fengchao-skills upgrade --agents all
```

`all` 追加所有项目入口，列出两个客户端的导入地址。只升级原有工具时去掉 `--agents all`。只想新接入 Kimi Code 和 Pi 时，把 `all` 换成 `kimi-code,pi`。这些操作保留原有的记忆根、业务记录、语言、钩子偏好和停用状态。升级无需重建索引。

新项目用 `uvx fengchao-skills init --agents all`，不需要 Claude Code 会话钩子可加 `--no-hooks`。省略 `--agents` 时，蜂巢按项目文件探测。未探测到工具时会询问，非交互环境按全部接入处理。重复初始化同一已接入项目会保留原配置并追加工具。配置冲突时停止并保留原文件。

## 项目入口

项目中只有一份 `.fengchao/skill/` 和一份业务记忆。下表的“共享入口”指根目录 `AGENTS.md` 中的蜂巢说明和 `.agents/skills/fengchao-business-memory/SKILL.md`。同时选择多种工具时，相同路径只写一次。其他支持该目录的工具也可能自行发现它。

| 工具及官方文档 | `--agents` 名称 | 蜂巢写入的项目入口 |
|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `codex` | 共享入口 |
| [Antigravity](https://antigravity.google/docs/skills/) | `antigravity` | 共享入口，沿用[项目规则](https://antigravity.google/docs/rules/) |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/skills.md) | `deepseek-harness` 或 `dsh` | 共享入口，按所选配置加载[项目指令](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/context/agent-instructions/README.md) |
| [Kimi Code](https://www.kimi.com/code/docs/en/kimi-code-cli/customization/skills) | `kimi-code` | 共享入口 |
| [ZCode](https://zcode.z.ai/cn/docs/skill) | `zcode` | 共享入口，工作区根部的 [AGENTS.md](https://zcode.z.ai/en/docs/agents) 提供项目指令 |
| [Pi](https://docs.pi.dev/latest/skills) | `pi` | 共享入口。在 Pi 中核实并信任项目后，检查 `/skill:fengchao-business-memory` 是否可用 |
| 通用 AGENTS.md | `agents` | 共享入口。仅读取项目指令的工具可从指令进入 |
| [Qoder](https://docs.qoder.com/extensions/skills) / [Qoder CLI](https://docs.qoder.com/cli/Skills) | `qoder` | `.qoder/skills/` 和 [AGENTS.md](https://docs.qoder.com/user-guide/rules) |
| [Claude Code](https://code.claude.com/docs/en/skills) | `claude-code` | `CLAUDE.md`、`.claude/skills/`、`.claude/commands/`，可选 [SessionStart 和 Stop 钩子](https://code.claude.com/docs/en/hooks) |
| [Cursor](https://cursor.com/docs/context/rules) | `cursor` | `.cursor/rules/fengchao.mdc` 和 `.cursor/commands/` |
| [OpenCode](https://opencode.ai/docs/migrate-v1) | `opencode` | `AGENTS.md`、`.opencode/skills/` 和 `.opencode/commands/`。无现有配置时写入 `opencode.json` 的指令路径 |

支持名称中的空格、大小写和中英文逗号，例如 `--agents "Claude Code, DeepSeek Harness, Kimi Code"`。旧配置中的 `claude` 仍指 Claude Code。命令行 `--agents claude` 保留该行为，并额外给出普通 Claude 导入地址。仅需普通版时用 `claude-app` 或直接下载下方导入包。

## Claude 和 Kimi 普通客户端

| 客户端 | 安装方式 |
|---|---|
| [Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) · `claude-app` | 下载 [Claude ZIP](https://github.com/HappyLeoYang/FengChaoSkills/releases/download/v0.5.0/fengchao-claude-v0.5.0.zip)，在支持自定义技能的账户中上传并启用，保留 ZIP 目录结构 |
| [Kimi](https://www.kimi.com/features/skills) · `kimi` | 将 [Kimi 技能目录地址](https://github.com/HappyLeoYang/FengChaoSkills/tree/v0.5.0/adapters/kimi) 发给 Kimi，请它安装该技能。Kimi Work 桌面端也能直接上传 [Kimi ZIP](https://github.com/HappyLeoYang/FengChaoSkills/releases/download/v0.5.0/fengchao-kimi-v0.5.0.zip) |

导入包仅包含 `fengchao-business-memory/SKILL.md`。导入不会授权访问本机、同步资料或在用户账户中自动更新。没有下载条件时，使用独立技能目录中的脚本执行 `export-client claude --out claude.zip` 或 `export-client kimi --out kimi.zip`。也可将文件名改为 `.md`。导出只创建新文件，不覆盖同名文件。

例如，向客户端提供已脱敏的 `fengwang --query "外稿发布"` 结果和其中引用的相关片段，然后提问“现在外稿要谁复核？标出依据和仍需确认的例外。”缺少原项目写入权限时，客户端将变更整理为待写回草稿。交回有权限的 Agent，在原项目核实后再登记。只需查询时无需写入任何内容。

## 如何核对接入

OpenCode 会从[项目技能目录](https://opencode.ai/docs/skills/)发现技能。在本次 OpenCode 2.5.1 的独立进程测试中，初始化期间第一次查询的列表为空，就绪后可从 `.opencode/skills/fengchao-business-memory/SKILL.md` 读到新版入口。遇到空列表时先在同一工作区等初始化完成后再查，并核对项目路径和技能权限。

在有进度的同一份项目目录中开启新会话，问“上次做到哪了”。应能找回目标、已核实的结果、仍生效的限制与下一步。仅询问不会写入。只读工具可看 `progress.md`、`progress-log/OPEN.md` 及 `handoff.md`。Claude Code 的会话开始钩子会提醒接手，其他入口通过项目指令与技能流程引导。能否主动记录取决于工具是否加载和遵循指令，以及是否有权写回原项目。详见[接手与进度](../skills/fengchao-business-memory/references/progress.md)。

`uvx fengchao-skills agents` 只读显示每个入口和实际路径，脚本调用可加 `--format json`。如果工具已在运行，请刷新技能列表或重新打开项目。涉及项目授权时，先核对目录和内容。

| 状态 | 含义 |
|---|---|
| `configured` | 项目中的技能、指令或命令符合当前模板。客户端是否加载、钩子是否执行和外部工具权限需在对应工具中核实 |
| `review` | 入口缺失、被修改或路径异常。按列出的路径检查，自定义内容应先核对再合并 |
| `manual_import` | 在相应客户端导入或更新，蜂巢不会访问账户 |
| `not_selected` / `disabled` | 项目未选该入口或已停用。外部客户端的技能由用户在客户端管理 |

升级会在共享入口就绪后清理原来由蜂巢生成的 `.codex/skills/fengchao-business-memory/SKILL.md`。手改文件会保留。自定义 `opencode.json` 或 `opencode.jsonc` 也会保留，请按提示核对 `instructions`。停用、启用和默认卸载分别使用 `disable`、`enable`、`uninstall`，均保留记忆。恢复旧版前请参见[升级和回退](existing-projects.md)。
