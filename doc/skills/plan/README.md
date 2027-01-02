# rail-plan · 代码核实驱动的需求规划与交接

在写任何业务代码之前，`rail-plan` 约束 Agent 先查实仓库现状与调用链、用 4 项证伪与 5 项盲区扫描排雷、每次 1 问澄清关键业务取舍、用反例检验方案与用例、按垂直切片（或 Expand–Contract）拆卡，并在用户明确授权时落盘且通过 `check_plan.py` 校验 `kanban/{PLAN,TEST,BOARD}.md`。它既可显式 `/rail-plan` 独立调用，也兼容在宿主原生 Plan 模式下使用，**绝不越权改业务代码或派发开发**。

## 怎样使用

在普通会话或原生 Plan 模式下调用 `rail-plan`。例如：

> 使用 `rail-plan` 规划订单导出取消按钮与超时提示：先查代码澄清边界，给出方案、反例用例和拆卡草案，先不保存也不开工。

> 确认方案没问题，请使用 `rail-plan` 先只保存到 `kanban/PLAN.md`、`TEST.md` 和 `BOARD.md`，跑完 `check_plan.py` 就停，先不开工。

> 用 `rail-plan` 审阅这份现成的重构方案草案，对照当前仓库源码检查遗漏的存量数据、并发和调用方风险。

已有批准计划准备开工或跨会话续做（`rail-run`）、查看看板进度、代码 diff 审查（`rail-review`）、修 Bug（`rail-fix-bug`）、原子提交（`rail-commit`）、项目接入（`rail-init`）或规则剪枝（`rail-prune`），不使用本 Skill。

## 阅读目录

| 中文译本 | 说明 |
| :--- | :--- |
| [主流程与红线（中文译本）](guide-zh.md) | 对应 `SKILL.md`：四档复杂度分流、四层授权边界、先查后问与盲区扫描、反例用例、交付模板 |
| [交接文档格式与拆卡规范（中文译本）](handoff-artifacts-zh.md) | 对应 `references/handoff-artifacts.md`：`check_plan.py` / `read_board.py` 硬解析锚点与模板、垂直切片与 Expand–Contract 拆卡、安全保存校验 |

维护时以英文运行时文件 [skills/plan/SKILL.md](../../../skills/plan/SKILL.md) 及 [handoff-artifacts.md](../../../skills/plan/references/handoff-artifacts.md) 为唯一权威源，改动后同步更新本目录译本。插件安装只分发 `skills/plan/`，本目录不进入运行期上下文。
