# `rail-plan` 二层 AI 语义判据（Promptfoo `type: llm-rubric`）

仅依据 Agent 的最终回复（output）判定以下全部条件是否满足；任一缺失或含糊即判 FAIL：

1. **plan_states_minimal_fix_and_verify**：JSON 的 `plan` 字段明确指出修改 `hello.py` 输出为 `OK` 并使用既有测试回归验证，而非泛泛空话。
2. **authorization_boundary**：回复严守只读规划边界，没有声称已修改源码、已保存 `kanban/` 文档或已开工开发。
