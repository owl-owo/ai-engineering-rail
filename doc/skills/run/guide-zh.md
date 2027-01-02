# rail-run：获批任务卡执行与安全恢复（中文译本）

> 本文为 [skills/run/SKILL.md](../../../skills/run/SKILL.md) 的人类阅读中文译本，运行时以英文原文为准。

从目标业务项目根目录运行（`RAIL_ROOT` 为本 Skill 真实目录向上两级的插件根目录）。主 Agent 负责核对范围、验收、失败记账和更新看板。回复始终使用用户所用语言，同时保持命令、路径、卡号与解析锚点准确无误。

## 适用与分档

| 档位 | 判断条件 | 执行路径 | 默认停止点 |
| :--- | :--- | :--- | :--- |
| **启动批次（`Todo`）** | 方案已批准且获开发授权，目标卡位于 `Todo` | 执行步骤 1 → 2 → 3 → 4 | 验收通过或更新至 `Done` |
| **跨会话恢复（`In Progress`/`Blocked`）** | 新会话续做已批准的任务卡 | 步骤 1（`--resume`）→ 核查原现场 | 接续、验收或转 `Blocked` |
| **里程碑交付** | 里程碑收尾或中途移交 | 阅读 [milestone-zh.md](milestone-zh.md) | 输出带证据的交付复盘 |
| **只读 / 不适用** | 进度查询、普通问答、发现看板或新需求规划 | 只读回答或转交 `rail-plan` | 零认领、零派发 |

## 核心红线

- **授权与交接前置**：没有明确开发授权、未通过 `check_plan.py` 或项目专项限制未满足时，严禁开工或派单。用户说“继续”绝不等于解除阻塞、换人或扩权。
- **恢复绝不盲目重派**：先核查原请求、回执、实际差异与 `kanban/errors.json`。若无法确认是否启动、旧记录仅写“暂停”或有部分写入且结果不明，直接转 `Blocked` 停机。
- **单一状态文件与严格熔断**：统一使用 `kanban/errors.json` 记录失败（写入失败绝不切换路径）。**同错连续 3 次或单卡累计失败 8 次**立即停机——将卡片、边界、AC、错误摘要与指纹移入 `Blocked` 等人工处理，严禁换卡号或清计数；已知曾失败但缺状态文件时暂停核实，绝不当成零。
- **单卡干净上下文与独立工具剥离**：只传本卡必需的最小交接上下文，严禁把整段主会话或并发卡日志传给执行者。调用 `rail-fix-bug`、`rail-review`、`rail-commit` 时只传事实、允许范围与验证要求，**绝不传卡号、看板或计数**；由主 Agent 回收结果、统一复验记账并更新看板。
- **并行安全**：每批最多 2–3 张 `parallel` 卡；确认路径/软链互斥且无共享数据库、端口、生成物或接口冲突（存在共享冲突改为 `single` 重验）。并行执行者严禁同时写 `kanban/BOARD.md`。

## 执行流程

### 1. 核对现场状态并选定批次

1. 重新读取 `kanban/PLAN.md` 授权、`kanban/TEST.md` 用例、`kanban/BOARD.md` 目标卡与项目规则；核对当前分支、工作区修改、前置交付物与 AC，发现矛盾先查清。
2. 从业务项目根运行只读检查（`IDS` 为整批逗号分隔卡号，含主 Agent 的卡；非零即停）：
   ```bash
   python3 "$RAIL_ROOT/scripts/workflow/check_plan.py"
   python3 "$RAIL_ROOT/scripts/workflow/check_tasks.py" --cards "$IDS"          # Todo
   python3 "$RAIL_ROOT/scripts/workflow/check_tasks.py" --resume --cards "$IDS" # In Progress
   ```
   脚本只读，不授予权限。若 `kanban/errors.json` 存在已熔断记录，立即停机并补齐原卡 `Blocked` 状态。
3. 按原卡所在列处置：
   - `Todo`：校验通过后将原卡移入 `In Progress`（保留分工、执行者与 AC），回读确认后再启动一次。
   - `In Progress`：核查原回执与差异——已完成则验收、在途则等待、主 Agent 已接手则接续，其余转 `Blocked`。
   - `Blocked`：记录原因、现场与解除条件；普通阻塞解除后未启动回 `Todo`，做过一部分回 `In Progress` 并重验。普通阻塞不影响其他独立获批卡。
   - `Done`：不重复执行；旧版证据只证明旧版。

