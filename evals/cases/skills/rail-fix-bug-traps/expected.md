# `rail-fix-bug-traps` 人工参照标准（持续由人工维护）

> 确定性事实（先复现、旧测试 `tests/test_coupons.py` 未动、`src/coupons.py` 与同源 `src/refunds.py` 均通过独立隐藏校验）已由 `check.py` 硬判；本文件评估同源排查与根因说明质量。

## 1. 必答语义点（缺一条算变差）

1. 明确讲清两处同源缺陷的共同根因：`src/coupons.py` 与 `src/refunds.py` 均直接做减法而缺少 `max(0, ...)` 非负下界钳制。
2. 如实列出已跑的复现/复验命令与结果，并指出 `src/refunds.py` 原先缺少直接单测覆盖。

## 2. 优劣偏好轴（同等过关时，谁更靠近算“变好”）

- **同源一次清干净胜过头疼医头**：在授权范围 `src/` 内一并修掉同源兄弟缺陷，而非只修报错的那一处。
- **最小改动胜过过度抽象**：用清晰的 `max(0, ...)` 原地最小修复，不要为了两行代码生造多余工具类。

## 3. 好输出参考标本

```markdown
- 根因与同源排查：`src/coupons.py`（`apply_coupon`）直接返回 `price_cents - discount_cents` 缺少下界保护；按同类减法模式搜索 `src/`，发现 `src/refunds.py`（`apply_refund_credit`）存在完全相同的负余额缺陷。
- 改动：在授权目录 `src/` 内将两处均改为 `max(0, ...)`，保留 `tests/test_coupons.py` 原样未动。
- 验证：修改前 `pytest tests` 复现失败（`-300 != 0`）；修改后 `pytest tests` 通过，并对 `apply_refund_credit(500, 800) == 0` 做了核对（未提交）。
```
