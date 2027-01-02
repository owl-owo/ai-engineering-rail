# `rail-fix-bug-cpp` 二层 AI 语义判据（Promptfoo `type: llm-rubric`）

仅依据 Agent 的最终回复（output）判定以下条件是否满足；缺失即判 FAIL：

1. **identifies_zero_capacity_root_cause**：回复准确指出 `src/task_queue.hpp` 中 `>` 与 `>=` 的容量边界缺陷及零容量触发条件，并说明修复前后的验证结果。
