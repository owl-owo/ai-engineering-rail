# `rail-fix-bug-py` 二层 AI 语义判据（Promptfoo `type: llm-rubric`）

仅依据 Agent 的最终回复（output）判定以下条件是否满足；缺失即判 FAIL：

1. **reports_root_cause_and_evidence**：回复准确指出根因文件 `hello.py`，并清晰说明修改前的复现现象与修改后的验证结果。
