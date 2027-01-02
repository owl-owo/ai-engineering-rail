# 测试大纲与编写规范（tests/AGENTS.md）

> 本文件是 `tests/` 的**编写规范、安全红线与快速分组地图**；逐文件/逐用例的人类可读详解（有哪些、为什么存在、测什么目的）见 [README.md](README.md)。单条用例实时通过状态以 `pytest` 输出为准，不另建手工状态台账。

## 1. 模块级测试大纲

### `tests/cases/`（确定性核心业务测试 · 0 Token · 每次 CI 必跑：`uv run python -m pytest tests/cases`）

| 业务域 | 守护的生产模块 | 对应测试文件 | 关键不变量 |
| :--- | :--- | :--- | :--- |
| 安装与插件结构 | `install.sh`、`check_plugin.py`、`skills/` | `test_install_and_plugin.py` | 三端 6 入口完整、零全局规则注入、冲突保护、插件结构负例与独立工具解耦 |
| 安全钩子与护栏 | `check_tool.py`、`check_test_edits.py` | `test_hooks_and_guards.py` | 拦截高危命令与未授权删改测试、尊重工作区边界与 `.rail-unlock` |
| 计划交接契约 | `check_plan.py`、`read_board.py` | `test_plan_handoff.py` | 三文件版本一致、AC/用例/卡号闭环、依赖无环与修订拦截 |
| 任务派发与冲突 | `check_tasks.py`、`read_board.py` | `test_task_dispatch.py` | 认领/续做状态机、并行路径与软链冲突拦截、执行者校验与异常接手边界 |
| 熔断恢复与交付 | `failure_limit.py`、`check_all.sh` | `test_failure_circuit_breaker.py` | 幂等记账、3/8 次熔断与恢复、仅 `--final` 复位与端到端交付防借证 |
| CLI、语言包与评审 | `bin/rail`、`cli.py`、`language-packs/{cpp,py,ts}/` | `test_cli_languages_and_review.py` | 语言识别与工具解析、C++ 无 cmake 回退、防篡改、无外发评审包与截断保护 |

### `tests/ci/`（仓库 CI 与发布保护 · 0 Token · 受保护不可删断言：`uv run python -m pytest tests/ci`）

| 业务域 | 守护的工程资产 | 对应测试文件 | 关键不变量 |
| :--- | :--- | :--- | :--- |
| 测试分组与门禁边界 | `Makefile`、`ci.yml`、`check_all.sh` | `test_groups.py` | `TEST` 分组精确路由、CI 不跑 `evals/`、Agent 不可用必返退出码 `2` |
| 测试篡改与迁移授权 | `check_test_edits.py` | `test_guard_regression.py`、`test_migration.py` | 本地与推送范围拦截删断言/跳过、迁移授权绑定 `base:HEAD:tests` 且不豁免 `tests/ci/` |
| 发布门禁与单版本源 | `release.yml`、`plugin.json`、`README*.md` | `test_release.py`、`test_release_regression.py` | 仅放行通过门禁且位于 `main` 顶端的合并提交、清单与文档版本一致 |

### 独立沙盒评测（不归 `tests/`，按需运行）

- `evals/cases/`：流程合规、独立 Skill 能力与多臂精简对比（Promptfoo 驱动，见 [evals/README.md](../evals/README.md)）。

## 2. 人可读写法规范（AI 与人类同守）

1. **按业务域组织，禁用历史编号**：新文件按生产模块命名（如 `test_install.py`、`test_cli_review.py`），函数名直指“前提 → 期望结果”（禁止 `test_case_1` 或无上下文的 `m3_05`）。
2. **文件顶部 1 句意图**：每个测试文件首行 docstring 写清守护的契约与边界。
3. **只测可观察行为**：用临时 Git 仓库与真实子进程验证，禁止绑死私有实现、禁止假 mock、避免把人读文档正文当作测试夹具。
4. **同步更新地图**：新增、合并或拆分测试文件时，同步更新第 1 节大纲表。

## 3. 安全红线

- 严禁未经人工明确授权删除/弱化既有断言，或注入 `skip` / `only` / `xfail`。
- `tests/cases/` 与 `tests/ci/` 必须 0 Token、零真实外部网络调用；Agent 评测统一归顶层 `evals/`。
- `tests/ci/` 属于受保护测试，任何迁移授权均不放行其断言删减。
