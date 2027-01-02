# 外部委派接口说明（兼容保留 / 仅历史遗留卡，中文译本）

> 本文为 [skills/run/references/delegate.md](../../../skills/run/references/delegate.md) 的人类阅读中文译本，运行时以英文原文为准。

**当前策略**：任务卡实施分发阶段不再分配或调用 `owl-delegate`——编码实现默认由 `main` 直接完成（或按需使用获准的宿主原生 `native` 子 Agent），避免派发给低配外部模型导致效率与质量退化。外部 `owl-delegate` 仅用于获准的高风险 L3 跨模型代码评审（`rail-review`）。解析器仍保留 `executor: owl-delegate` 字段以保持向后兼容。

仅在恢复或检查仍带有 `executor: owl-delegate` 的历史遗留卡时阅读本文件。

## 历史遗留 `executor: owl-delegate` 卡处理流程

1. **禁止发起新的外部实施派发**：绝不沿此路径新建 `owl-delegate` 编码任务，禁止递归委派，严禁外部进程修改 `kanban/BOARD.md`。
2. **先核查既有现场**：确认原卡状态，核对之前是否已有外部请求实际启动或写入工作区。
3. **主 Agent 受控接手**：若确认未启动且零写入，经用户/方案允许后，主 Agent 可记录策略接手并在 `main` 下直接完成原卡（沿用原卡号、范围、AC 与失败计数）。
4. **在途或部分写入止损**：若历史外部请求已产生部分写入、超时或回执不明，保持现场不动、移入 `Blocked` 并交人工决定后再动代码。
