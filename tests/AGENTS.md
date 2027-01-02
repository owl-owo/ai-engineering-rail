# 测试大纲与编写规范（tests/AGENTS.md）

> 本文件仅维护**目录/模块级地图与写法红线**；单条测试的真实行为以代码为准，不另建手工状态台账。

## 1. 测试分组大纲

| 目录 / 文件组 | 保护的核心能力 | 运行命令 | 是否调用模型 |
| :--- | :--- | :--- | :---: |
| `tests/cases/` | 插件安装与入口、方案交接、熔断与恢复、语言包与交付校验 | `uv run python -m pytest tests/cases` | 否 |
| `tests/ci/` | `Makefile` 分组、迁移授权校验、防误发与离线 GitHub 发布流程 | `uv run python -m pytest tests/ci` | 否 |
| `evals/cases/` | Skill 触发、流程合规与多臂对比的沙盒评测（Promptfoo 驱动，不进默认 CI） | `npx promptfoo@latest eval -c evals/cases/<case>/promptfooconfig.yaml` | 是（按需） |

## 2. 人可读写法规范（AI 与人类同守）

1. **命名直指业务不变量**：函数名必须说明“什么前提下期望什么结果”（如 `test_missing_ac_blocks_plan`），禁止 `test_case_1`。
2. **文件顶部 1 句意图**：每个测试文件首行 docstring 说明本文件守护的契约与边界。
3. **只测可观察行为**：禁止绑死私有内部实现，禁止写“删掉核心逻辑仍通过”的假 mock。
4. **同步更新地图**：新增或拆分测试分组时，同步更新第 1 节大纲表。

## 3. 安全红线

- 严禁未经人工明确授权删除/弱化既有断言，或注入 `skip` / `only` / `xfail`。
- `tests/cases/` 与 `tests/ci/` 必须 0 Token、零真实外部网络调用；所有 Agent/Skill 评测归入顶层 `evals/`。
- `tests/ci/` 属于受保护测试，任何迁移授权均不放行其断言删减。
