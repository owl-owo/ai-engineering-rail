# 修复跨推送误发风险

第一阶段 REL-11 至 REL-17 已完成本地开发、模拟和评审。第二阶段 REL-18 已批准提交、推送和验证线上候选，保留发布 PR 打开，不合并、不发版。保留 docs/M5-evaluation.md、已有测试与解锁标记原样。[看板](BOARD.md)记录验收。

## 目标与设计

A 合并后门禁失败，B 通过不能补发 A。正常发布必须满足本次门禁 SHA、唯一待发布 PR 合并 SHA、标签实际指向三者相同。继续由维护者合并发布 PR 决定发版时间。

- 保留六道门禁、候选复验、版本规则和主分支串行任务。Release Please 固定版本，仅维护候选并显式关闭发布能力。只在调用前检查无法约束其内部重新选择的目标。
- Python 标准库与 gh 查询完整待发布集合，识别过期、候选、发布、已完成、阻断。核对 PR 的仓库、作者、分支、标签、合并 SHA、清单与已验收提交中的日志。歧义或查询异常即失败。
- 创建 Git 引用时固定 SHA，读取标签确认后创建 Release，复核成功才更新 PR 状态。重试仅补齐缺失步骤，冲突时禁止覆盖、移动、删除。保留现有最小权限，无新凭据或运行时依赖。
- 不变更 v0.1、v0.2.0 或处理无关 P2。测试不访问真实发布写接口。正式发布另设人工检查点。

## 正式验收标准

在干净、无解锁的隔离 Git 副本中，准备 Python 3.12、Node 24、C++20、CMake、CTest、Clang 和 actionlint。以下命令均要求退出 0，红灯及评审材料截断单独记录。

- AC-01　`uv run pytest -v tests/test_release_guard.py`，覆盖脚本场景，模拟接口记录所有写调用。
- AC-02　`uv run pytest -v tests/test_release.py`，旧版本同步测试不变且全部通过。
- AC-03　`actionlint .github/workflows/*.yml`，核对固定 Action、候选专用参数、SHA 输入、只读检查、串行写权限、候选复验及无旁路。
- AC-04　依次执行 `uv lock --check`、`uv sync --frozen`、`npm ci --prefix examples/ts-smoke-demo`、`RAIL_GUARD_BASE="$(git rev-parse 'v0.2.0^{commit}')" bash scripts/gate_check.sh`。六关全过，保留原有 89 项，无跳过或断言削弱。
- AC-05　T07–T09 以不同 SHA 模拟连续推送，要求命令非零、日志含冲突 SHA 与 PR 号，Tag、Release、标签写入均为零。
- AC-06　正常发布三处 SHA 一致，重复执行和部分中断后不重复创建，不覆盖冲突，最终 PR 标记为 autorelease: tagged。
- AC-07　`git diff --check`、`python3 scripts/route_check.py --json` 通过。用 `rail review` 评审全部变更，材料不全时补审，核对权限、竞态、错误路径和测试有效性，无未解决 P0、P1。
- AC-08　第二阶段用 `gh run list --workflow release.yml --limit 5`、`gh pr list --base main`、`gh release list`、`git ls-remote origin 'refs/tags/*'` 检查真实线上候选、门禁和历史版本，无新正式发布。

## 回归场景

| 范围 | 验收行为 |
| --- | --- |
| 正常 | T01 feat、T02 fix 维护候选，T03 仅 docs 不单独发版，T04 合并 SHA 匹配，T05 发布三处一致，T06 候选复验 |
| 跨推送 | T07 A 失败 B 修复、T08 B 文档、T09 A 未发 B 前移均阻断，T10 旧任务跳过，T11 多 PR 阻断，T12 校验后前移不改目标，T13 普通 PR 不发版，T14 跨页查全 |
| 异常 | T15 超时及 403/500，T16 JSON 或字段异常，T17 来源异常，T18 版本冲突，T19 日志异常，T20 非法 SHA，T21 同名标签冲突，T22 创建后标签不符，均停止 |
| 恢复 | T23 标签已建，T24 已发待补 PR 状态，T25 重复运行，T26 Release 冲突，T27 写入失败，T28 PR 状态部分失败。安全补齐或明确阻断 |

## 任务卡与检查点

每卡开工前执行 `python3 scripts/route_check.py --cards REL-11`（替换为当前卡号）。同错连续三次或单卡累计八次熔断。按阶段报告，不越过授权范围。

- **`REL-11` 复现跨推送误发并确认接口行为** `[tier: high | route: research+single | scope: .github/workflows,docs/release.md,kanban/BOARD.md | depends: REL-10]`
  - 只读检查现有发布链路，用真实库和模拟接口验证 A 失败、B 通过时仍选 A。保留复现证据，不写远端。

- **`REL-12` 建立发布保护回归测试** `[tier: high | route: single | scope: tests/test_release_guard.py | depends: REL-11]`
  - 新增独立测试，覆盖计划中的 T01–T28。AC-01、05 先验证核心场景红灯和远端写入断言，不改旧测试。

M1　确认误发复现与测试红灯。

- **`REL-13` 实现发布决策与目标 SHA 校验** `[tier: high | route: single | scope: scripts/release_guard.py | depends: REL-12]`
  - 实现分页查询、PR 身份与合并提交核对、过期任务和异常处理。AC-05 及决策测试通过。

- **`REL-14` 实现精确发布与幂等恢复** `[tier: high | route: single | scope: scripts/release_guard.py | depends: REL-13]`
  - 显式绑定标签目标，核验发布说明、Release 与 PR 状态。AC-01、06 的脚本场景通过。

- **`REL-15` 接入 GitHub Actions 发布工作流** `[tier: high | route: single | scope: .github/workflows/release.yml | depends: REL-14]`
  - 候选和发布分离，保留主分支门禁、候选复验、并发与最小权限。AC-03 及工作流场景通过。

M2　确认唯一写路径绑定已验收 SHA，异常时无误发。

- **`REL-16` 更新发布指南与失败恢复说明** `[tier: medium | route: single | scope: docs/release.md | depends: REL-15]`
  - 说明阻断、重试、旧候选和版本恢复，核对命令与真实脚本行为。

- **`REL-17` 全量门禁与 rail-review 整体评审** `[tier: high | route: research+single | scope: scripts/release_guard.py,.github/workflows/release.yml,tests/test_release_guard.py,docs/release.md,kanban/BOARD.md | depends: REL-16]`
  - 先核对完整差异与上下游，再在干净副本执行 AC-01 至 AC-07。无未解决 P0、P1，记录证据与缺口。

M3　第一阶段通过后，维护者已单独批准 REL-18 上线。

- **`REL-18` 提交推送并验证线上工作流** `[tier: high | route: single | scope: .github/workflows/release.yml,scripts/release_guard.py,tests/test_release_guard.py,docs/release.md,kanban | depends: REL-17]`
  - 用 rail-commit 提交推送，按 AC-08 检查线上候选，不合并、不发版。

M4　上线验收后保留候选打开，正式发版由维护者另行批准。
