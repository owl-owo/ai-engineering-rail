# rail-run · 获批任务卡执行、安全恢复与里程碑验收

当 `kanban/{PLAN,TEST,BOARD}.md` 已获开发授权且通过 `check_plan.py` 校验时，`rail-run` 组织主 Agent 按卡执行、跨会话安全恢复、隔离单卡上下文、以 `failure_limit.py` 强制 3/8 熔断、剥离看板上下文调用独立工具（`rail-fix-bug`、`rail-review`、`rail-commit`），并在里程碑结束时输出可追溯的验收交付报告。

## 怎样使用

在业务项目根目录的新会话中调用 `rail-run` 开工或续做已批准的任务卡。例如：

> 方案已保存并获批开工，使用 `rail-run` 按 `kanban/BOARD.md` 校验并启动第一批任务卡 `UI-01`。

> 新会话中继续昨天批准的 `UI-02` 任务卡：先用 `rail-run` 核对原卡状态、执行回执与 `kanban/errors.json`，满足条件再接续。

> 本轮所有任务卡已完成，按 `rail-run` 的里程碑模板汇总目标达成情况、验收证据与遗留风险。

新需求规划、审阅方案或保存规划草案请用 [rail-plan](../plan/README.md)；普通问答、查看进度或仅发现看板不会启动开发。

## 阅读目录

| 中文译本 | 说明 |
| :--- | :--- |
| [主流程与红线（中文译本）](guide-zh.md) | 对应 `SKILL.md`：四态分流、选卡与跨会话恢复、并发检查、干净上下文交接、熔断记账与验收重置 |
| [外部委派兼容说明（中文译本）](delegate-zh.md) | 对应 `references/delegate.md`：兼容保留接口；仅历史遗留 `executor: owl-delegate` 卡的接手与止损说明（新卡不外发） |
| [高风险独立红绿验证（中文译本）](red-green-zh.md) | 对应 `references/red-green.md`：Red 隔离出题 → Lock 冻结 → Green 独立实现 → Verify 交叉比对 |
| [里程碑交付与异常复盘（中文译本）](milestone-zh.md) | 对应 `references/milestone.md`：目标达成、逐卡证据表、失败指纹归并、成本与后续改进 |

维护时以英文运行时文件 [skills/run/SKILL.md](../../../skills/run/SKILL.md) 及 `skills/run/references/*.md` 为唯一权威源，改动后同步更新本目录译本。插件安装只分发 `skills/run/`，本目录不进入运行期上下文。
