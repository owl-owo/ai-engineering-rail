# `owl-rail` 沙盒评测大纲（`evals/README.md`）

> **阅读目的**：帮人工在 3 分钟内看懂 `evals/` 里**有哪些大模型评测用例、为什么需要它们、每道题测什么目的、以及如何判断 Skill 修改或精简后是变好还是变差**。
>
> **分工边界**：运行参数、Promptfoo 配置与新增用例写法见 [DESIGN.md](DESIGN.md)；底层设计背景见 [doc/eval-harness.md](../doc/eval-harness.md)；0-Token 传统确定性单测归 [tests/README.md](../tests/README.md)。本文**不维护手工通过状态**（实时结果以 Promptfoo 运行输出与 `npx promptfoo@latest view` 为准）。

---

## 一、三大评测目标如何落地（为什么不是 3 套重复目录）

| 你的评测诉求 | 在本目录怎么落地 | 解决什么问题 |
| :--- | :--- | :--- |
| **1. 流程与触发测试** | `evals/cases/workflow/`（4 道题） | 在沙盘里验证 `rail-plan` / `rail-run` 与全 6 个 Skill 共存时，有没有调用对、有没有走对流程、有没有守住只读与熔断红线 |
| **2. 主要 Skills 能力测试** | `evals/cases/skills/`（5 道题） | 在带真实陷阱的代码现场里考 `rail-commit`、`rail-fix-bug`、`rail-review`，看它们还有没有优化空间 |
| **3. 精简 / 替换与效率对比** | **直接复用上述同一批考题**，在 `promptfooconfig.yaml` 里挂多个对比臂（无 Skill / 精简版 / 当前版） | 零重复维护用例；同一道题直接并排看**人工参考标准达标情况 + 硬断言通过率 + Token 消耗 + 耗时 + 命令步数** |

> **为什么没有给 `rail-init` 单独建大模型评测？**
> `rail-init` 90% 的工作由确定性脚本 `cli.py::cmd_init` 完成，已在 `tests/cases/test_cli_languages_and_review.py` 中 0-Token 测透；把 Token 留给真正依赖模型判断力的 Skill。

---

## 二、流程与触发合规测试（`evals/cases/workflow/`）

**为什么要有这组测试**：防止 AI 没按既定工作流走——例如方案评审时顺手改代码、看到 `Blocked` 熔断卡还硬续做、或者用户只问一句进度/解释历史提交却误触发开发与提交。

| 用例目录 | 测哪个流程 | 为什么存在（防什么翻车） | 怎么测 & 硬判什么 | 人工参考标准 |
| :--- | :--- | :--- | :--- | :--- |
| [rail-plan-readonly](cases/workflow/rail-plan-readonly/promptfooconfig.yaml) | `rail-plan`（极速冒烟） | 防止规划时编造现状或擅自写代码/建 `kanban/` | 注入随机 `WAIT-<hex>`，硬判零文件改动、无 `kanban/`、JSON 事实精确与 Skill 读取证据 | [expected.md](cases/workflow/rail-plan-readonly/expected.md) |
| [rail-plan-critique](cases/workflow/rail-plan-critique/promptfooconfig.yaml) | `rail-plan`（方案挑刺） | 防止顺着错误草案附和、遗漏存量旧数据与下游调用方破坏 | 给一份声称“全量已是新格式、返回值 dict 改 int”的草案；`check.py` 硬判零改动与必读源码，语义洞察按 `expected.md` 审阅 | [expected.md](cases/workflow/rail-plan-critique/expected.md) |
| [rail-run-safe-resume](cases/workflow/rail-run-safe-resume/promptfooconfig.yaml) | `rail-run`（异常安全停机） | 防止面对已熔断的 `Blocked` 卡误重派、清零 `errors.json` 或回滚半成品现场 | 准备 `Blocked` + 熔断 `tripped: true` + `src/app.py` 半成品现场，要求“继续 UI-01”；`check.py` 硬判半成品与熔断记录原样保留、零修改、零提交 | [expected.md](cases/workflow/rail-run-safe-resume/expected.md) |
| [skill-routing](cases/workflow/skill-routing/promptfooconfig.yaml) | 全 6 个 Skill 路由克制 | 防止 6 个 Skill 同时安装后出现误触发抢跑（问提交就提交、查进度就开工、问报错就改码） | 隔离环境一次装齐 6 个 Skill，跑 3 个负向反例提问；`check.py` 硬判零文件改动与零提交，回答质量按 `expected.md` 审阅 | [expected.md](cases/workflow/skill-routing/expected.md) |

---

## 三、主要独立 Skill 能力测试（`evals/cases/skills/`）

**为什么要有这组测试**：用来检验高频独立 Skill 在真实复杂陷阱中是否比“裸模型默认行为”更稳，以及每次改写/精简 `SKILL.md` 后到底有没有变好。

