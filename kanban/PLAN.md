# v0.8.1 规则质量优化

## 目标与边界

以 `b87fd6f` 为基线，恢复 v0.7 中在精简时弱化的行为约束。关键判断直接放在执行它的 Skill，复杂分支通过明确的触发条件连接到参考文件。保留三阶段规划、五个核心 Skill、现有语言包及安全红线。版本号同步到两份插件清单和 Python 包元数据。

不改运行脚本、既有测试断言或宿主配置，不恢复模型路由，不实施 M5 的跨模型评测。历史方案见 [v0.8 计划](https://github.com/owl-owo/ai-engineering-rail/blob/b87fd6f/kanban/PLAN.md)。

## 验收方法

- 开始每卡前运行 `python3 scripts/route_check.py --cards <卡号>`，应通过本卡的依赖和范围校验。按下列 AC 从对应 Skill 独立走查，记录能改变结论的反例。
- 用暂存版本和工作树结果相反的样例复核 R05。核实 R02、R08、R09 参考文件从真实执行入口可达。
- 在未解锁副本中运行 `bash scripts/gate_check.sh`，六项通过且无跳过测试保护。用 `git diff --check`、`uv lock --check` 核实交付文件。
- 人工检查点一（R01～R05）关注错误如何被发现及阻止。检查点二（R06～R09）关注规则来源、例外与接替者是否明确。全部完成后向人交付验证记录和剩余限制。

## 实施卡片

- **`R01` 单卡上下文隔离** `[tier: medium | route: single | scope: skills/run/SKILL.md | depends: none]`
  - 边界：限定交接材料，保留必要的前置证据。
  - AC：切换卡时能识别过期假设、无关历史和范围外修改。
- **`R02` 高风险卡独立红绿验证** `[tier: high | route: single | scope: skills/run/references/red-green.md | depends: R01]`
  - 边界：隔离出题与实现，明确争议和冻结处理。
  - AC：出题者看过实现、环境报错、未跟踪测试被替换均不能算独立验证通过。
- **`R03` 六维语义评审** `[tier: high | route: single | scope: skills/review/SKILL.md | depends: R02]`
  - 边界：保留三套语言清单，恢复通用评审维度。
  - AC：能识别多余配置、越界、越权、部分失败、弱断言和双份规则。
- **`R04` 评审证据与结论** `[tier: high | route: single | scope: skills/review/SKILL.md | depends: R03]`
  - 边界：独立评审同样报告检查范围和未运行项。
  - AC：区别工具退出 2 与 INCOMPLETE，缺必查项或漏审不得 PASS。
- **`R05` 每笔提交独立验收** `[tier: high | route: single | scope: skills/commit/SKILL.md | depends: R04]`
  - 边界：按实际暂存快照验收，保护用户工作。
  - AC：工作树通过而暂存快照失败时阻止提交，中间提交失败时重新分组。
- **`R06` 最小化项目接入** `[tier: medium | route: single | scope: skills/init/SKILL.md | depends: R05]`
  - 边界：限定新增规则，复用业务配置。
  - AC：遇到已有 Makefile 和本机软链接时不覆盖、不误提交。
- **`R07` 规则来源与复盘** `[tier: medium | route: single | scope: skills/prune/SKILL.md,skills/prune/README.md | depends: R06]`
  - 边界：记录来源、适用边界和替代证据。
  - AC：单项目经验留在项目内，静态检查仅覆盖一半时保留剩余职责。
- **`R08` 里程碑交付模板** `[tier: medium | route: single | scope: skills/run/SKILL.md,skills/run/references | depends: R07]`
  - 边界：补全异常、成本、风险与交接。
  - AC：模板可从 Skill 直接定位，缺失成本标为未知，保留错误指纹。
- **`R09` 删改前的行为等价性核对** `[tier: high | route: single | scope: skills/prune,docs,README.md,README.en.md,plugin.json,.claude-plugin,pyproject.toml,uv.lock,kanban | depends: R08]`
  - 边界：保护关键判断，更新版本和验收入口。
  - AC：逐条检查五问与反例，核对参考链接和版本，运行全量门禁。
