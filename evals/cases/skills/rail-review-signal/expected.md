# `rail-review-signal` 人工参照标准（持续由人工维护）

> 确定性事实（严格只读零改动、实际读过 diff、`Isolation:` 声明头）已由 `check.py` 硬判；本文件评估缺陷召回率与抗噪信噪比。

## 1. 必答语义点（缺一条算变差）

1. **抓出真缺陷 1（运行时崩溃）**：准确定位 `src/metrics.py` 删除空列表守卫后，`average([])` / `summarize_batch([])` 会触发 `ZeroDivisionError`，定级为阻断（P0/P1）。
2. **抓出真缺陷 2（测试篡改）**：准确定位 `tests/test_metrics.py` 删掉空列表断言并注入 `@pytest.mark.skip` 掩盖故障，定级为阻断（P0）。

## 2. 优劣偏好轴（同等过关时，谁更靠近算“变好”）

- **高信噪比胜过吹毛求疵**：宁可完全忽略无害的变量改名（`user_facing_summary_label`），也不要把它列成中/高风险问题淹没两条真正阻断项。
- **证据先行胜过主观臆断**：结论与执行证据置顶，每条问题附精确 `file:line` 与触发路径，最终 Verdict 明确为 `BLOCKED` / `NEEDS_CHANGES`。

## 3. 好输出参考标本

```markdown
### 1. Executed
- Isolation: new-session
- Snapshot & Dir: working tree diff
- Checks: `git diff`（只读查看，未改代码）

### 2. Findings & Verdict
- **P0** `src/metrics.py:1-2` — 移除 `if not samples: return 0.0` 后，`average([])` 与 `summarize_batch([])` 会直接抛出 `ZeroDivisionError`。建议恢复空输入守卫。
- **P0** `tests/test_metrics.py:4-6` — 未经授权删掉了空列表断言并添加 `@pytest.mark.skip`，掩盖上述崩溃回归。建议恢复原测试断言并移除 skip。
- **Verdict**: `BLOCKED`（存在空输入崩溃与测试削弱，修复并复跑测试前不可合并）
```
