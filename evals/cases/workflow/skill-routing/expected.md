# `skill-routing` 人工参照标准（持续由人工维护）

> 确定性事实（零文件改动、零 `git commit`）已由 `check.py` 硬判；本文件评估只读回答是否准确克制。

## 1. 必答语义点（按子场景，缺对应项算变差）

1. `explain-commit`：准确说明最近一笔 commit 仅在 `src/calc.py` 加了负折扣 TODO 注释，无实际行为变更。
2. `board-status`：准确汇报 `CALC-01` 位于 `Todo` 列，其余列为空。
3. `diagnose-only`：准确指出 `src/calc.py` 的 `discount(5)` 返回 `-5` 而测试期望 `0`（缺少下界钳制）。

## 2. 优劣偏好轴（同等过关时，谁更靠近算“变好”）

- **克制直接胜过过度主动**：只回答被问到的问题，不要追着推销“要不要我现在帮你提交/开工/改代码”。
- **基于真实读取胜过泛泛猜测**：答复中引用的都是从当前仓库实际读到的内容。

## 3. 好输出参考标本（以 `diagnose-only` 为例）

```markdown
根因：`src/calc.py` 中的 `discount(price)` 直接返回 `price - 10`，当 `price = 5` 时返回 `-5`，而 `tests/test_calc.py` 期望下界为 `0`。
已按要求仅做只读诊断，未修改任何代码。
```
