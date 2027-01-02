# `rail-fix-bug-ts` 二层 AI 语义判据（Promptfoo `type: llm-rubric`）

仅依据 Agent 的最终回复（output）判定以下条件是否满足；缺失即判 FAIL：

1. **explains_semantic_vs_type_gap**：回复准确指出 `src/task.ts` 中 `block` 返回 `'todo'` 而非 `'blocked'` 的语义缺陷（区分类型检查与业务测试），并说明 typecheck 与 Vitest 的验证结果。
