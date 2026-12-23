# 按事件选择维护方式

| 事件 | 操作和边界 |
|---|---|
| 只读了解、追溯、评估 | `fengwang`，按需读取少量来源，不改记忆 |
| 开工、阻塞、决定变化、暂停、验收 | [工作进度](progress.md) 保存必要停点和限制，同一事项连续更新。切换 Agent 前确认最新结果已保存 |
| 最终方案 | `plan` 保存可追溯提案。仅批准不代表已经实施 |
| 长期术语、拒绝、约束 | `conversation` 保存摘要。`--unverified` 存线索，`--rejected` 存明确否决 |
| 用户确认登记的事实 | 读 [萃取清单第五节](extraction-quality.md)，核实名称、值、范围、来源与授权后执行 `conversation --confirmed-fact` |
| 用户明确跟进的项目主题 | [共享热点](attention.md) 记录一次关注，待办只写已确认的下一步 |
| 真实成果 | `maintain` 写交付历史。发布回执、定稿页、验收清单、试验结果均可作证据 |

## 交付流程

1. 收集实际成果、用户动因、验证结果。开发项目补齐涉及文件。依据不足时写明未验证原因。
2. 执行 [五问自检](extraction-quality.md)。普通成果、小修和纯技术调整默认 lite，只写变更日志及索引。需要保留单独的任务证据时加 `--with-task-record`。
3. 业务规则变更走 full。先看目标领域现行段，再决定 added、modified 或 removed。每个稳定键各调用一次。用 `--scenario` 说明可观察场景，重复 `--impact-check` 列直接检查项。用 `--from-plan`、`--from-conversation` 关联源记录。
4. 成功后用 `check` 验证。存在 Git 交付时核对涉及的文件状态。只有全部承诺都真正完成，才能用 `plan-status ... --status implemented --link ...` 标记已实施。
5. 对用户说明实际维护了哪些资料、结果和未核实项。保留业务摘要，禁止原始对话、隐私和凭据入库。
