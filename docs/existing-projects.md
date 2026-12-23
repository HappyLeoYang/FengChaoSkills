# 已有项目接入与升级

## 从维护了十年的老项目开始

先选一条高风险流程和一次真实任务。把当前项目负责人认可的流程写入 `business-context/coverage.md`。区分未梳理、待核实、冲突和已确认。覆盖清单决定统计范围。遗留项目里有些重要例外多年未动，不会自动出现在最近变更里。

1. 沿实际入口、角色、状态、关键动作、上下游和例外查证。运营项目可以从定稿、核准、发布、撤回和回执开始。
2. 只把用户确认且同意登记的事实写进 `conversation --confirmed-fact`。项目定位、流程、术语、文件路径可分别用 `positioning`、`workflow`、`term`、`file`。调查中发现的推测留在 `--unverified`。
3. 规则落地后用 `maintain`。登记适用范围、生效时间、依据、验证。老合同仍有效时给例外单独起稳定名称。纠正误记用 `--correction`，保留原始证据。
4. 用 `doctor` 看缺口。隔一段时间换一个 Agent 回答“当时如何处理、现在如何处理、哪些旧客户例外”。无法追溯的部分继续标明未知。

不必引入 Git 才能开始。使用普通文件同步时，连同目录结构和链接一起保留。不同设备上的修改不会自动合并。

## 从已有蜂巢升级

旧版资料可直接用 v0.4 CLI 查询。先备份工具、宿主配置和记忆目录。切到已有 `.fengchao/config.yaml` 的项目根目录，任选一种方式升级。

### 通过 PyPI 升级

```bash
uvx fengchao-skills upgrade
```

上面的命令保留已选工具。要在升级时接入所有工具，直接改用 `uvx fengchao-skills upgrade --agents all`，两条命令任选一条。只追加个别工具可将 `all` 换成 `kimi-code,pi` 等名称。普通 Claude 和 Kimi 需在对应客户端[单独导入](agents.md)。

在升级输出中查看目标版本。若需要指定版本，可直接用 `uvx fengchao-skills@0.5.0 upgrade`。升级完成即可继续使用。`check`、`doctor` 和 `compact --reindex` 是按需检查与维护操作。

### 通过独立技能目录升级

[下载 v0.5.0 独立压缩包](https://github.com/HappyLeoYang/FengChaoSkills/releases/download/v0.5.0/fengchao-business-memory-v0.5.0.zip)并解压。以下 `CLI` 指向刚解压的新版脚本。

```bash
CLI="/path/to/fengchao-business-memory/scripts/fengchao.py"
python3 "$CLI" upgrade
```

`upgrade` 仅更新工具与宿主接入。旧 `FENGWANG.md` 也会保留。新 Agent 以新版 Skill 工作流为准。对 v0.1 六目录布局，先核对手工来源与自定义路径，备份后按需运行 `migrate`。迁移与升级是两项独立操作。

## 继续旧项目的工作

升级不改业务记忆，也不从提交记录猜测进度。没有工作日志时，“继续”仍能找到已有明确待办、计划与交付背景。有新进展时按[接手流程](../skills/fengchao-business-memory/references/progress.md)保存首条真实记录。遇到同名的自有文件时先核对，保留原件。

## 升级后如何处理历史警告

`check` 仅出现以下警告时会返回成功，JSON 中的 `status` 为 `warn`。可以继续检索、登记新的交付和重建索引。`doctor` 会列出待核实项。原记录未改动时，警告会持续显示。

- `legacy_domain_mismatch` 表示无版本段的旧任务仍用原分类。若来源唯一、规则名和确认正文都与现行条目一致，蜂巢按现行领域检索。可对照任务文件和领域变更记录核实，不必更改旧任务的分类。
- `missing_optional_plan` 表示已保存任务的关联计划栏中缺少一份辅助文档。可核对归档、改名和提交历史。若找不到原件，保留原引用和缺口说明。新交付仍须提供真实存在的来源。

若同时出现 `error`，先按[排查指南](troubleshooting.md)核对来源、正文和版本。重建索引不会恢复缺失的原件，也不会决定冲突时采用哪一份规则。

## 核对后修复索引

`compact --reindex` 只预览。确认文件范围与原始校验值，再执行 `compact --reindex --apply`。妥善保留返回的备份编号，重复预览应显示零变更。`--restore 编号` 预览回退，确认后再加 `--apply`。有后续人工编辑会停止，先比较差异。新旧工具切换时只还原备份的工具和宿主文件。旧版能读 Markdown，但不会维护新版扩展字段，不宜用它继续写入新格式。

旧记录的证据缺口需要核实后另记来源。重建索引不会推断、补写或改造旧任务。未保存过的旧值、业务批准人和部分生效日可能无法恢复。
