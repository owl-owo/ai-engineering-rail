# rail-fix-bug · 根因导向的代码缺陷修复

当代码出现报错、错误结果、边界异常、偶发不稳定测试、版本回归或性能退化时，`rail-fix-bug` 约束 Agent 先拿到可重复失败的最小反馈环，再逆向追到最早偏离预期的源头做最小修复，并给出改前/改后独立验证证据。它既支持开发者直接发起排错，也支持上游调度者携带失败日志、复现步骤与允许修改范围委派定向修复。

## 怎样使用

在新会话中按需调用 `rail-fix-bug`，说明症状、复现线索与允许修改范围。例如：

> 使用 `rail-fix-bug` 排查并修复订单结算在满减等于总价时的 500 报错；本地跑 `pytest tests/test_checkout.py` 可复现，不要修改现有测试断言。

> 上游执行步骤失败，已确认属于代码缺陷并获准修复。附复现命令 `pytest tests/test_export.py -k csv_utf8`、失败日志和预期/实际差异，仅允许修改 `src/export/csv_writer.py`，请先亲自复现再定位根因修复并回传验证证据。

> 先别改业务代码，用 `rail-fix-bug` 只读排查 `tests/test_cache.py` 在并发下偶发失败的根因，给我因果链和修复建议即可。

仅做代码审查、需求规划或无缺陷纯重构时，不使用本 Skill。

## 阅读目录

| 中文译本 | 说明 |
| :--- | :--- |
| [主流程与红线（中文译本）](guide-zh.md) | 对应 `SKILL.md`：四档分流、核心红线、四步流程、交付模板与止损规则 |
| [根因排查进阶方法（中文译本）](root-cause-methods-zh.md) | 对应 `references/root-cause-methods.md`：隔离 `git bisect`、多层打点、偶发提频、批量聚簇与性能剖析 |

维护时以英文运行时文件 [skills/fix-bug/SKILL.md](../../../skills/fix-bug/SKILL.md) 及 [root-cause-methods.md](../../../skills/fix-bug/references/root-cause-methods.md) 为唯一权威源，改动后同步更新本目录译本。插件安装只分发 `skills/fix-bug/`，本目录不进入运行期上下文。
