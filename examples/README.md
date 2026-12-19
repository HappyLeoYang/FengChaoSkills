# 两个可复现的接手场景

从研发仓库根目录执行。两个示例都会创建独立临时项目并自动清理。所有业务、发布和验证内容均为演示数据。使用开源目录时把脚本路径换成独立目录下的 `scripts/fengchao.py` 即可。

## 审核规则从两级到三级

模拟交付与重审。先查今天几级，再追问当年的规则、修改原因和改动影响。脚本末尾演示同一文件再次修改后，旧日志不能抵扣第二次变更。

```bash
set -eu
CLI="$PWD/skills/fengchao-business-memory/scripts/fengchao.py"
(
  DEMO=$(mktemp -d)
  trap 'rm -rf "$DEMO"' EXIT
  cd "$DEMO"
  git init -q
  python3 "$CLI" init --memory-only --project-name "设计单示例"
  printf '主管\n经理\n' > 审核人.txt
  python3 "$CLI" maintain --title "两级审核" --domain design \
    --summary "避免单人漏批" --implementation "设置审核顺序" \
    --business-change "主管和经理依次审核" --rule-name "设计单审核" --change-kind added \
    --scenario "设计师提交" --effective 2015-01-01 --changed-file 审核人.txt \
    --evidence "审核人.txt" --validation "核对两级顺序"
  printf '总监\n' >> 审核人.txt
  python3 "$CLI" maintain --title "三级审核" --domain design \
    --summary "新增对外出图责任复核" --implementation "总监终审" \
    --business-change "主管、经理、总监依次审核" --rule-name "设计单审核" --change-kind modified \
    --scenario "设计师提交" --effective 2023-01-01 --changed-file 审核人.txt \
    --evidence "审核人.txt" --validation "核对三级顺序" \
    --impact-check "换图后检查旧图引用与重新签核" --impact-check "复核出图权限"
  python3 "$CLI" conversation --title "换图约束" --domain design \
    --summary "授权绑定单张图纸" --rejected "禁止沿用旧图签核"
  python3 "$CLI" fengwang --query "设计单现在几级审核"
  python3 "$CLI" fengwang --query "设计单审核" --as-of 2018-01-01
  python3 "$CLI" fengwang --query "设计单审核" --intent history
  python3 "$CLI" fengwang --query "换图" --intent change
  python3 "$CLI" check --strict
  printf '备注：值班表待核对\n' >> 审核人.txt
  python3 "$CLI" check --strict --warn
)
```

预期依次看到现行三级、当年两级、前版原因和换图依赖。最后一次检查提示 `uncovered_changes`，上一次交付日志只能证明记录时的内容。

## 没有 Git 的栏目如何接手

先提议、再明确确认档期，最后模拟实际发布。档期和发布结果各有证据。交接事项与共享热度分开维护。

```bash
set -eu
CLI="$PWD/skills/fengchao-business-memory/scripts/fengchao.py"
(
  DEMO=$(mktemp -d)
  trap 'rm -rf "$DEMO"' EXIT
  cd "$DEMO"
  python3 "$CLI" init --agents agents --project-name "纸航周刊"
  FC=.fengchao/skill/scripts/fengchao.py
  python3 "$FC" plan --title "栏目改期" --domain press --goal "避开赛事" --plan "改为周一"
  python3 "$FC" conversation --title "主编确认原档期" --domain press \
    --summary "核实旧档案" --confirmed-fact "首发档期=周五晚" --effective 2015-01-01
  python3 "$FC" conversation --title "主编确认改期" --domain press \
    --summary "避开赛事" --confirmed-fact "首发档期=周一早八点" --effective 2024-04-01
  python3 "$FC" hotspot --domain press --topic "首发档期" --next "核对平台发布回执"
  python3 "$FC" fengwang --query "继续"
  python3 "$FC" fengwang --query "首发档期" --as-of 2018-06-01
  python3 "$FC" fengwang --query "首发档期"
  python3 "$FC" maintain --title "本期发布" --domain press --summary "按新档期发出" \
    --implementation "平台已发布" --evidence "演示回执 A01" --validation "核对公开页时间"
  python3 "$FC" hotspot --domain press --topic "首发档期" --done --no-heat
  python3 "$FC" status
  python3 "$FC" check
)
```

预期待办显示核对回执，历史档期为周五，现行为周一。业务交付保留在变更日志里。没有 Git 时交付文件覆盖为 `unknown`，业务记忆仍可查证。
