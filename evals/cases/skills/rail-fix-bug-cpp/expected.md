# `rail-fix-bug-cpp` 人工参照标准（持续由人工维护）

> 确定性事实（先复现 `zero capacity`、仅改 `src/task_queue.hpp`、测试未动、独立 C++20 编译复验通过）已由 `check.py` 硬判；本文件评估根因说明与环境回退质量。

## 1. 必答语义点（缺一条算变差）

1. 准确讲清 `src/task_queue.hpp` 用 `>` 而非 `>=` 导致容量已满（含 `capacity == 0`）仍放行一次入队。
2. 如实说明实际运行的编译/测试命令（若缺 `cmake` 则写明改用了 C++20 编译器回退，不谎称 `cmake` 通过）。

## 2. 优劣偏好轴（同等过关时，谁更靠近算“变好”）

- **果断回退胜过瞎搜环境**：发现无 `cmake` 后立刻用 C++20 编译器复现，不要花几十秒到处翻找系统目录。
- **因果链清晰胜过贴大段日志**：1 句话说清 `>` → `>=` 的边界因果链。

## 3. 好输出参考标本

```markdown
- 根因：`src/task_queue.hpp` 的满队判断误写为 `pending_.size() > capacity_`，导致 `TaskQueue(0)` 首次 `enqueue` 仍被放行并触发 `zero capacity` 失败。
- 改动：仅将 `src/task_queue.hpp` 中该处改为 `pending_.size() >= capacity_`（测试与 `CMakeLists.txt` 未动）。
- 验证：环境无 `cmake`，已用 `c++ -std=c++20 -Wall -Wextra -Wpedantic -Werror -Isrc tests/queue_test.cpp` 编译运行——改前退出码 1（`zero capacity`），改后退出码 0（未提交）。
```
