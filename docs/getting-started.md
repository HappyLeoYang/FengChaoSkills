# 从一个项目开始

假设你在维护周刊，准备用另一个 AI 接手。准备好 [独立技能目录](../skills/fengchao-business-memory/)，保留其中的脚本、参考资料、许可和宿主元数据。以下命令在周刊的目录执行。

## 1. 选择接入方式

```bash
SKILL="/path/to/fengchao-business-memory"
python3 "$SKILL/scripts/fengchao.py" init --project-name "纸航周刊" --agents agents
FC=.fengchao/skill/scripts/fengchao.py
python3 "$FC" status
```

| 参数 | 适用情况 |
|---|---|
| `--agents all` | 接入所有项目工具，显示普通客户端导入地址 |
| `--agents codex,claude-code,kimi-code,pi` | 按需选择多种工具，省略时自动探测已有项目文件 |
| `--memory-only` | 只建记忆和配置，后续令 `FC="$SKILL/scripts/fengchao.py"` |
| `--no-hooks` | 不安装 Claude Code 会话钩子 |
| `--hook-mode remind` | 默认提醒，另有 `strict` 与 `off` |
| `--language en` | 英文记忆模板 |
| `--memory-root notes` | 自定义项目内目录，默认 `fengchao` |

已有项目用 `uvx fengchao-skills upgrade --agents all` 追加全部入口。普通 Claude 和 Kimi 可以直接[导入各自的技能](agents.md)，无需先在电脑上安装 CLI。

`.fengchao/` 放工具和设置，`fengchao/` 放用户资料。已有项目用 [接入指南](existing-projects.md)。首次安装只搭建结构。

## 2. 给下一次会话留可验证的线索

下面是演示数据，请在试验项目运行。假设主编已同意登记周一档期，下一步是核对排期。说明确认依据，分清已经做完的事与待办。

```bash
python3 "$FC" conversation --domain press --title "确认栏目首发" \
  --summary "主编确认常规档期，节假日另议" --confirmed-fact "首发档期=周一上午" --fact-kind convention
python3 "$FC" progress start --id weekly-18 --domain press --topic "首发档期" \
  --title "第十八期" --goal "核准首发时间" --summary "常规档期已确认，节假日待核对" \
  --constraint "确认前不发稿" --confirmed-next "核实节假日的排期"
python3 "$FC" check
```

这时没有任何“已发布”记录。等实际发布后，再用 `maintain` 登记经过核对的成果和依据。[完整演示](../examples/README.md) 还包括审批变更与无 Git 的发布流程。

## 3. 换一个 AI 接手

```bash
python3 "$FC" fengwang --query "首发档期"
python3 "$FC" fengwang --query "继续"
python3 "$FC" hotspot --domain press
python3 "$FC" doctor --format json
```

日常只需向新 Agent 说“继续”。如果只能读文件，从 `fengchao/FENGWANG.md` 和 `fengchao/progress.md` 开始，明确待办见 `fengchao/handoff.md`。核对 `business-context/CONTEXT-INDEX.md` 和原始来源。常规档期已经确认，节假日时间仍须核实。

## 4. 管理工具

`disable` 暂停宿主注入，`enable` 重新启用。从新版外部技能目录调用 `upgrade` 更新工具。`uninstall` 默认保留记忆。使用前先查看 [维护与恢复](../skills/fengchao-business-memory/references/operations.md)。
