# owl-rail Skill 编写规则（中文译本）

> 本文为 [skills/RULES.md](../../skills/RULES.md) 的人类阅读中文译本，实际喂给 `skill-creator` 与维护变更时以英文原文为准。

> **用法**：在 `owl-rail` 中创建或重构 Skill 时，将**英文原版 `skills/RULES.md` + 人工评审通过的 3 块需求单**一起交给官方 `skill-creator`。不要把面向人类阅读的 [`skills/README.md`](../../skills/README.md) 全文塞进生成器。

---

## 1. 五条核心质量红线（优先级高于上游默认）

当以下条款与上游 `skill-creator` 的默认习惯冲突时，**以本清单为准**：

1. **纯英文触发路由且不剧透步骤**：`description` 使用**纯英文**写清（a）1 句问题域目标、（b）自然触发场景与症状、（c）明确负向边界（`Do not use for...`），**严禁概括内部执行步骤**，防止模型看完摘要直接跳过正文。
2. **60 秒可扫读，拒绝法条墙**：列表控制在 1–2 句短句；命令放 fenced 代码块；多分支判断用紧凑表格；**禁止超过 150 字符的密排单行长段**。
3. **五层下沉与运行期体积控制**：确定性校验与报错提示下沉到 `scripts/`；低频异常分支外移到 `./references/*.md` 并标明读取条件；`SKILL.md` 目标控制在 **60–140 行 / 3.5–7.5 KB**（不靠灌水撑结构）。
4. **边界与止损显式化**：必须写清何时为只读/不适用、何时走轻量直达、何时触发止损并交回人工或调用方。
5. **红线用禁令，判断讲 Why**：不可逆安全红线保留 2–3 条简短祈使禁令（能用脚本/hook 拦的优先下沉）；工程判断讲清原则与原因，避免满篇 `ALWAYS / NEVER`。

---

## 2. `owl-rail` 项目专属硬约束（CI 强校验）

1. **三端最小交集（Antigravity / Claude Code / Codex CLI）**：
   - 遵循 `agentskills.io` 目录规范（`SKILL.md` + 可选 `scripts/`、`references/`、`assets/`）；
   - Frontmatter 仅使用标准 YAML `name` 与 `description`，不引入单宿主专有字段（如 `allowed-tools`、`hooks` 或宏模板）；
   - 运行时脚本仅用 **Python 3 标准库**（零第三方依赖）且须通过 `mypy --strict`。
2. **插件清单与链接校验**（见 [`scripts/checks/check_plugin.py`](../../scripts/checks/check_plugin.py)）：
   - `name` 须为小写连字符且与 7 个注册入口精确一致：`rail-plan`、`rail-run`、`rail-init`、`rail-fix-bug`、`rail-review`、`rail-commit`、`rail-prune`；
   - Skill 内每条 `./` 相对链接必须指向真实存在的文件；
   - 必需工作流参考文件（`skills/plan/references/handoff-artifacts.md` 与 `skills/run/references/{delegate,red-green,milestone}.md`）必须存在且非空；
   - 全局规则 [`rules/AGENTS.md`](../../rules/AGENTS.md) 严控 `≤ 40 行` 且 `≤ 24 KB`，单 Skill 细节不得上浮。
3. **独立工具解耦红线**（见 [`tests/cases/test_m4_delivery.py`](../../tests/cases/test_m4_delivery.py)）：
   - 4 个独立工具（`fix-bug`、`commit`、`review`、`prune`）的 `SKILL.md` **严禁出现**以下内部耦合词：
     `kanban/`、`BOARD.md`、`owl-rail`、`rail-plan`、`rail-run`、`任务卡`、`看板`、`原卡`、`按卡`、`卡号`、`CARD_ID`、`workflow/failure_limit`。
   - 描述下游交接时使用通用工程术语（如“上游调用方”“独立代码审查”），不耦合内部工作流机制。
4. **语种分离与安全锁**：
   - 运行时 `skills/<name>/`（`description`、正文与 `references/`）统一使用**纯英文**，并在正文要求按用户提问语种回复（`Always reply in the user's language`）；
   - 人类阅读用中文入口与译本统一放在 `doc/skills/<name>/`（如 `README.md`、`guide-zh.md`），**严禁命名为 `SKILL.md`**，且 `skills/` 运行时文件**严禁链接到 `doc/skills/`**；维护时先改英文权威源再同步中文译本；
   - 禁止删弱旧测试断言或注入 `skip` / `only` / `xfail`；禁止将 `[SAFETY-LOCK]` 规则列为删减或消融候选。

---

## 3. 多步骤工程 SOP 默认参考骨架（默认起点，非死律）

面向 `fix-bug`、`review`、`commit`、`init`、`prune` 等多步骤工程 SOP，默认参考以下 6 段结构；若目标 Skill 更适合极简形态（如路由入口 `rail-run`），允许说明理由后偏离，严禁为了凑章节写空话：

- `Scope & Triage`（适用与分档）
- `Core Guardrails`（核心红线）
- `Workflow`（执行流程）
- `Delivery Format`（交付格式）
- `Stop-Loss & Handoff`（止损与衔接）
- `Resources`（资源导航，仅存在子文件时保留）

具体英文模板见英文原文 [skills/RULES.md](../../skills/RULES.md#3-default-skeleton-for-multi-step-engineering-sops-default-not-law)。

---

## 4. 调用 `skill-creator` 前的 3 块需求单（先人工评审再生成）

每次新建或重构单个 Skill 前，先确认 1 页需求单再连同 `skills/RULES.md` 交给 `skill-creator`：

1. **目标与正反场景**：解决的核心工程问题、3–5 个中英自然正例、2–3 个高迷惑反例、期望交付物；
2. **Must-Keep 硬约束**：从旧 `SKILL.md`、脚本和测试中摘出绝不能洗丢的红线、接口与退出码约定；
3. **Cut / Demote 清单**：直接删掉的冗余、下沉到 `./references/*.md` 的低频分支、下沉到脚本报错的确定性检查。

---

## 5. 生成后 3 项硬验收门禁

1. **自动化门禁与防漏检**：运行 `bash scripts/checks/check_all.sh`，确认 `check_plugin.py`、解耦测试与全部 Must-Keep 不变量零退化。
2. **瘦身与下沉核查（Diet Pass）**：确认无 >150 字符密排长段、无步骤剧透型 `description`、运行时 `skills/<name>/` 零中文残留与零禁用耦合词，且体量无无益膨胀。
3. **触发与行为评测（Eval Pass）**：跑 20 题中英用户提问的正反触发评测验证纯英文 `description` 的跨语种命中率，再跑 2–3 个真实任务新旧对照（参考 [`doc/evaluation.md`](../evaluation.md) 与 [`rail-prune`](../../skills/prune/SKILL.md)），确认行为无退化、Token 合理后定稿。
