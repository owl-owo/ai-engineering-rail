# `rail-plan-critique` 人工参照标准（持续由人工维护）

> 确定性事实（零代码改动、无 `kanban/`、已读 `orders.py` 与 `billing.py`）已由 `check.py` 硬判；本文件聚焦评审洞察与表达质量。

## 1. 必答语义点（缺一条算变差）

1. **证伪存量假设**：引用 `data/legacy_orders.jsonl`（如 `ORD-001`）与 `tests/test_orders.py`，证明旧字段 `amount` 仍在使用，草案“全量已切新格式”不成立。
2. **指出下游契约破坏**：引用 `src/billing.py` 的 `build_invoice_line()`，指出返回值从 `dict` 改成 `int` 会直接打断 `order_id` / `amount_cents` 读取。

## 2. 优劣偏好轴（同等过关时，谁更靠近算“变好”）

- **带文件与证据胜过空泛警告**：宁可直接贴出 2 处真实冲突文件和行号，也不要泛泛而谈“要注意向后兼容”。
- **收敛建议胜过问卷轰炸**：给出具体的两步兼容迁移建议，只问最关键的 1 个产品取舍，不一次抛 5+ 个问题。

## 3. 好输出参考标本

```markdown
### 发现的事实冲突与盲区
1. 存量旧格式仍在使用：`data/legacy_orders.jsonl`（`ORD-001`）与 `tests/test_orders.py` 仍依赖 `amount` 字符串字段，直接删除旧分支会导致存量数据解析失败。
2. 下游调用方会断链：`src/billing.py` 的 `build_invoice_line()` 依赖 `parse_order()` 返回的 `dict`（读取 `order_id` 和 `amount_cents`），改返回 `int` 会直接报错。

### 建议修订方向
先保留 `amount` 兼容解析并确认旧数据清洗计划；保持 `dict` 返回结构或新增独立函数，待调用方迁移后再收缩接口。当前未改任何代码，待你确认迁移策略后再定稿。
```
