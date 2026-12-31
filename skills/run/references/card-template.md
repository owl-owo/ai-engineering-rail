# 看板与分工

只在有独立交付物、前置结果或不同权限时拆卡。主 Agent 在 Plan 阶段定分工，Run 复核可行性，不临时更换执行者。

```markdown
## Todo
- **`EX-01` 验证重复提交** `[tier: medium | route: single | executor: main | scope: src/bill.py,tests/billing/ | depends: none]`
  - 验收用例: EX-T1
  - 只读重放，按 A1、A2 比对账单，交付版本和事件记录。不得请求生产服务。

## In Progress
## Blocked
## Done
```

- 保留单行元数据和唯一卡号。正文每行缩进两格，写明交付物、允许和禁止事项、通过条件、验证方法。每张本轮卡写一行 `验收用例: EX-T1,EX-T2`，逐个列编号。旧卡历史不混入当轮。多个前置卡号用英文逗号分隔。
- scope 只用相对路径，英文逗号分隔。tier 的 low、medium、high 分别表示明确操作、常规开发、高风险判断。难度不授予权限。
- 默认 single。追踪至少 5 个文件的调用链或分析长日志用 research+single，先只读调研再单人实施。parallel 每批 2～3 张，预先排除路径、符号链接和共享资源冲突，见[并行条件](./parallel.md)。
- executor 省略或 main 为主 Agent。适合委派时优先考虑获准的 owl-delegate，不可外发或缺少该能力时考虑 native，均无时普通任务由主 Agent 串行。列明可接收者、材料、逐文件读写范围和可否接手。scope 不能直接作为外发清单。规划时不试派。
