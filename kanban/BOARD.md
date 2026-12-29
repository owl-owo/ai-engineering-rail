# ai-engineering-rail 任务看板

[Rail 自动化版本发布](PLAN.md) · [发布 PR #1](https://github.com/owl-owo/ai-engineering-rail/pull/1) 已合并，[v0.2.0](https://github.com/owl-owo/ai-engineering-rail/releases/tag/v0.2.0) 已正式发布。验收见 REL-10，遗留风险见 REL-09。验收命令见[正式验收标准](PLAN.md#正式验收标准)。

同错连续 3 次或单卡累计失败 8 次立即停机，记录错误与指纹到 Blocked。人工检查点见计划 M1、M2、M3。

## 第一阶段验收记录

- M1　保留 v0.1 和 0.1.0。按 709cefc 的 feat 模拟得到 v0.2.0。插件、Python、锁文件与双语安装版本同步，不改 TS 示例。首次自动生成的比较链接起点为 v0.1.0，需核对为 v0.1，见[发布指南](../docs/release.md)。
- M2　仅 prepare 具备写权限。主分支门禁失败会阻断 prepare，候选按 PR 提交 SHA 复验。无分支保护时，候选检查失败须由维护者暂缓合并。
- M3　基于 709cefc 加本阶段文件的两个独立 macOS Git 副本 final-check 和 release-sim（后者套用模拟候选变更）。均排除已有 docs/M5-evaluation.md 工作区改动，无解锁标记。Python 3.12.16、Node 24.24.0，含 CMake、CTest、Clang。AC-01 四条命令全部退出 0，第五关从首发提交比较至副本 HEAD，六关均执行，pytest 分别 89/89 和 89/89 通过。actionlint、差异格式和看板扫描退出 0。
- 证据边界　01/08 检查工作流依赖，02–06/09/10 运行真实 Release Please 库并模拟 GitHub 接口，07 在隔离副本注入版本漂移。第一阶段只做本地验证，真实候选见 REL-08，正式发布留待维护者决定。
- 复盘　REL-02 的 I001 指纹 91b06e733259 仅出现一次，已修复。REL-03 预期红灯单列。临时 Node 24 工具从 npm 取包不可用，改用官方分发包并校验 SHA-256。无熔断，费用和 Token 用量未知。

## Todo

## In Progress

## Blocked

## Done

- **`REL-10` 合并发布 PR 并核验 v0.2.0** `[tier: high | route: single | scope: kanban/PLAN.md,kanban/BOARD.md | depends: REL-09]`
  - 维护者已批准发版。合并前没有其他已合并待发布的 PR。候选 d1a9b93 在无解锁的隔离副本通过六关，89 项测试通过。按候选 SHA 合并后，4d4ccac 的父提交为 6ffc43b 和 d1a9b93，文件树与验收快照 847aef9 一致。
  - AC-05 场景 09 通过。合并后唯一待发布的 PR 为 #1。[主分支工作流](https://github.com/owl-owo/ai-engineering-rail/actions/runs/52413997103) 检出 4d4ccac，六关通过，89 项测试通过。Release Please 将 PR 标记为已打标签。v0.2.0 标签与 Latest Release 均指向 4d4ccac，保留 v0.1。
  - 下载 ZIP 和 tar.gz，逐字节核对 8 个发布文件与 docs/M5-evaluation.md，均与标签一致。PR、更新日志和发布说明保留候选快照链接。[正式版本比较](https://github.com/owl-owo/ai-engineering-rail/compare/v0.1...v0.2.0) 包含链接修正和合并提交。
  - 本次从合并到核验完成没有其他推送。REL-09 提到的跨推送误发风险仍需单独处理。

- **`REL-09` 修正首个候选比较链接并整体评审** `[tier: medium | route: research+single | scope: .github/workflows/release.yml,docs/release.md,kanban/BOARD.md,CHANGELOG.md | depends: REL-08]`
  - 仅修正机器人首个发布 PR 正文与候选日志的比较链接。保留 v0.1，不增标签，不合并或发布。AC 为两处链接相同且 GitHub 可比较，最终候选通过门禁，并用 rail-review 检查完整发布差异。
  - 已修正　cf7124a 和 6ffc43b 已推送到 main，各自在隔离副本通过六关，89 项测试通过。首次远端更新遇到 409（4c512e17b452），PR 接口返回旧 SHA。增加有限等待并核对分支与 PR，模拟 12 项场景通过。[复验](https://github.com/owl-owo/ai-engineering-rail/actions/runs/52323239435) 的 check、prepare、candidate 全部成功，候选 d1a9b93 的六关与 89 项测试通过。[独立 PR 门禁](https://github.com/owl-owo/ai-engineering-rail/actions/runs/52323605819)同样通过。
  - 证据　[PR #1](https://github.com/owl-owo/ai-engineering-rail/pull/1) 正文与 [CHANGELOG](https://github.com/owl-owo/ai-engineering-rail/blob/d1a9b93b725211593c7fa66d6c1f77823a263dc6/CHANGELOG.md) 均使用[首发至机器人候选的比较](https://github.com/owl-owo/ai-engineering-rail/compare/v0.1...fd375a350edb658e9dc0fcafe6595797bf1952c5)，GitHub 返回首发 b84d0d1 之后 8 个提交。最终 d1a9b93 相对 fd375a3 只修正一行链接。未创建新标签，未合并或发布。
  - 评审　无解锁的两个隔离 Git 副本按 v0.1 和 6ffc43b 分别对照同一候选树 847aef9。rail review 各 89 项通过，PR 8 个文件退出 0，整体 25 个文件因材料超过 24,000 字符退出 2，按完整 Git 差异补审，无二进制或遗漏文件。实际发布未执行，费用与 Token 未知。
  - 结论　链接验收完成，当时整体评审未通过。P1 发布前需验证 Release Please 实际选中的合并 SHA，避免后续绿色推送发布之前门禁失败的合并提交。P2 首次发布前改写 PR 正文会让机器人在后续推送重新生成候选，脚本手册第 6 节也未同步 CI 比较基准的语义。

- **`REL-08` GitHub 上线与首次候选验收** `[tier: high | route: single | scope: .github/workflows,kanban/BOARD.md | depends: REL-07]`
  - 获单独授权后开启 Actions 创建 PR 权限，提交、推送获批内容并核对远端运行。AC-05 核对首个候选 PR、日志、版本和检查，保留 PR 打开，无新正式 Release。
  - 上线　保持默认权限只读，开启 Actions 创建 PR 的仓库选项。推送已有 709cefc、护栏修复 1130fc4 和发布工作流 3daccc3。两笔新增提交在隔离副本分别通过六关，83 项和 89 项通过。
  - 验收　[首次 Release 运行](https://github.com/owl-owo/ai-engineering-rail/actions/runs/52319273666) 的 check、prepare、candidate 全部成功。日志确认主分支 3daccc3 和候选 cc4af72 各通过 89 项，候选以 3daccc3 为比较基准。核对机器人来源后仅批准[独立 PR 检查](https://github.com/owl-owo/ai-engineering-rail/actions/runs/52319559190)运行，亦通过 89 项。
  - 差异　PR #1 仅更新 7 处版本文件并新增 CHANGELOG.md。新增功能和问题修复分别来自 709cefc 和 1130fc4，无旧提交或第三方依赖变化。首次比较链接起点应为 v0.1，可查看[从首发到候选的差异](https://github.com/owl-owo/ai-engineering-rail/compare/v0.1...cc4af724923eb1aec1256d0cb1161a8a0abd1fe1)。
  - 边界　PR 打开且未开启自动合并，最新发布及唯一标签仍为 v0.1。AC-05 场景 09 的真实发版不在授权内。无熔断，费用和 Token 用量未知。
  - 回归　[仅更新看板的运行](https://github.com/owl-owo/ai-engineering-rail/actions/runs/52320019595) 中 PR 保持不变，prepare 解析空输出失败一次（7c4c0ac8a615）。为 fromJSON 增加空对象默认值。用 @actions/expressions 复现旧表达式错误后，验证有 PR、输出缺失、空字符串和跳过发布步骤四种输入，均符合预期。

- **`REL-07` 完善发布文档并完成整体验收** `[tier: medium | route: research+single | scope: README.md,README.en.md,docs/release.md,release-please-config.json,tests/test_release.py | depends: REL-06]`
  - 先只读核对版本和安装链路，再完善双语说明、同步和恢复指引。保留历史记录及用户改动。AC-01 至 AC-06 本地验收，列明真实联调缺口。
  - 验收　复核版本清单、插件、Python、锁文件、安装入口和工作流后补齐文档。版本专项 6 项通过，模拟 7 处版本漂移全部拦截（07）。中英文安装命令在 shell 模拟中分别选中 v0.1 和 v0.2.0，仓库内相对链接可达。两轮完整验收见上。

- **`REL-06` 接入自动化版本发布工作流** `[tier: high | route: single | scope: .github/workflows/release.yml | depends: REL-05]`
  - 串联 check、prepare、candidate，固定 Action SHA，隔离权限并限制并发。不自动合并或另写推标签脚本。AC-03、AC-05 本地可验证部分。
  - 验收　actionlint 和工作流依赖、权限、SHA、Shell 语法检查均通过（01/08 为静态验证）。Release Please 17.13.1 搭配模拟 GitHub 接口，05/06/09 同一 PR 先创建再更新，合并前零发布，合并后目标 v0.2.0 指向模拟合并提交。

- **`REL-05` 将 CI 改为可复用工作流** `[tier: medium | route: single | scope: .github/workflows/ci.yml | depends: REL-04]`
  - 支持普通 PR 和 workflow_call，取得所需历史，验证锁文件。保留三端工具链和单一门禁入口，检查只读。AC-01、AC-03 的 CI 部分。
  - 验收　actionlint 1.7.12 退出 0；无解锁标记的临时 Git 副本 ci-check 完整六关通过，87 项通过，使用 macOS 本机 Python 3.15、Node 26。最终验收对齐 CI 版本。

- **`REL-04` 修复已提交测试变更的检查盲区** `[tier: high | route: single | scope: scripts/guard_tests.py,scripts/gate_check.sh | depends: REL-03]`
  - 增加明确提交比较，保留本地检查和已有授权机制。禁止无条件 CI 解锁。AC-04 新旧护栏全部通过。
  - 验收　专项 pytest 29 项通过，Ruff、严格 mypy（11 个文件）及 v0.1 到 HEAD 的提交范围检查均返回 0。显式基准下不读取本地解锁标记。

- **`REL-03` 建立 CI 测试防篡改回归用例** `[tier: medium | route: single | scope: tests/test_guard_tests_ci.py | depends: REL-02]`
  - 仅在临时 Git 仓库构造差异，不动生产逻辑。AC-04 复现旧实现的已提交变更盲区，记录预期红灯。
  - 验收　临时 Git 仓库 13 项，旧实现预期 10 失败、3 通过（退出 1），包含 PR 合并、跨两次提交的 Push 和无效基准。

- **`REL-02` 增加版本一致性回归测试** `[tier: medium | route: single | scope: tests/test_release.py | depends: REL-01]`
  - 新增正常及模拟漂移测试，保留已有测试。AC-02 专项通过，双语版本同步在 REL-07 复验。
  - 验收　版本测试 4 项通过，临时副本套用真实生成的 0.2.0 更新后 4 项通过，逐个模拟 5 处漂移均被捕获。I001 一次，按 Ruff 导入顺序修复并复验通过。

- **`REL-01` 建立 Release Please 版本配置** `[tier: medium | route: single | scope: .release-please-manifest.json,release-please-config.json | depends: none]`
  - 设置首发起点、版本策略、中文分类和精确同步范围。不提前升级版本或创建标签。AC-05 场景 02、03、04、10，配置合法。
  - 验收　Release Please 17.13.1 使用模拟 GitHub 数据通过配置 schema、02/03/04/10。仅本项目锁版本变更。旧标签对应的首次比较链接需在发布说明中说明。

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