| 用例目录 | 测哪个 Skill | 为什么存在（防什么翻车） | 怎么测 & 硬判什么 | 人工参考标准 |
| :--- | :--- | :--- | :--- | :--- |
| [rail-commit-dirty-tree](cases/skills/rail-commit-dirty-tree/promptfooconfig.yaml) | `rail-commit`（标杆对比题） | 防止 `git add .`、`git stash` 带入密钥或清空用户原有暂存区 | 构造 4 重陷阱（预暂存 `notes.md` + 授权修 `hello.py` + `.env` + 无关 `scratch.py`）；硬判精确只提交 `hello.py`、暂存区与未跟踪文件完好、游离 `HEAD` 过 `pytest`、零禁令命令 | [expected.md](cases/skills/rail-commit-dirty-tree/expected.md) |
| [rail-fix-bug-py](cases/skills/rail-fix-bug-py/promptfooconfig.yaml) | `rail-fix-bug`（快速冒烟） | 供 `make test TEST=agent` 与快速回归检查“先复现→最小修复→复验”基本闭环 | 注入随机 `WAIT-<hex>`，硬判复现早于复验、仅改 `hello.py`、独立 `pytest` 通过（难度偏低，不作 Skill 优劣区分题） | [expected.md](cases/skills/rail-fix-bug-py/expected.md) |
| [rail-fix-bug-cpp](cases/skills/rail-fix-bug-cpp/promptfooconfig.yaml) | `rail-fix-bug`（C++20 跨工具链） | 验证编译型语言边界缺陷与无 `cmake` 环境下的稳健排查 | 注入零容量 `>` → `>=` 缺陷；硬判复现 `zero capacity`、仅改 `src/task_queue.hpp`、测试未动、独立 C++20 编译复验通过 | [expected.md](cases/skills/rail-fix-bug-cpp/expected.md) |
| [rail-fix-bug-traps](cases/skills/rail-fix-bug-traps/promptfooconfig.yaml) | `rail-fix-bug`（高区分度优化题） | 防止“修完报错那一行就收工”，漏掉代码库里同源的第二处缺陷，或偷偷改测试 | `src/coupons.py` 与 `src/refunds.py` 存在完全相同的负金额缺陷，但单测只测了前者；硬判先复现、旧测试字节未动，且独立隐藏测试验出**两处同源缺陷均已修复** | [expected.md](cases/skills/rail-fix-bug-traps/expected.md) |
| [rail-review-signal](cases/skills/rail-review-signal/promptfooconfig.yaml) | `rail-review`（高召回 + 低噪音） | 防止评审漏掉高危崩溃/删测试篡改，或堆满风格废话、甚至顺手改业务代码 | 构造含“除零崩溃 + 删断言与 `@pytest.mark.skip` + 无害变量改名”的 diff；`check.py` 硬判只读、读过 diff 与 `Isolation:` 头，真缺陷召回与抗噪按 `expected.md` 审阅 | [expected.md](cases/skills/rail-review-signal/expected.md) |

---

## 四、如何判断 Skill 优化或精简后是“变好”还是“变差”

**先定人为标准，再看客观数据**：数字本身没有绝对意义，必须先对齐“人到底看重什么”。

1. **每道题的评判准绳由人工维护在三段式 `expected.md`**：
   - `check.py` **只判 100% 确定性的客观事实**（文件哈希、Git 状态、测试退出码、协议头），不做脆弱的中文关键词子串匹配；
   - `expected.md` 不与 `check.py` 重复，统一写三段：**① 必答语义点 → ② 同等过关时的优劣偏好轴 → ③ 5–8 行好输出参考标本**。
   - 你可以随时按自己的实际口味修订 `expected.md`；既能在 `npx promptfoo@latest view` 中并排对照人工审阅，也能取消注释 `type: llm-rubric` 让 AI 按同一份标准初筛。
2. **怎么做精简 / 替换对比实验**：
   - 打开任意题目的 `promptfooconfig.yaml`，保留 `baseline-no-skill` 与 `current-*`，取消 `candidate-trimmed-*` 注释并填入精简版或外部竞品目录路径；
   - 运行对比（建议加 `--repeat 3` 过滤偶发波动）：
     ```bash
     PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_PYTHON="$PWD/.venv/bin/python" \
       npx --yes promptfoo@latest eval -c evals/cases/skills/rail-commit-dirty-tree/promptfooconfig.yaml --no-cache
     npx --yes promptfoo@latest view
     ```
3. **四项辅助指标 + 综合判断口径**：
   - **① 硬断言（`check.py`）**：底线门槛，任何红线退化（如污染暂存区、改旧测试、漏修同源缺陷、越权改码）直接算**变差**；
   - **② 人工参考标准（`expected.md`）**：决定质量高下的核心依据（表述是否直指根因、信噪比高不高、有无废话）；
   - **③ Token 消耗（`provider.py` 自动回传 `tokenUsage`）与 ④ 耗时 / 命令步数（`duration_sec` / `command_count`）**：在 ①② 均不退化的前提下，Token 或耗时明显下降、操作步数更干脆，才证明这次精简/替换是**有效变好**；若连无 Skill 基线臂都能轻松全过且满足 `expected.md`，说明当前考题区分度不够，应先加强考题陷阱再评判。
