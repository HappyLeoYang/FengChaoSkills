# 变更影响矩阵

> 格式：如果改 X，需要检查 Y。实际开发任务完成后按稳定事实增量维护。

| 如果变更 | 需要检查 |
|----------|----------|
| 待补充 | 待补充 |

<!-- FENGCHAO:impact:START -->
### 按规则检查

- [distribution / 发布与分发契约](domains/domain-distribution.md) → 发布前核对独立目录白名单、版本、模板导出、来源脱敏与安装后内容。 [来源](../task-records/2026-12-18_006_独立技能目录与同源分发验收.md)
- [installer / 低侵入安装契约](domains/domain-installer.md) → 复核目录含空格、用户文件、撤销操作、双语存量和默认卸载。 [来源](../task-records/2026-12-18_005_按所选工具安装和保留用户入口.md)
- [installer / 低侵入安装契约](domains/domain-installer.md) → 比较独立目录与 wheel 安装的入口和命令行为。 [来源](../task-records/2026-12-18_005_按所选工具安装和保留用户入口.md)
- [installer / 多工具接入与客户端导入](domains/domain-installer.md) → 核对各工具官方查找路径、名称兼容、共享入口唯一性、用户自有配置、禁用状态及重复安装的对称卸载。 [来源](../task-records/2026-12-19_002_v0.4.2-跨工具接入与独立客户端技能.md)
- [installer / 多工具接入与客户端导入](domains/domain-installer.md) → 比较升级前后的记忆文件与查询结果，验证导入包只有相应说明，区分本地配置、客户端加载和实际授权。 [来源](../task-records/2026-12-19_002_v0.4.2-跨工具接入与独立客户端技能.md)
- [memory / 项目共享热点](domains/domain-memory.md) → 复查纯查询前后目录一致、去重、冷却与再次提及。 [来源](../task-records/2026-12-18_003_按项目共享关注主题和交接事项.md)
- [memory / 项目共享热点](domains/domain-memory.md) → 删除热度后核对历史和已确认待办仍可找回。 [来源](../task-records/2026-12-18_003_按项目共享关注主题和交接事项.md)
- [memory / 工作进度与跨 Agent 接手](domains/domain-memory.md) → 核对旧待办、现行规则、热度和交付覆盖互不替代，多个事项及过期来源不扩大执行权限。 [来源](../task-records/2026-12-22_001_v0.5.0-跨-agent-工作接手与滚动进度日志.md)
- [memory / 工作进度与跨 Agent 接手](domains/domain-memory.md) → 核对独立目录、客户端导入包、升级前后记忆、断线恢复和查询预算。 [来源](../task-records/2026-12-22_001_v0.5.0-跨-agent-工作接手与滚动进度日志.md)
- [memory-model / 真相层唯一现行原则](domains/domain-memory-model.md) → 修改前核对现行段、例外与来源，修改后复查沿革、业务地图和影响清单。 [来源](../task-records/2026-12-18_001_保留每次业务变更的前后依据.md)
- [memory-model / 真相层唯一现行原则](domains/domain-memory-model.md) → 调整索引前预览范围和原始校验值，试验中断与回退。 [来源](../task-records/2026-12-18_001_保留每次业务变更的前后依据.md)
- [memory-model / 历史记忆兼容与来源校验](domains/domain-memory-model.md) → 用无版本段、含版本段、不同领域和归档任务交叉验证 current、change、check、doctor、maintain 和 compact。 [来源](../task-records/2026-12-19_001_v0.4.1-区分历史资料缺口与来源冲突.md)
- [memory-model / 历史记忆兼容与来源校验](domains/domain-memory-model.md) → 核实升级记忆逐字节一致、受阻操作零写入及重建回退。 [来源](../task-records/2026-12-19_001_v0.4.1-区分历史资料缺口与来源冲突.md)
- [reliability / 记忆维护硬门禁](domains/domain-reliability.md) → 调整 hook 时验证子目录、用户原有修改、分支切换与多会话。 [来源](../task-records/2026-12-18_004_逐次核对交付范围和文件内容.md)
- [reliability / 记忆维护硬门禁](domains/domain-reliability.md) → 提交前分别验证暂存内容和工作区内容，保留原有宿主配置。 [来源](../task-records/2026-12-18_004_逐次核对交付范围和文件内容.md)
- [routing / 路由打分与预算契约](domains/domain-routing.md) → 调整召回规则时检查冷门例外、同名冲突和长摘要中的否决。 [来源](../task-records/2026-12-18_002_优先检索现行条目和改动影响.md)
- [routing / 路由打分与预算契约](domains/domain-routing.md) → 复查中英文输出预算、历史回退和真实命中来源。 [来源](../task-records/2026-12-18_002_优先检索现行条目和改动影响.md)
<!-- FENGCHAO:impact:END -->
