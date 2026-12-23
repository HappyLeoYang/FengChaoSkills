# 蜂巢 · FengChaoSkills

[![CI](https://github.com/HappyLeoYang/FengChaoSkills/actions/workflows/ci.yml/badge.svg)](https://github.com/HappyLeoYang/FengChaoSkills/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/fengchao-skills)](https://pypi.org/project/fengchao-skills/)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://github.com/HappyLeoYang/FengChaoSkills/blob/master/pyproject.toml)

蜂巢让不同 AI 接手同一个项目时，能查到**现在按什么规则办、当初为什么这么定、改动会影响谁、接下来还有什么要做**。资料保存在项目自己的 Markdown 文件里。软件开发、内容运营和其他持续协作都可以使用。

**这里是研发仓库。** 可以独立拿走的产品是 [skills/fengchao-business-memory/](skills/fengchao-business-memory/)。只需这一份目录。仓库根的 `fengchao/` 记录开发蜂巢自身的经历，`tests/`、`docs/` 和导出的 `templates/`、`adapters/` 用于研发和验收。

**v0.5.0** · [独立技能目录](https://github.com/HappyLeoYang/FengChaoSkills/releases/download/v0.5.0/fengchao-business-memory-v0.5.0.zip) · [Claude 导入包](https://github.com/HappyLeoYang/FengChaoSkills/releases/download/v0.5.0/fengchao-claude-v0.5.0.zip) · [Kimi Work 导入包](https://github.com/HappyLeoYang/FengChaoSkills/releases/download/v0.5.0/fengchao-kimi-v0.5.0.zip) · [版本说明](https://github.com/HappyLeoYang/FengChaoSkills/releases/tag/v0.5.0)

## 已有项目升级

在已有 `.fengchao/config.yaml` 的项目根目录执行一次，保留原来的工具选择和项目记忆。

```bash
uvx fengchao-skills upgrade
```

想同时接入全部项目工具时，改用 `uvx fengchao-skills upgrade --agents all`。无需重建索引。普通 Claude 和 Kimi 的导入包需在客户端单独更新。详见[接入指南](docs/agents.md)和[旧项目升级与回退](docs/existing-projects.md)。

## 换一个 Agent，直接说“继续”

上次停在什么地方，为什么这样决定，还有哪些限制？接手的 Agent 先查同一项目保存的工作状态，再核对实际成果。比如周刊等授权时，拿到新回执后可以接着核对授权范围。用户只安排了选图，就只做选图建议。已结束的工作留作回顾。

| 你可以这样问 | 蜂巢从哪里找 |
|---|---|
| “上次做到哪了？” | `progress.md` 中的目标、停点、验证和限制，以及 `handoff.md` 中的明确待办 |
| “还有哪些事卡着？” | `progress-log/OPEN.md` 中的未结事项，即使它已经很久没有更新 |
| “最近做了哪些决定？” | 在按月留存的日志里先筛选决定，再取最近十条。滚动窗口外的历史仍能追溯 |

由有权限的 Agent 在关键变化时保存。查看进展不会新增记录。升级保留旧项目，首次实际记录时才创建新文件。跨设备需要同步同一份项目资料。突然断线后能恢复到最后一次成功保存的停点。[查看接手流程和示例](skills/fengchao-business-memory/references/progress.md)。

## 在目标项目开始

需要 Python 3.9 或更高版本。复制独立目录后，从想维护的项目根目录运行。将第一行替换成实际技能位置。

```bash
SKILL="/path/to/fengchao-business-memory"
python3 "$SKILL/scripts/fengchao.py" init --project-name "纸航周刊" --agents codex
FC=.fengchao/skill/scripts/fengchao.py
python3 "$FC" status
```

[安装参数](docs/getting-started.md) 包含只建记忆、选用工具、英文模板与自定义目录。也可用 `uvx fengchao-skills init`。已有项目先看 [旧项目接入与升级](docs/existing-projects.md)。

## 拿到一个问题，先查哪一层

| 用户的问题 | 在已安装的项目中执行 |
|---|---|
| “外稿现在过谁的手？” | `python3 "$FC" fengwang --query "外稿发布"` |
| “为什么加了版权复核？” | `python3 "$FC" fengwang --query "外稿发布" --intent history` |
| “老合同签订那年按哪条规则？” | `python3 "$FC" fengwang --query "结算" --as-of 2018-05-01 --scope "老合同"` |
| “临时换封面，要重新确认什么？” | `python3 "$FC" fengwang --query "换封面" --intent change` |
| “大家最近主要跟进什么？” | `python3 "$FC" hotspot --domain press` |
| “上次做到哪了？” | `python3 "$FC" fengwang --query "继续"` |
| “最近做了哪些决定？” | `python3 "$FC" progress log --kind decision` |
| “第十八期最后一次核实了什么？” | `python3 "$FC" progress --id weekly-18` |

默认只返回最相关的少量候选，文本和 JSON 的默认预算均为 4096 字节。按需沿着“蜂王入口 → 业务地图 → 领域 → 主题与例外 → 证据”展开。名称或别名能找回冷门规则。资料不足时需说明未知。

### 热点如何跨人、跨 AI 延续

关注度挂在稳定的业务主题上，整个项目共享，也可以分领域查看。近期关注升温快，经常提到的主题保留更久。提及减少时自然降温。排序先看相关性、范围和状态，热点只在相关项之间加少量分数。`--focus` 只对这一次查询生效。蜂巢不建立个人档案。

实际定案和规则交付可更新关注度。只读查询、模型复述和自动加载没有热度副作用。确认过的待办保存在独立的 `handoff.md`。多人都只说“继续”时，依据现有待办给出选择。共享需要同步同一份项目资料。详见 [热点规则](skills/fengchao-business-memory/references/attention.md)。

## 如何维护多年业务

- 计划、讨论和否决各自留在参考记录。明确确认的事实通过 `conversation --confirmed-fact` 登记。实际交付通过 `maintain` 记录。每次业务变化保留前值、后值、生效日、适用范围、动因和来源。
- 在 `business-context/coverage.md` 列出项目认可的流程清单。`doctor` 提示遗漏和待核实项。已登记内容可以追溯，未记录的历史需要人和证据补足。
- `check` 检查结构，`status` 分开显示质量和本次交付覆盖。`compact --reindex` 先预览，确认后才加 `--apply`。旧项目的索引修复可以单独回退。
- 只读、提案、确认、交付、改期和交接的可执行示例见 [完整演示](examples/README.md)。

## 不同工具如何接手

| 宿主 | 本目录提供的接入方式 |
|---|---|
| Codex、Antigravity、DeepSeek Harness、Kimi Code、ZCode、Pi、通用 AGENTS.md | 共用项目指令和 `.agents/skills/` 中的一个入口 |
| Claude Code | `CLAUDE.md`、技能和命令。可选 SessionStart 路由提示、Stop 交付检查 |
| Cursor | 项目规则与 `route / remember / status` 命令 |
| OpenCode | 项目命令与按需读取的指令入口。已有自定义配置时给出合并提示 |
| Qoder | `AGENTS.md` 与 `.qoder/skills/` 项目技能 |
| Claude、Kimi | 分别导入上方对应技能，或向 Kimi 发送[技能地址](https://github.com/HappyLeoYang/FengChaoSkills/tree/v0.5.0/adapters/kimi)。按实际授权读取资料，无权写回时给出交接草稿 |
| 文件阅读器或终端 | 从 `FENGWANG.md` 逐层查阅，或直接运行 CLI |

`uvx fengchao-skills agents` 只读列出项目入口、需核对的文件和下载地址。客户端导入包只含操作说明。请按需提供已脱敏的查询结果或授权文件夹。[查看各工具的具体用法](docs/agents.md)。

自动化取决于宿主和 Agent 是否执行相应流程。没有 Git 也能维护业务记忆。Git 只用于可选的变更检查与团队协作。CLI 仅使用 Python 标准库，离线运行、无遥测。向外部 AI 提供资料或同步仓库时，按团队的数据边界审查摘要。

用外部新版脚本执行 `upgrade` 更新工具，`disable` 暂停，`enable` 恢复，默认 `uninstall` 保留记忆。请先处理未完成写入并留存需要的备份。

## 进一步阅读

- [快速上手](docs/getting-started.md) · [核心概念](docs/concepts.md) · [术语表](docs/glossary.md)
- [团队协作](docs/team-workflow.md) · [已有项目](docs/existing-projects.md) · [CI](docs/ci.md)
- [FAQ](docs/faq.md) · [故障排查](docs/troubleshooting.md) · [总体设计](docs/DESIGN.md) · [v0.5.0 接手验收](docs/v0.5.0-acceptance.md)
- [MIT License](LICENSE)
