# 本仓库 dogfooding 环境入库：hooks 指向源码路径，运行时产物不入库

- **变更时间**：2026-10-18 18:52
- **领域**：general
- **变更类型**：chore
- **关联任务记录**：无（lite 交付，未生成 task-record）

## 变更概述

Claude Code hooks 与 CLAUDE.md marker 提交入库并改为指向 skills/ 源码路径（clone 即可用、实时验证最新代码）；.fengchao/skill 等 init 生成的运行时副本加入 .gitignore 不入库

## 业务变化

本次没有稳定业务规则变化。

## 实现说明

.claude/settings.json 两个 hook 命令与 CLAUDE.md marker 的脚本路径由 .fengchao/skill/ 改为 skills/fengchao-business-memory/；.gitignore 新增三条运行时产物排除；CLAUDE.md Dogfooding 节注明勿在本仓库跑全量 init/upgrade

## 涉及文件

- .claude/settings.json
- CLAUDE.md
- .gitignore
- .fengchao/config.yaml

## 验证

- 未记录
