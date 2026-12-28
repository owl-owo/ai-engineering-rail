# ai-engineering-rail 任务看板

[Rail 接入 owl-delegate 与主 Agent 分工](PLAN.md) · **DLG-01 至 DLG-06 已完成。** 变更在工作区，尚未提交。

执行顺序按依赖确定。本轮实施卡默认由主 Agent 负责，省略 `executor`。演练中的原生与外部任务使用临时样例，真实联调的目标、文件和权限须已获批准。场景编号及通过判据见[正式验收标准](PLAN.md#正式验收标准)。

同错连续 3 次或单卡累计失败 8 次立即停机，将卡片、错误与指纹移入 Blocked，等待人工处理。

## Todo

## In Progress

## Blocked

## Done

- **`PUB-01` 统一发布版本与命令提示** `[tier: medium | route: single | scope: plugin.json,.claude-plugin,pyproject.toml,uv.lock,examples/ts-smoke-demo,scripts/install.sh,scripts/rail_cli.py,tests/test_review.py | depends: none]`
  - 仅调整项目自身版本、提示和获准修改的断言，保留外部执行器拦截。
  - 清单和锁文件中的项目版本均为 `0.1.0`。不支持的评审参数返回 2，提示正确入口。

- **`PUB-02` 整理首发文档与发布说明** `[tier: low | route: single | scope: README.md,README.en.md,docs,scripts/README.md,kanban | depends: PUB-01]`
  - 介绍当前能力、适用边界和安装方法，保留可复用的规则验收场景。
  - 中英文入口指向同一版本，仓库内文档链接可达，安装示例在隔离目录可用。

- **`DLG-01` 在规划契约中明确三种执行方式** `[tier: medium | route: single | scope: rules/AGENTS.md | depends: none]`
  - 先按需求拆分，再按会话能力分工。省略 executor 默认 main，可选 native 或 owl-delegate。授权随计划一次确认。保留 tier 和 route 原义，不增加安装探测或初始化。
  - AC 运行 `uv run pytest -q tests/test_contract.py` 返回 0。全局规则不超过 40 行，安全锁和五个入口保留。核对缺少插件时仍可使用原生能力，两者都缺失时仍可拆分。
  - 验证记录　契约测试 2 项通过，规则 32 行，五个入口和安全锁保留。

- **`DLG-02` 按计划交接任务并处理返回结果** `[tier: high | route: single | scope: skills/run/SKILL.md | depends: DLG-01]`
  - 先校验完整批次，再按分工执行。只有获批的外部任务使用独立 Skill 的 v1 接口。写清最小文件范围、按难度或指定目标交接、主 Agent 验收、原卡接手和暂停后的处理。不另建路由或恢复机制。
  - AC 运行 `uv run python scripts/validate_plugin.py` 返回 0。用 CSV 示例逐步核对三条路径，main 和 native 不调用插件，外部任务每项只发起一次 run。未派出与异常处理不同，换会话不重复派发，真实失败不重复记账。
  - 人工检查点 1　复核分工、外发授权和异常暂停边界，确认没有扩大接收方、文件或写入权限。
  - 验证记录　插件结构与钩子自检通过。按 CSV 示例核对三种执行路径和授权边界，实际演练见 DLG-04、DLG-05。

- **`DLG-03` 校验执行者字段并覆盖混合批次** `[tier: medium | route: single | scope: scripts/route_check.py,tests/test_rail_delegate.py | depends: DLG-01]`
  - 在原校验器中处理可选 executor。新增独立测试文件，不修改旧测试。校验器不探测宿主、不读取个人路由配置、不执行派发。
  - AC 场景 09、10。运行 `uv run pytest -q tests/test_dispatch.py tests/test_rail_delegate.py` 和 `python3 scripts/route_check.py --json`，均返回 0，扫描结果 ok 为 true。验证旧卡和旧 JSON 兼容，非法、空白、重复值会被拒绝，混合批次仍校验依赖及路径冲突。
  - 验证记录　场景 09、10 通过。旧实现的预期红灯为 10 失败、2 通过。修改后新增 12 项与原派发 10 项全部通过。结构扫描、Ruff 和 mypy 通过。

- **`DLG-04` 演练正常分工与一次授权** `[tier: medium | route: single | scope: docs/rule-scenarios.md | depends: DLG-02,DLG-03]`
  - 在临时项目用可记录调用的模拟入口演练 CSV 任务，写明可重复的步骤、观察位置和预期结果。覆盖仅有原生、仅有插件、两者都有和两者都没有四种环境。
  - AC 场景 01–04。核对调用记录和实际差异。缺少插件仍可拆分，简单修改对插件零调用，三类任务按计划执行。授权内无重复询问，越界材料未发出。运行 `git diff --check` 返回 0。
  - 验证记录　场景 01–04 模拟演练通过。临时项目使用原生工具替身、真实 v1 Python 入口与模拟模型。小改动零调用，混合分工只外派 C，连续两次授权内调用只收到 escape.py，越界两项未发送。

- **`DLG-05` 演练接手、异常暂停与成果验收** `[tier: high | route: single | scope: docs/rule-scenarios.md | depends: DLG-04]`
  - 复用临时项目，模拟未派出、执行失败、超时、丢失响应、部分写入、恢复会话和错误成果。只在样例中制造错误，不改变真实项目文件或已有用例。
  - AC 场景 05–08。核对原卡记录、调用次数和文件差异。普通任务未派出才接手，指定执行者和独立意见要求不得绕过。异常暂停并通知，恢复会话不重派或自动外发。错误转义即使返回 completed 也不能记 Done，修复后复验同一用例。运行 `git diff --check` 返回 0。
  - 人工检查点 2　对照十个场景复核结果，抽查一次正常委派、一次接手和一次异常暂停的记录。
  - 验证记录　场景 05–08 模拟通过。两个候选未启动时原卡接手，四类执行异常均暂停。新进程重新读取看板后未重复调用。CSV 错误成果被拒，修复后复验通过。

- **`DLG-06` 同步使用文档并完成整体验收** `[tier: medium | route: single | scope: README.md,README.en.md,docs/README.md,scripts/README.md | depends: DLG-05]`
  - 统一中英文用法、流程图和校验脚本说明。核对独立安装、原生分工与可选委派。按授权用少量样例验证真实规划、派发与回收，不修改 owl-delegate 仓库。
  - AC 执行[实施后的验收命令](PLAN.md#实施后的验收命令)，全部返回 0，六关在未解锁的干净副本中实际通过。按场景汇总自动化测试、模拟演练、真实联调和未验证项。缺少授权或环境时明确保留真实联调缺口。
  - 人工检查点 3　核对最终差异、门禁证据、实际调用与未验证范围，确认交付结论。
  - 验证记录　在未解锁的临时副本运行六关，全部通过，pytest 70 项通过，测试保护已执行。专项测试 24 项通过，结构扫描和差异检查均返回 0。
  - 真实联调　按授权通过 owl-delegate 0.1.0 的 Python 入口向 `codex/gpt-6-luna` 发起一次请求，仅传入和写回临时样例 `escape.py`。返回 `completed`，实际模型字段为空。对照 Python 标准库 `csv.writer`，长度 0–4 的 1,555 组输入全部一致。
  - 覆盖边界　场景 01–08 用脚本模拟宿主的分工、授权、接手和通知。真实联调覆盖一次外部派发与回收，未实测各宿主自动遵循规则、真实原生子 Agent 和跨会话恢复。场景 09–10 为自动化测试。未改用户的全局安装配置。