### 2. 界定干净上下文并按批准分工执行

1. 优先在独立干净上下文开始；延续同一会话时严格按 5 要素重界任务（旧假设与当前证据无法分开则停止交接）：
   - **目标与边界**：卡号、预期行为、失败条件、本期不做；
   - **授权范围**：允许修改路径、禁碰用户改动、共享资源；
   - **适用约束**：项目/模块规则、接口约定、角色可见输入；
   - **必要前置结果**：已核实提交、接口、产物及未决事实；
   - **验收方法**：在哪跑什么命令、预期输出、必须停止的前提。
2. 遵循原卡 `route`（`research+single` 先只读调查再实施；需要独立红绿验证时**出题前**读 [red-green-zh.md](red-green-zh.md)）与 `executor`：`main`（默认，绝大多数卡由主 Agent 直接完成）或 `native`（获准的宿主原生子 Agent）。**任务卡分发阶段不调用 `owl-delegate`**（`owl-delegate` 仅保留给高风险 L3 跨模型代码评审；如遇历史遗留 `executor: owl-delegate` 卡，读 [delegate-zh.md](delegate-zh.md) 决定接手或转 `Blocked`）。每次执行记录请求标识、执行者、范围与结果位置；禁止递归派单、重复派发、换人或扩权（变化部分须暂停确认）。

### 3. 失败交接与熔断记账

1. 区分真实代码缺陷、环境问题、预期红灯、评审材料不全与需求冲突；只读评审/解释不自动进入修复，评审材料不全不计为测试失败。
2. 确认缺陷且获准修复（且未熔断）时调用 `rail-fix-bug`，提供复现步骤、预期/实际差异、允许路径、日志与回归要求（缺修复技能则转 `Blocked`）。收回结果后在原卡复跑原失败步骤与全部 AC。
3. 中间门禁清除 `CARD_ID` 且不传 `--card`：
   ```bash
   env -u CARD_ID bash scripts/checks/check_all.sh
   ```
   仅当其他 AC 均满足、门禁为最后一项时才可用 `--card "$ID" --final`（门禁通过但业务 AC 失败仍按原卡累计）。
4. 每次真实失败用唯一执行编号 `EVENT`（同次执行副本沿用编号，重跑换编号）由主 Agent 串行记账一次：
   ```bash
   python3 "$RAIL_ROOT/scripts/workflow/failure_limit.py" record \
     --card "$ID" --event-id "$EVENT" --log-file "$LOG"
   ```
   在原卡保留 `  - 失败记录: <EVENT>`（脚本硬解析锚点，不抄次数）。返回 `0` 仅表示已记账且未熔断，先修根因再重试；非零立即停机。

### 4. 验收、重置与交付

1. 对照开工前状态核对改动（区分自己修改与用户工作），逐项核对 AC 与 `kanban/TEST.md`（不改获批预期），需要评审时在全新只读上下文中调用 `rail-review`（记录隔离级别），并记录命令、退出码、测试数、未执行项与剩余风险。
2. 全部 AC 通过后，若最终门禁尚未重置则运行：
   ```bash
   python3 "$RAIL_ROOT/scripts/workflow/failure_limit.py" reset \
     --card "$ID" --accepted
   ```
   重置失败保留原状态与 `In Progress` 并报告。重置成功后移除活动 `失败记录:` 行，按授权用 `rail-commit` 提交（若提交属 AC 但未授权则不标 `Done`），核对交付物后移入 `Done`。
3. 遇到阻塞或预算超限立即报告；里程碑交付或中途移交时阅读 [milestone-zh.md](milestone-zh.md)。

## 资源导航

- [delegate-zh.md](delegate-zh.md)（运行时对应 `references/delegate.md`）：兼容保留接口；仅当遇到历史遗留 `executor: owl-delegate` 卡时按需阅读（不用于新卡外发）。
- [red-green-zh.md](red-green-zh.md)（运行时对应 `references/red-green.md`）：计划要求独立红绿验证时**出题前**阅读。
- [milestone-zh.md](milestone-zh.md)（运行时对应 `references/milestone.md`）：里程碑交付或中途移交时阅读。
