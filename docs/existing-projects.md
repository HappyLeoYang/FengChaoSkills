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
uvx fengchao-skills@0.4.0 upgrade
FC=.fengchao/skill/scripts/fengchao.py
python3 "$FC" --version
python3 "$FC" check
python3 "$FC" doctor
```

确认版本输出为 `fengchao 0.4.0`。`doctor` 可能提示旧索引或历史证据缺口。需要时执行 `python3 "$FC" compact --reindex` 查看索引修复预览。

### 通过独立技能目录升级

[下载 v0.4.0 独立压缩包](https://github.com/HappyLeoYang/FengChaoSkills/releases/download/v0.4.0/fengchao-business-memory-v0.4.0.zip)并解压。以下 `CLI` 指向刚解压的新版脚本。

```bash
CLI="/path/to/fengchao-business-memory/scripts/fengchao.py"
python3 "$CLI" status
python3 "$CLI" fengwang --query "具体业务名"
python3 "$CLI" upgrade
python3 "$CLI" check
python3 "$CLI" doctor
python3 "$CLI" compact --reindex --format json
```

`upgrade` 仅更新工具与宿主接入。旧 `FENGWANG.md` 也会保留。新 Agent 以新版 Skill 工作流为准。对 v0.1 六目录布局，先核对手工来源与自定义路径，备份后按需运行 `migrate`。迁移与升级是两项独立操作。

## 核对后修复索引

`compact --reindex` 只预览。确认文件范围与原始校验值，再执行 `compact --reindex --apply`。妥善保留返回的备份编号，重复预览应显示零变更。`--restore 编号` 预览回退，确认后再加 `--apply`。有后续人工编辑会停止，先比较差异。新旧工具切换时只还原备份的工具和宿主文件。旧版能读 Markdown，但不会维护新版扩展字段，不宜用它继续写入新格式。

旧记录的证据缺口需要核实后另记来源。重建索引不会推断、补写或改造旧任务。未保存过的旧值、业务批准人和部分生效日可能无法恢复。
