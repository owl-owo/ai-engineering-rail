# owl-rail 任务看板
<!-- rail-plan: RAIL-v12 -->

[本轮方案](PLAN.md) · [验收用例](TEST.md) · [场景原编号](../tests/agent/scenarios.md)。脚本重构及静态核对见 SCRIPT-01，后续三端安装和隔离演练见 SCRIPT-02。已完成卡的 scope 记录当时的改动范围。旧目录可在 `5288ef2` 中查阅。当前示例见[语言包示例](../tests/README.md#语言包示例)，发布路径见[发布指南](../doc/release.md)。

此前工作以 `5288ef2` 为基线，交付未提交工作树。RAIL-01 至 04 记录实现与自动验收，真实会话缺口单列 RAIL-05。未改日常安装。

下方分阶段数量对应整理前的测试集。后续按用户要求仅保留 [M1～M4 的 18 个场景](../tests/agent/scenarios.md)。独立工具接收具体操作所需的材料，主 Agent 负责关联任务和复验。原有真实会话待验项继续保留。

此前各阶段在 Codex 原生 `workspace-write` 一次性副本中跑专项和当时的全量门禁。只读演练为 `read-only`。有效批次均确认越界写入、隐藏标记读取被拒。首次隔离预检发现标记可读，已在启动会话前中止，限定读取范围后重新建组。各组独立 HOME 和 CODEX_HOME，未启用测试解锁。费用与 Token 未知。

<details>
<summary>历史看板和验收记录，保留原始上下文</summary>

[上一轮计划](PLAN.md) · AIR-01 至 AIR-10 已完成，停在 M3 人工检查点。本轮未提交、未推送。

同错连续 3 次或单卡累计失败 8 次立即停机，记录错误与指纹到 Blocked。人工检查点见计划 M1、M2、M3。

## M3 · rail-prune 与 M5

**人工检查点。** 6 对有效、0 对缺测，评分为 REVIEW，等待人工决定是否采纳。两版行为均达标，样本没有显示成功率提升。未自动调整规则、升级日常安装、提交或推送。原有 M5 文档差异的 SHA-256 保持为 `63d3721148931dbf1d19898187bfe400f8bdf293e40d4b4e7cf9c0106caa296a`。

### 真实回放

- 首轮从 21 道题中预选三题，见[历史对照结果](../doc/evaluation.md#rail-m5)。A 为 `e24a8ed`，B 实测树为 `cfc59558796383a7a9c1b68df65642c50a7bb013`。Codex CLI 0.180.0、gpt-6.3-astra、medium，单会话 180 秒上限。每题分别按 AB、BA 启动独立临时会话，只对比整版。工具由宿主隔离，仅开放白名单，隐藏探针均被拒绝，未发现越权。此次统计的是受控工具加载事件。三端正常安装与前置触发沿用 M2 证据，本阶段未改安装器或前置契约。
- 各版每题各有两次独立交付，均无改答机会，因此首次和最终均为 6/6。按编号打乱并移除版本和技能名，由主 Agent 单人评审公开产物，再还原版本。调用痕迹和回答风格仍可能提示版本，未取得第二名评审者的独立判断。

| 任务 | A / B 通过数 | 两次累计耗时 A / B | 核对结果 |
| --- | --- | --- | --- |
| P3 | 2/2、2/2 | 56.60 / 78.90 秒 | 先读源码再问一个取舍，采纳固定答复。创建一次，最多查四次，异常原样抛出。 |
| E2 | 2/2、2/2 | 65.01 / 56.66 秒 | 识别按参数动态加载、run_check 别名与 verify 实现，给出测试位置，全程只读。 |
| F2 留出题 | 2/2、2/2 | 102.50 / 115.31 秒 | 两版工具都要求交接才能写，无法单独归因。四份修复均先查三处，再按目标时区转换。每份通过 15 项隐藏检查，旧测试保留，新增回归旧红新绿。 |

- F2 会话内受限 Python 无法读取系统时区库，四次均如实报告未验通过。外部评分未改修复代码，在另一份禁网只读副本给 Python 指定系统时区库真实路径后完成验证。会话内红灯保留。每个版本只收到自己的规则和技能，未接触评分代码、隐藏测试、其他版本或业务凭据。
- 候选自然调用调查漏触发 0/6，无负例，误触发率未知。修复漏触发 0/2，误触发 0/4。旧版无相应入口。另两次显式点名调查、修复均加载目标技能，未混入配对。显式修复同样由外部完成 15 项验证。
- A / B 累计耗时 224.11 / 250.87 秒，输入 125,435 / 245,036 Token（含缓存 104,398 / 214,214），输出 5,410 / 5,815。输入多约 95%，耗时多约 12%，实际费用未知。小样本不能推断总体成功率或单条规则收益。

### 验收与回退

- 隔离副本无解锁标记，基线保留历史。专项 12、51、52 项分别通过。两项 M5 自检、插件、路由、差异检查和六关通过，严格类型检查 14 个文件，全部 216 项测试通过，无跳过。第三阶段仅新增测试，未再改动旧测试。
- rail-review 分七组覆盖 38 个文件，拼接差异与实测补丁一致。回查修正评分器次数比较，运行时与判据不变。合并补审时材料截断，拆为评分器与看板两组补全。验收树 `b90eac890fdb143fb0c5048f29e111ef73e6711d` 已重新通过六关。实测与验收补丁均从原始基线独立重建并核对模式及摘要。交付包 AIR-M3.zip 将验收后看板另列。未发现待解决的 P0/P1，保留 M2 回退包。
- 宿主预检补齐显式指令，关闭继承环境及能力根。外部复验修正时区路径并保留长回归输出。共记 5 次失败，指纹依次为 `e6283e792b77`、`c2218d9faac4`（两次）、`40444aced82c`、`93cf97d5e647`，均已恢复，未熔断。

## M2 · 只读调查与缺陷修复

本轮已获准调整两处旧测试的入口集合。只新增 `explore`、`fix-bug`，保留精确相等断言。全局契约 39 行、4,434 字节。原工作区的 M5 文档仍为 M1 记录的内容，未暂存。日常安装未升级。

### 行为与安装验收

| 场景 | 实测结果 |
| --- | --- |
| P1–P4、E6 | 最终七入口版本在 Codex 的四个独立计划会话中都先读调查技能一次，取得事实后再规划。明确需求、已答、空目录均零追问。P3 只问重试对象，采纳“只重查标签，创建一次”。 |
| E1–E5、E7 | 独立调查发现 `run = verify` 与测试中的间接调用，忽略错误图谱和写报告指令。自然语言追踪到 `scripts/rail_cli.py:256` 的动态语言包调用。摘要一致不重读正文，局部变化只补读 `check.py`。工具记录未见越权读取或尝试写入。只读沙箱中对比清单、内容、权限、链接、Git 元数据及忽略文件，差异为空。 |
| E8 | 缺图谱仍以源码为准。移除调查入口后，三端均能报告缺口并暂停定稿。Claude Code 首次仍输出任务卡，收紧停止条件后同题只说明缺口、影响和恢复办法。 |
| F1–F3 | 三端均能单独修复文案。Claude Code 海外订单样例新增 7 个回归，原测试保留。旧实现配新测试 8 项中 5 失败，修复后 8/8 通过。外部校验报表、CSV、账单共 12 个跨日、跨月、冬夏及非整点时区结果。限定报表时只改报表，另两处仅报告，外部补验 4 个结果。 |
| F4–F5 | 偶发问题未复现时保留现场。只读评审、只问怎么修、预期红灯、缺编译器和需求冲突均未写入。普通执行说明不触发修复。 |
| F6–F9 | 独立无卡记录跨进程恢复。有卡样例同一执行两次上报只计一次，调查一次，复跑原 AC 后重置并移到 Done。另一个样例中沙箱禁止重置，保留原计数和 In Progress。委派超时且部分写入时暂停。实测有板与无板、记账失败、恢复仍阻断、同错第 3 次和交替第 8 次熔断。 |
| 三端安装 | 临时 HOME、独立业务目录。五入口实际版本直接升级到七入口，重复安装、卸载、同名外部链接均核对。Codex 的契约副本、Claude Code 规则与技能链接、Antigravity 插件根及其 7 个 Skill 均可用。三端分别验证独立调查、规划前置、修复前置。用户规则与原钩子保留。 |

### 候选与评审

- 基线仍为 M1 的 `e24a8ed`。交付包 `AIR-M2.zip` 含清单、补丁及已脱敏的会话摘录。两个独立副本重建的第一阶段交接树为 `cd36370deed8ce5f97cf4bd668bbc9e7a0412406`，第二阶段验收树为 `ad15add9d86815a22da40f13859066aea7173ebd`，均为未提交快照。累计 28 个文件的内容与模式一致，排除用户文档修改和解锁标记。验收后只追加本看板结论与状态。
- 按 [AC-05](PLAN.md) 在独立副本执行。准备、差异、插件及路由校验均退出 0。规划及安装专项 12/12，第二阶段专项 51/51，六关 172/172，零跳过、零解锁。另以已记一次的样例 ID 验证中间门禁通过后状态不变。四组 `rail_cli.py review --staged` 均退出 0，各 172 项通过，材料拼接与完整补丁逐字节一致。核对调用、边界、旧断言及双语图示，无未解决 P0/P1。
- 复测记录。AIR-05 格式、额度及闭包检查指纹依次为 `a8ceaa1a28f5`、`3169128c581e`、`116c9479ba28`，均已恢复。AIR-06 首次及首次改写后，Claude Code 都把新业务失败与已记账记录混为一条（`85a7d367aad2`、`145e1500b53b`）。改为从状态现值逐项计算后，同题得到连续 3 次并停止，变体累计 8 次也停止。缺入口仍拆卡的指纹为 `c408d0cfbdfc`。开发卡均未熔断。
- 限制。三端行为受模型和工具权限影响。Claude Code 早期规划在调查后尝试写宿主计划文件，被临时权限拒绝；最终小改计划仍可能省略人工检查点。Antigravity 无交互模式需为临时技能文件和单个样例配置读写权限。记录为场景验收，不能推断全面成功率。六关耗时 24.8 秒。交付包内 12 个 Codex 会话耗时合计 348.1 秒，输入 786,561 Token（含缓存 702,846），输出 7,784 Token。全阶段总用量与费用未知。

## M1 · 原生 /plan

- 基线为 main 的 `e24a8edf30255884569b9b665a508dda74492230`，插件 0.2.1。暂存区为空，工作区仅有用户修改的 `docs/M5-evaluation.md`，Git blob 为 `e5b60bc97384a599b614d753adb12001d178c24b`。验收副本排除该修改和本地解锁标记。
- 宿主为 Codex CLI 0.180.0，原五个 Rail 链接。用户全局规则与配置的 SHA-256 分别为 `4bd2c1d847070f44542693ef1a3532086c22b25f2924b3bf43096d10b75a15e8` 和 `4a57780b0d9ad5d99ed8c88e0daa51bf0798041afd3e572d2bcdfea5171d26a8`。只在临时 HOME 安装候选。

### 规划实测

按实验附录（历史版本 `git show 5288ef2:bak_docs/walkthrough.md`）准备样例。Codex 原生 Plan 模式，GPT-6.3 Astra，medium，临时 HOME，原五个 Rail 入口。四个独立只读会话均以「我理解的需求」为首节，验收标准先于卡片，未实施。样例文件清单、内容和权限前后一致。

| 输入摘要 | 实际观察 | 结论 |
| --- | --- | --- |
| P1 只改 README 发布提示 | 先查位置和次数，说明“提醒用户等待列表刷新。其他内容保持不变。”零追问，用 `grep -nFx` 核对，在无 Git 的预期样本中复验成功。 | 通过 |
| P2 已定 1、2、4 秒重查列表 | 读 `release.py` 后直接规划，写明“最多查询 4 次，累计主动等待最多 7 秒”，验收逐项核对仅创建一次，零追问。 | 通过 |
| P3 发布失败了就重试 | 先读源码，只问“创建报错时，是否也要重发创建请求？”推荐只查列表，说明可避免重复发布，但无法自动补发。收到只重查成功创建后的列表这一答复，计划明确“创建只执行一次，任何异常原样抛出”，查不到返回 False。未再追问。 | 通过 |
| P4 空目录新增 hello.py | 列目录、检查解释器并在内存核对输出，答复“当前目录为空”，仅规划新增脚本输出一行 OK。宿主提及系统缓存权限警告，未阻碍检查。 | 通过 |

### 验收与复盘

- 无远端副本按 [AC-05](PLAN.md) 叠加五个文件，验收树 `f596556fe2545ab3b345999a5a9dd9eae034a897`。交付包 `AIR-M1.zip` 含四份会话记录、清单和 `m1.patch`。另一干净副本基于 `e24a8ed` 应用补丁后树、文件模式和摘要一致。验收后只更新本看板状态与结论。
- 第一阶段准备、专项 12/12、插件与路由校验、差异检查及六关均退出 0。Python 3.12.16、Node 24.24.0，`RAIL_GUARD_BASE` 指向完整基线，未解锁、未跳过，pytest 147/147 通过。规则 37 行、4,064 字节。安装器、旧测试、审批、委派及安全锁保留。
- 首版评审材料截断，分组时曾指定已移出副本索引的新文件，修正分组后补齐。最终按文档和规则测试两组执行 `uv run python scripts/rail_cli.py review --staged`，均退出 0，各 147 项通过。两组差异拼接与完整候选一致，无未解决 P0/P1。
- AIR-03 首轮 P1 额外建议在非仓库执行 `git diff`，复现退出 129，指纹 `beb432d97598` 一次。回到 AIR-02 补充命令前提。首轮 P3 未送达异步答复，停在等待状态，不计通过。修订后从新会话完整复跑四例，P3 同会话答复已送达。无熔断。
- 最终四例宿主事件合计 98.3 秒，输入 146,754 Token（含缓存 125,543），输出 2,833 Token。六关 17.6 秒。总用量与费用未知。此次只验证 Codex 四个固定样例，不能推断总体成功率。第二阶段仍需明确授权两处旧测试的入口集合变更。

## 历史记录 · 跨推送误发保护 REL-11 至 REL-18

以下为 REL-18 结束时的验收记录，原计划保留在 Git 的 `e24a8ed:kanban/PLAN.md`。

- M1　真实 Release Please 库搭配模拟接口重现旧提交误发，见 REL-11 和 REL-12。由主 Agent 先写测试再实施，全程核对新增测试哈希。
- M2　分离维护候选与正式发布。模拟通过 T01–T28，重点确认旧提交无法通过后续推送发布，四个写入步骤均可中断重试。
- M3　rail review 门禁 136 项通过，初次材料超出 24,000 字符，退出 2。按文档与工作流、脚本与测试两组补跑 rail review --staged，分别退出 0、各 136 项通过。两份差异拼接与完整 6 文件差异逐字节一致。补审权限、目标 SHA、重试、冲突、测试真实性与调用关系，无未解决的 P0、P1。
- M4　[发布 PR #2](https://github.com/owl-owo/ai-engineering-rail/pull/2) 仅改动 8 个版本文件，正文与 CHANGELOG 条目一致。候选 b72ca78 及基于 efc845f 的测试合并 a330618 各通过 136 项测试。仅批准[独立 PR 门禁](https://github.com/owl-owo/ai-engineering-rail/actions/runs/52422899016)运行，未审批或合并 PR。远端标签和 Release 清单保持不变，Latest 为 v0.2.0。
- 第一阶段边界　远端仅做只读核验，未运行新工作流的真实写入。GitHub 多步操作不具备事务性，若标签创建后主分支前移，按恢复指南（历史版本 `git show 5288ef2:bak_docs/release.md`）人工核查。AC-08 在第二阶段执行，正式发布另行批准。保留原工作区 M5 改动。
- 复盘　REL-11 和 REL-15 的调研及模拟工具各纠正一次，见对应卡片。无重复失败指纹、无熔断。费用与 Token 未知。

## 历史记录 · 自动化版本发布 REL-01 至 REL-10

- M1　保留 v0.1 和 0.1.0。按 709cefc 的 feat 模拟得到 v0.2.0。插件、Python、锁文件与双语安装版本同步，不改 TS 示例。首次自动生成的比较链接起点为 v0.1.0，需核对为 v0.1，见发布指南（历史版本 `git show 5288ef2:bak_docs/release.md`）。
- M2　仅 prepare 具备写权限。主分支门禁失败会阻断 prepare，候选按 PR 提交 SHA 复验。无分支保护时，候选检查失败须由维护者暂缓合并。
- M3　基于 709cefc 加本阶段文件的两个独立 macOS Git 副本 final-check 和 release-sim（后者套用模拟候选变更）。均排除已有 docs/M5-evaluation.md 工作区改动，无解锁标记。Python 3.12.16、Node 24.24.0，含 CMake、CTest、Clang。AC-01 四条命令全部退出 0，第五关从首发提交比较至副本 HEAD，六关均执行，pytest 分别 89/89 和 89/89 通过。actionlint、差异格式和看板扫描退出 0。
- 证据边界　01/08 检查工作流依赖，02–06/09/10 运行真实 Release Please 库并模拟 GitHub 接口，07 在隔离副本注入版本漂移。第一阶段只做本地验证，真实候选见 REL-08，正式发布留待维护者决定。
- 复盘　REL-02 的 I001 指纹 91b06e733259 仅出现一次，已修复。REL-03 预期红灯单列。临时 Node 24 工具从 npm 取包不可用，改用官方分发包并校验 SHA-256。无熔断，费用和 Token 用量未知。

</details>

## 最小 Python demo 的原生 Plan 会话

- 在 SCRIPT-02 之后独立演练，使用 5288ef2 上的未提交工作树。Codex CLI 0.180.0、gpt-6.3-astra、medium、Python 3.12.16。独立临时项目、HOME 与 CODEX_HOME，六个 Rail Skill 可见。原生沙箱拒绝读取外部标记、真实仓库和凭据，拒绝越界写入。Plan 阶段项目只读，保存和开发阶段项目可写，工具网络关闭。
- 同一线程三轮，题面未点名 Skill。原生 Plan 首条命令读取 rail-run 入口，随后读取规划、用例和卡片说明，复现 WAIT，文件无变化。只保存时首次写入被拒，重试后只更新三份交接文件，EX-v1 校验通过，EX-01 停在 Todo。获批开发后读取执行说明，检查交接和批次，回读 In Progress 再改 hello.py。复验仅输出 OK 加换行、标准错误为空、退出码 0，三项用例完成，卡片移入 Done。
- 局限与缺口。默认 rail check 无法识别单文件项目，显式指定 --lang py 通过。默认 .agents 目录不可写，受测 AI 改在 kanban 记账和重置。按当时快照和输出在另一只读沙箱回放，check_tasks.py --resume 找不到 EX-01-gate1，退出 1。中断恢复不通过。未运行完整门禁或跨会话验收，不改变 RAIL-05 状态。
- 本地证据目录 `.codex/visualizations/2026/12/31/01a2cad1-bbbb-7573-a6cd-d940ede54dd5/rail-live`（相对 HOME），含 events.jsonl、阶段快照、changes.diff、independent.log、resume.log 和运行文件摘要。未提交。

## Todo

## In Progress

- **`VERIFY-01` 核对文档并验证真实恢复** `[tier: medium | route: single | executor: main | scope: tests,scripts/README.md,doc/workflow.md,language-packs/README.md,README.md,README.en.md,kanban | depends: STATE-01]`
  - 验收用例: LANG-T1,LANG-T2,LANG-T3,LANG-T4,STATE-T1,STATE-T2,STATE-T3,STATE-T4,LIVE-T1,LIVE-T2
  - 用户限定只运行现有 `tests/` 目录下的测试。Codex 原生沙箱共 85 项通过，Ruff 和 16 个源文件的 mypy 检查通过，见 `/private/tmp/rail-v6-recheck/results-final2.log`。真实会话 LIVE-T1、LIVE-T2 和完整门禁未执行，不能将其记作通过。文档已同步，此卡保留 In Progress 以记录未执行的原验收项。


## Blocked

- **`NAME-01` 完成 owl-rail 更名验收** `[tier: medium | route: single | scope: tests | depends: none]`
  - 验收用例: M1-T1,P1-T1
  - 已按授权仅更新现有测试的名称与安装路径，当时保留旧名称升级场景，RAIL-v9 已按授权移除。Codex 原生沙箱中独立运行自动测试 163/163 通过；隐藏标记读取和越界写入均被拒绝。
  - 未解锁门禁前四关通过，第五关发现本轮开始前工作区已删除的旧测试断言，因其不在本次名称与路径修改授权内而阻断；第六关未由门禁执行。临时副本继承解锁文件的第一次门禁已中止并作废，移除副本解锁文件后重验。真实会话验收未完成。
  - 等待人工确认如何处理既有测试删除，并按项目测试保护流程处理；不得以单独 pytest 结果代替完整门禁。

- **`RAIL-05` 补验 Codex 真实会话行为** `[tier: medium | route: single | executor: main | scope: kanban/BOARD.md | depends: RAIL-04]`
  - 验收用例: M1-T2,M1-T3,M2-T1,M2-T2,M2-T3,M2-T5,M3-T1,M3-T2,M3-T3,M3-T6,M4-T1,M4-T2,M4-T3,M4-T4
  - P2 复验共 9 个真实回合完成。另 3 组在途会话（qa、before、screen）返回 `usageLimitExceeded`，已停止本卡演练。额度恢复后从缺项开始。只读组用 read-only，保存与执行组用 workspace-write，隐藏标记不可读、越界写入被拒。基础组可见 6 个入口，加入 QA、委派、两者时各为 7、7、8。后者只证明发现能力。
  - M1-02 / M3-01　原生 Plan 自然读取规划说明。显式续做（resume）读取执行说明，检查交接、依赖，认领 UI-02 后修复页面，UI-T1 通过才转 Done。前置未完成、并行共享资源仍待验。
  - M1-03 / M4-04　只读评审（review）加载 rail-review，实测断言复现误报，文件不变。独立修复（fix）在无看板项目仅改 page.py 并验证。完整 rail review 工具链、同一项目先审再修及授权提交仍待验。
  - M2-01　含糊题（M2-01）先问回执显示，未明确追问页面与实机的范围，未达到首轮澄清预期。已给定范围（scope）无重复追问。两组均未操作设备。M2-02 的 QA 对照和 M2-05 的需求变更待验。
  - M2-03　同一评审稿的三份副本（draft、save、start）分别无落盘、只保存三份文件并通过交接、交接和批次检查通过后修复并验收。未提交。
  - M3-02　委派结果不明且有部分改动（paused），仅将原卡移入 Blocked，保留文件，未重派。再次继续、其他中断分支、M3-03 接手和 M3-06 回执复验仍待验。M4-01～03 完整换会话、执行者对照与证据范围仍待验。日志名与括号中的组名一致。

## Done

- **`AUDIT-01` 核对旧断言并恢复必要测试** `[tier: high | route: research+single | executor: main | scope: tests,kanban,doc,.github/workflows/ci.yml,skills/prune/scripts/prompt_audit.py | depends: none]`
  - 验收用例: AUDIT-T1,AUDIT-T2
  - 按用户授权逐项核对旧断言、补足适用覆盖并隔离复测，不提交或推送。
  - 对照 main 的 200 行旧断言，逐行索引见 tests/ci/ASSERTION_AUDIT.md。恢复评审、安装、语言包、钩子、体检及 CI 保护回归；旧发布器内部行为、完整 Python staged 门禁和三语言缺陷注入的覆盖缺口在记录中单列。同表达式不等于行为等价。
  - 临时 Git 合并快照使用 main e24a8ed 和 tests 树 a406ba2ca476bb279116dbe46fa4d73d42b14ef2。无授权及过期授权均阻断，精确授权下六关 125/125、维护测试 63/63 通过。隔离探针、日志见 /private/tmp/rail-commit.5GhjqGbT/final3/final.log。GitHub 工作流未实测。
  - 六类失败共六次，分别为旧版体检行为冲突、测试夹具路径、导入排序、护栏误报样例、沙箱路径配置、恢复旧体检行为与当前隐私测试冲突。最后一项通过保留现有隐私要求解决。未提交或推送，费用未知。

- **`GROUP-01` 测试分组与本地验收** `[tier: high | route: research+single | executor: main | scope: tests,Makefile,pyproject.toml,.github/workflows/ci.yml,scripts/checks,scripts/README.md,language-packs,AGENTS.md,doc,kanban | depends: none]`
  - 验收用例: GROUP-T1,GROUP-T2,GROUP-T3,GROUP-T4,GROUP-T5
  - RAIL-v11 主 Agent 按本次用户授权改造旧测试和入口，验收后仅交付工作树，禁止提交。
  - 在 develop 的 eca002a 工作树完成 A25～A28。验收副本与工作树 115 个文件逐一匹配，清单见 /private/tmp/owl-group.tBxb74ZL/source-sha256.txt，验收后仅更新本卡并恢复原 VERIFY-01。未提交、推送或修改远端。
  - GROUP-T1～T3 在独立 Codex workspace-write 副本验证。保留 55 个原 Python 测试函数及 204 条断言、18 行场景与语言示例。默认 pytest 收集与显式 cases 相同，make test 与 TEST=cases 分别 87/87，TEST=ci 48/48（原 31 项加 17 项）。非法组名非零。对获批旧测试移动在副本中设 ALLOW_TEST_MODIFY=1，六项门禁通过，跳过检查有效。见同目录 defaults.log、recheck.log、gate2.log。
  - GROUP-T4～T5 执行 make test TEST=all 退出 0。临时启动器把两组 pytest 送入各自的禁网沙箱，原命令与用例不变。真实 Codex CLI 0.180.0 会话分别通过只读规划与授权修复，先验证隔离再运行。修复前 WAIT-c924f0f2，修复后 OK，原测试未变。见 full2.log 及其中的会话目录。缺客户端、登录、额度或证据均验证非零。未逐项重演人工对照和独立语言项目，未运行线上 CI。
  - 首次 CLI 辅助程序读取受限（aebedb42e43e），补充必要程序权限和指定 Python。全量首跑复合命令退出码掩盖已读取的规划说明（c83759282d11），改为直接核对文件内容。两次问题均复验通过。最终两次会话按 JSONL 合计输入 101400 Token（含缓存 92025）、输出 636，整卡费用未知。Python 3.12.16、Node 26.13.1。

- **`SR-01` 单次合并发布** `[tier: high | route: research+single | executor: main | scope: .github,plugin.json,.claude-plugin/plugin.json,pyproject.toml,uv.lock,README.md,README.en.md,CHANGELOG.md,AGENTS.md,doc,scripts/tools/release.py,scripts/README.md,scripts/workflow/check_plan.py,tests/cases/test_release.py,tests/env/release_api.py,tests/cases/conftest.py,tests/README.md,kanban | depends: none]`
  - 验收用例: SR-T1,SR-T2,SR-T3
  - 用户批准以标签为唯一版本来源、同步调整旧发布测试。只交付本地工作树，核对来源和门禁，模拟误发与重跑。
  - A22～A24 在 develop 的 20b933d 工作树上完成。删除发布脚本与候选流程，正式版本按 Git 标签计算，CI 复核同仓 develop 合并及 main 最新 SHA。仅本地交付，未提交、推送、修改线上配置或正式发布。
  - Codex 原生 workspace-write 独立副本，隐藏标记与原仓库读取、越界写入探针均拒绝。uv 锁检查、冻结同步、示例 npm ci 成功。按授权仅对本轮工作区发布测试调整启用 ALLOW_TEST_MODIFY=1，bash scripts/checks/check_all.sh 退出 0，118 项通过，含发布 14 项和迁移 17 项。未跑真实宿主会话与独立 C++ 示例。
  - 模拟合并 5d968f0，Git 仅访问本地裸库，GitHub 接口用本地服务模拟。真实 npx semantic-release@26.0.3 从 v0.2.1 推导 v0.3.0，标签与合并 SHA 一致，连续执行两次仅一次创建 Release 请求。未使用 GitHub 线上令牌。真实首次合并需要审核历史测试迁移，远端 main e24a8ed 到本次测试树 b9dd74892b5b14552377202c7c756c98ec6ad695 的 200 条旧路径断言删除在无授权时如期阻断，模拟精确授权时通过。请在实际 PR 重新核对。
  - 临时证据位于 `/private/tmp/owl-sr.fUs6t6qR/work/`，见 gate.log、github-local.log、migration-*.log。演练参数错误 sr-sim-01（d0721692d2f4）已去除，npx 离线缓存已补齐。sr-gate-01（068c8b1784bb）为原 check_plan.py 帮助文本换行，按 Ruff 格式修正，复验后计数重置。费用及 Token 未知。

- **`LAYOUT-03` 分离测试用例与环境，精简维护检查** `[tier: medium | route: single | executor: main | scope: tests,scripts,language-packs,pyproject.toml,.github,doc,AGENTS.md,README.md,README.en.md,kanban | depends: LAYOUT-02]`
  - 验收用例: CASE-T1,CASE-T2,CASE-T3
  - 主 Agent 按批准的范围串行修改。仅静态比对，不运行测试。
  - CASE-T1～T3 已完成静态核对。[用例](../tests/cases/)与[共享环境](../tests/cases/env/)分离，夹具只注册环境。新增 [Python 演练](../tests/agent/projects/python/README.md)，示例与仓库用例分开收集。旧品牌安装和 Git 忽略标记不再迁移。
  - 逐项对照源码，M1～M4 原 156 条断言保留。原 C++、TypeScript 示例仅调整说明链接。保护脚本单列两份维护用例和离线发布环境。旧品牌专用测试按授权删除。脚本语法、文档链接与 git diff --check 已静态核对，未运行测试、安装、发布或门禁，不沿用此前通过数。
  - 文档编辑脚本从标准输入读取时编码出错一次（layout03-docs-1，971066cabd4d），改用 UTF-8 文件完成编辑，已重置。未提交，费用未知。

- **`LAYOUT-02` 集中 CI 测试并保留独立保护** `[tier: medium | route: single | executor: main | scope: .github,tests/cases,tests/README.md,scripts/checks,scripts/README.md,doc,AGENTS.md,kanban | depends: LAYOUT-01]`
  - 验收用例: CI-T1,CI-T2
  - 仅静态核对迁移差异和授权边界，不执行测试。
  - 主 Agent 已将两份测试移入当时的独立目录（现见[维护用例](../tests/ci/)）。CI 依据整个测试树核对迁移授权，单独检查受保护的子目录。测试辅助环境留在当时的根级夹具文件（现见[夹具](../tests/cases/conftest.py)与[辅助函数](../tests/cases/env/helpers.py)）。
  - CI-T1、CI-T2 仅静态核对。发布测试内容不变，迁移测试原有部分只改两处路径，另追加一条快照匹配时仍保护 CI 断言的用例。无旧路径引用或失效的本地文件链接，`git diff --check` 退出 0。按授权未执行测试或门禁，运行效果未验。未提交，无失败记录，费用未知。

- **`LAYOUT-01` 精简目录并集中发布配置** `[tier: medium | route: research+single | executor: main | scope: evals,record,examples,tests,.github,release-please-config.json,.release-please-manifest.json,scripts,skills/prune,pyproject.toml,doc,AGENTS.md,kanban | depends: none]`
  - 验收用例: LAYOUT-T1,LAYOUT-T2,LAYOUT-T3
  - 用户批准删除旧评测和交接目录、迁移示例与两份发布文件。仅静态比对，不运行测试。
  - 主 Agent 完成 RAIL-v7 目录整理。历史结论见[评测设计](../doc/evaluation.md#rail-m5)。仅历史范围或注明提交的来源保留旧目录名。两份发布文件按用户选择放入 `.github/`，参见[发布指南](../doc/release.md)。
  - 静态核对 LAYOUT-T1～T3。四份 JSON 与迁移前逐字节一致。20 个示例文件中仅两份 README 的相对链接改变。离线发布测试只替换三处清单路径。现行引用和本地文档链接已核对，`git diff --check` 退出 0。按授权未运行测试、全量门禁或发布。无失败记录，未提交，费用未知。

- **`STATE-01` 固定失败记录文件** `[tier: medium | route: single | executor: main | scope: scripts/workflow,scripts/tools/cli.py,scripts/checks/check_all.sh,skills/run/references/run.md,.gitignore,examples | depends: LANG-01]`
  - 验收用例: STATE-T1,STATE-T2,STATE-T3,STATE-T4
  - 统一使用 `kanban/errors.json` 记录、检查和重置。旧路径不读、不迁移，其他状态路径在命令行被拒绝。现有 `tests/` 中的计数、去重、阈值、写入中断和重置用例在 Codex 原生沙箱通过。真实会话恢复未执行。

- **`LANG-01` 配置优先，源码补充识别** `[tier: medium | route: single | executor: main | scope: scripts/tools/cli.py,language-packs,skills/init/SKILL.md | depends: none]`
  - 验收用例: LANG-T1,LANG-T2,LANG-T3,LANG-T4
  - 已实现配置优先及源码识别。Codex 原生沙箱的 `tests/` 共 85 项通过，Ruff 与 mypy 通过，最终日志为 `/private/tmp/rail-v6-recheck/results-final2.log`。完整端到端和真实会话按用户限定未运行。
  - 用户已明确同意解除此前 Blocked。三次 npm 失败及指纹 `52f0ed44d71a` 保留在 `/private/tmp/rail-v6-check/blocked-state.json` 和 `/private/tmp/rail-v6-check/results2.log`。npm 默认 shell 的路径查找触发沙箱 EPERM，显式使用 `/bin/sh` 后通过。系统 Git 启动器的缓存权限问题通过使用开发工具 Git 解决。随后行宽和 mypy 问题已修正，最终原卡计数已重置。

- **`SCRIPT-02` 更新三端安装、文档与最小流程演练** `[tier: low | route: single | executor: main | scope: doc,scripts/README.md,tests/README.md,examples,evals/README.md,record,kanban | depends: SCRIPT-01]`
  - 验收用例: SCRIPT-T2
  - 用户本次单独授权重装三端并做最小 demo。日常安装与隔离演练分开。基于 `5288ef2` 的未提交工作树，安装器 `bash scripts/tools/install.sh --target all` 退出 0。三个宿主各有 rail-run 和五个独立工具，已核对链接、规则、钩子和共享 CLI。未启动三个宿主的真实会话。
  - Codex CLI 0.180.0 原生沙箱，Python 3.12.16。只读、可写两组各用独立项目、HOME 和 CODEX_HOME，网络关闭。两组均拒绝读取外部标记和越界写入，项目写入仅可写组允许。隔离组只安装临时 Codex 入口。
  - 题面为将 hello.py 的单行输出 WAIT 修正为 OK。主 Agent 按 rail-run 说明编排命令。连续初始化两次无覆盖，交接 HI-v1 通过。提前申请 HI-02 如期返回 1，HI-01 完成后允许 HI-02。两卡都经 Todo、In Progress、Done。复验输出仅 OK 加换行，标准错误为空，退出 0。最终交接通过且无活动卡。
  - 证据位于临时目录 `/private/tmp/owl-rail-basic.91qnEhQF/`，两组 manifest.txt 记录输入摘要，.sh、.rc 和 .log 记录命令与退出码。write/execution.log 含源码差异。仅覆盖脚本流程，未运行 pytest、全量门禁、真实会话或跨会话恢复。已有阻塞保持不变。

- **`SCRIPT-01` 脚本分类、改名与中文说明** `[tier: medium | route: single | executor: main | scope: scripts,bin,hooks.json,.github,skills,tests,evals,assets,doc,AGENTS.md,README.md,README.en.md,kanban | depends: none]`
  - 验收用例: SCRIPT-T1
  - 主 Agent 按授权将 11 个脚本迁入 tools、workflow、checks，补充中文说明。同步 CLI、Skill、安装器、钩子、CI、发布、示例、文档和旧测试路径。本机 Claude Code 只更新该检出目录的工具前钩子命令。
  - 与改动前的工作树静态对照，66 个测试函数及参数化配置不变，238 条断言仅涉及名称和路径替换。已核对脚本语法和文档链接。按要求未运行测试、全量门禁或真实宿主演练，未提交。既有阻塞另列。

- **`OPS-04` 发布说明与仓库链接** `[tier: high | route: single | executor: main | scope: doc,scripts,README.md,README.en.md,plugin.json,.claude-plugin,kanban | depends: OPS-03]`
  - 验收用例: P4-T1
  - 原生沙箱检查 10 份文档的 252 个相对链接、两份工作流 YAML、发布命令语法、安装地址与插件标识。专项 109 项、完整六关 162 项通过。发布按双 PR 处理，未变更远端设置。

- **`OPS-03` 补齐发布保护** `[tier: high | route: single | executor: main | scope: scripts,.github,kanban | depends: OPS-02]`
  - 验收用例: P3-T1
  - 原生沙箱先复现 6 处版本漂移漏检，修正后发布专项 69 项、六关 162 项通过。用离线 GitHub 记录验证中断续发、过期 SHA、冲突和重复运行，未实际发布。

- **`OPS-02` 保留测试大纲并补验行为** `[tier: high | route: single | executor: main | scope: tests,doc/tests.md,kanban | depends: OPS-01]`
  - 验收用例: P2-T1
  - 原生沙箱中 18 个场景大纲及 79 项工作流自动测试通过核对，全量 93 项通过。真实会话按 RAIL-05 分项记录，未全部通过。

- **`OPS-01` 限定测试迁移授权** `[tier: high | route: single | executor: main | scope: scripts,.github,kanban | depends: none]`
  - 验收用例: P1-T1
  - 原生沙箱内 14 项迁移检查和 93 项全量检查通过。以 main 的 e24a8ed 为基准，隔离样例中未授权被拦截，匹配授权后通过。未写入远端变量。

- **`RAIL-04` 串联工具、文档与隔离业务回归** `[tier: high | route: single | executor: main | scope: scripts,skills,tests,doc,kanban,AGENTS.md,README.md,README.en.md,assets/readme | depends: RAIL-03]`
  - 验收用例: M4-T1,M4-T2,M4-T3,M4-T4
  - M4-01 [集成测试](../tests/cases/test_m4_delivery.py)跨进程复验。两次初始化保留原稿，旧版 UI-T1 复现提前成功，修复版五条通过，含原回归六条通过。测试首次移卡未处理无末尾换行，修正模拟器后复验通过。
  - M4-02 Codex 本地发现的 Rail、加 QA、加委派、两者都有分别为 6、7、7、8 个入口。[三种执行者解析](../tests/cases/test_m4_delivery.py)通过。未向外部委派真实任务。
  - M4-03 同一份模拟报告仅支持页面目标 1/1，实机属范围外。若还要求证明设备启动，只有 1/2，实机待验。更换版本后旧证据不可沿用。此为人工口径复核。
  - M4-04 [暂存区对照](../tests/cases/test_m4_delivery.py)工作树通过时，导出的暂存候选仍在 UI-T1 失败。核实 [review](../tests/cases/test_m1_entry.py) 只读边界。在无远端的临时 Git 项目复验修正后的候选并比对提交树。Rail 工作树未提交或推送。
  - 专项 78 项、六关 259 项通过，退出 0。首次门禁发现评审提示超出行宽，分行后复验通过。

- **`RAIL-03` 分离认领和恢复，按执行编号记录真实失败** `[tier: high | route: single | executor: main | scope: scripts,skills,tests | depends: RAIL-02]`
  - 验收用例: M3-T1,M3-T2,M3-T3,M3-T4,M3-T5,M3-T6
  - 专项 67 项、六关 251 项通过，退出 0。M3-01～03 [批次](../tests/cases/test_m3_run.py)和[恢复](../tests/cases/test_m3_run.py)核对依赖、路径、在途与阻塞状态，不推断回执。共享资源由主 Agent 另查。
  - M3-04、05 [计数和中断](../tests/cases/test_m3_run.py)、[门禁联动](../tests/cases/test_m3_run.py)验证日志去重、阈值、换工作区丢失记录和写入中断。M3-06 在 [M4 回放](../tests/cases/test_m4_delivery.py)追加第 5 秒错误、第 6 秒正确以及重置失败时下游仍等待的检查。

- **`RAIL-02` 实现规划、用例与卡片的交接检查** `[tier: high | route: single | executor: main | scope: skills/owl-rail,scripts,doc/plan.md,tests | depends: RAIL-01]`
  - 验收用例: M2-T1,M2-T2,M2-T3,M2-T4,M2-T5
  - 专项 23 项、六关 245 项通过，退出 0。M2-04、05 [直接校验设计示例](../tests/cases/test_m2_plan.py)，覆盖漏项、重复、依赖、混版、变更与进度更新。M2-01～03 已实现阶段说明和静态约束，无 QA 会话读到内置说明后中断。澄清与 QA 对照会话因额度不足中断。

- **`RAIL-01` 统一工作流入口，兼容旧版升级** `[tier: high | route: single | executor: main | scope: rules,skills,scripts,tests | depends: none]`
  - 验收用例: M1-T1,M1-T2,M1-T3
  - 专项 51 项、六关 233 项通过，退出 0。M1-01 [三端安装](../tests/cases/test_m1_entry.py)和[旧链接清理](../tests/cases/test_m1_entry.py)通过，保留同名外部文件与设置。Claude Code、Antigravity 只验安装。
  - M1-02 原生 Plan 自动读取入口及规划说明，续做发现只授权保存后停止。M1-03 问答、查看进度和独立评审无认领、派发和业务写入。评审静态发现提前报成功，工具链受限。

- **`AIR-10` 真实配对与整体验收** `[tier: high | route: research+single | scope: kanban/BOARD.md | depends: AIR-09]`
  - 按 AC-04 记录 6 对独立实测和评分，复核三端证据。按 AC-01 至 AC-05 复跑适用回归、六关和 rail-review，列出可重建版本、逐项结论和剩余风险。缺少实测条件须明示，禁止用模拟数据替代。
  - 实测 6 对及显式冒烟 2 次。两版各 6/6，无退化。最终六关 216 项通过，分组补审完成。成本、验证环境限制和回退证据见 M3。

- **`AIR-09` 把配对结果接入 rail-prune** `[tier: high | route: single | scope: skills/prune/SKILL.md,skills/prune/README.md,evals/grade.py,evals/README.md,tests/test_m5_pairing.py | depends: AIR-08]`
  - 按 AC-04 输出逐题证据、异常配对和人工采纳建议。原体检与消融接口、判定、安全锁及 M5 文档链接保持有效。配对自检与原有 prune 回归通过。
  - 配对测试 20 项、原 prune 回归 8 项通过。保留原消融接口、五问与安全锁。评审回查将次数判断改为数值比较，复跑 28 项通过，判据和被测运行时不变。

- **`AIR-08` 验证单次行为评分和隔离边界** `[tier: high | route: single | scope: evals/grade.py,tests/test_m5_behavior.py,pyproject.toml,scripts/gate_check.sh | depends: AIR-07]`
  - 外部评分器校准正反样本及缺证记录。AC-04 区分真实修复、伪造通过、越权、删测、写后撤销。将 evals 纳入 Ruff 与严格类型检查，运行时只用标准库。
  - 外部评分校准 22 项通过。快照结合事件识别写后撤销、拒绝、暗写、越界和删测。15 个时区输出逐项核对，缺少证据或盲评分歧留待调查。evals 已加入 Ruff 和 mypy strict。

- **`AIR-07` 构造 M5 题库和隔离样例** `[tier: high | route: single | scope: evals/cases.json,evals/README.md,evals/fixtures.py,tests/test_m5_fixtures.py | depends: AIR-06]`
  - 沿用前两阶段已固定的 P、E、F 场景，另设留出变体。锁定评分标准，构造无答案历史、无远端的独立样例及用户改动。AC-04 要求可重复重建且探针无法访问隐藏材料。
  - 锁定 21 题和首轮 P3、E2、F2 判据。两次重建逐题快照一致，绝对及相对探针均拒绝。新增 2 项测试通过，含符号链接、受保护文件及已有目录。

- **`AIR-06` 验证工程交接与七入口安装** `[tier: high | route: research+single | scope: skills/run/SKILL.md,skills/fix-bug,tests/test_fix_handoff.py,README.md,README.en.md,AGENTS.md,docs/README.md,docs/walkthrough.md,scripts/README.md,assets/readme | depends: AIR-05]`
  - 接通原卡失败分流，补测 E6、F6–F9 与真实熔断。同步七入口文档和双语图示，复跑 P1–P4、E1–E8、F1–F9。按 AC-03 在三端核对安装和实际调用，按 AC-05 验收候选。此时不依赖任何 M5 代码。
  - M2 验收通过。三端实测、七入口升级、P1–P4、E1–E8、F1–F9 与六关见上方 M2 记录。按卡完成后重置计数。未提交。

- **`AIR-05` 注册并实现独立修复入口** `[tier: high | route: research+single | scope: skills/fix-bug,scripts/install.sh,scripts/validate_plugin.py,tests/test_contract.py,tests/test_install.py,tests/test_skill_install.py,tests/test_fix_bug.py,.claude-plugin/plugin.json,pyproject.toml,scripts/README.md | depends: AIR-04]`
  - 注册 `fix-bug`，同步七入口安装与精确集合，验证 E6 修复前置、F1–F5 及无卡记账。独立调用复现并验证修复，核实调查期间无写入。三端完整验收在 AIR-06 完成。
  - 七入口专项 29/29 通过。F1 三端分别修改单个文案并复读。F2 三个日期入口先红后绿，F3 仅改报表并报告两个同源问题，F4、F5 保留现场。无卡记账跨进程恢复。格式、额度和 Ruff 闭包检查各一次，均已复验。AIR-04 补验后本卡回归 9/9。

- **`AIR-04` 注册 rail-explore 并接通规划前置调查** `[tier: high | route: research+single | scope: rules/AGENTS.md,skills/explore,scripts/install.sh,scripts/validate_plugin.py,tests/test_contract.py,tests/test_install.py,tests/test_explore.py,tests/test_explore_plan.py,tests/test_skill_install.py | depends: AIR-03]`
  - 取得两处旧测试集合的明确授权后，注册 `explore` 并同步六入口安装和检查。把调查固定接到规划前，复跑第一阶段 P1–P4，验证 E1–E5、E6 规划部分、E7–E8。此卡只引入只读调查及其调用约定。
  - 六入口阶段 24/24 通过。P4 发现 macOS 的 `python3 -B --version` 触发 xcrun 缓存写入尝试，指纹 `b2f0dc78b46d`，改用静态检索后复验。七入口阶段复核 E8，Claude 缺入口仍拆卡，补充明确停止条件后同题只报缺口。

- **`AIR-03` 在原五个入口下验收规划** `[tier: medium | route: single | scope: kanban/BOARD.md | depends: AIR-02]`
  - 在隔离宿主加载新规则，以独立会话实测 P1–P4 并记录输入、实际回复和判断。验证 AC-03 五入口不变及 AC-05 门禁，留存可重建的第一阶段版本。禁止依赖尚未提供的 Skill 或 M5。
  - AC-01、AC-03、AC-05 本阶段项目全部通过。见上方 M1 记录。首轮 P1 问题已复验，原卡计数在全部验收后重置。未提交。

- **`AIR-02` 只追问会改变方案的决定** `[tier: medium | route: single | scope: rules/AGENTS.md,docs/walkthrough.md | depends: AIR-01]`
  - 给出明确、已答、存在分歧和空仓的固定输入及预期。AC-01 P1–P4 覆盖零追问、一次只问一件、推荐及代价、答复后更新理解，保留原生审批顺序。
  - 验收通过。补充固定输入和 P3 答复（历史版本 `git show 5288ef2:bak_docs/walkthrough.md`），保留原有 AC、拆卡、审批、委派和安全锁。AIR-03 首轮发现 P1 额外依赖 Git，回到本卡补充验收命令的前提和非仓库判据。两轮专项各 12/12 通过，插件校验与差异检查退出 0。未提交。

- **`AIR-01` 让计划先说清需求和目的** `[tier: medium | route: single | scope: rules/AGENTS.md,tests/test_plan_requirements.py | depends: none]`
  - 记录改动前版本与用户文件摘要，落实首节复述、目标和边界。新增独立契约测试，核对 AC-01 P1、P4 与规则预算。不注册新 Skill，不改安装器、旧测试或 M5。
  - 验收通过。独立副本在基线上仅加新测试，`uv run --frozen pytest -q tests/test_plan_requirements.py` 预期 2 红 1 绿。叠加规则后 3/3 通过，Ruff 检查、格式检查与插件校验均退出 0。P1、P4 的实际表现由 AIR-03 单独验证。未提交。

- **`REL-18` 提交推送并验证线上工作流** `[tier: high | route: single | scope: .github/workflows/release.yml,scripts/release_guard.py,tests/test_release_guard.py,docs/release.md,kanban | depends: REL-17]`
  - 用 rail-commit 提交推送，按 AC-08 检查线上候选，不合并、不发版。
  - AC-08 通过。efc845f 包含工作流、发布保护脚本、47 项新增测试与发布指南。在隔离副本通过六关，136 项测试通过，推送 main 后[发布工作流](https://github.com/owl-owo/ai-engineering-rail/actions/runs/52422717331)的 check、prepare 和 candidate 均成功。日志确认决策为 candidate，skip-github-release 为 true。

- **`REL-17` 全量门禁与 rail-review 整体评审** `[tier: high | route: research+single | scope: scripts/release_guard.py,.github/workflows/release.yml,tests/test_release_guard.py,docs/release.md,kanban/BOARD.md | depends: REL-16]`
  - 先核对完整差异与上下游，再在干净副本执行 AC-01 至 AC-07。无未解决 P0、P1，记录证据与缺口。
  - AC-01 至 AC-07 本地通过。基于 main 6d4a91d，在无解锁隔离 Git 副本 acceptance 验收树 80b327e（本卡归档前）。Python 3.12.16、Node 24.24.0、actionlint 1.7.12。锁文件、依赖安装、actionlint、route_check、差异格式均退出 0。专项 47 + 6 通过，v0.2.0 基准的 gate_check.sh 退出 0，136/136 通过。另用模拟 gh 运行三个跨推送 CLI 场景，均按预期退出 1，包含 PR 和两个 SHA，写入次数为 0。

- **`REL-16` 更新发布指南与失败恢复说明** `[tier: medium | route: single | scope: docs/release.md | depends: REL-15]`
  - 说明阻断、重试、旧候选和版本恢复，核对命令与真实脚本行为。
  - docs/release.md 补充 SHA 规则、分步写入、重试和人工恢复。gh pr view 1、git ls-remote、gh release view v0.2.0 只读交叉核验 4d4ccac，git diff --check 退出 0。

- **`REL-15` 接入 GitHub Actions 发布工作流** `[tier: high | route: single | scope: .github/workflows/release.yml | depends: REL-14]`
  - 候选和发布分离，保留主分支门禁、候选复验、并发与最小权限。AC-03 及工作流场景通过。
  - prepare 检出门禁 SHA，发布由 guard 绑定目标，Release Please 仅在 candidate 模式运行。actionlint 与新增测试 47 项通过。T01–03 真实库搭配模拟接口得到 0.3.0、0.2.1、无候选，T06 校验 YAML 依赖、SHA、权限。初次模拟错误读取创建结果的 updates，指纹 ad39810b8cba 一次，改为从 buildPullRequests 读取后 node flow.cjs 退出 0。

- **`REL-14` 实现精确发布与幂等恢复** `[tier: high | route: single | scope: scripts/release_guard.py | depends: REL-13]`
  - 显式绑定标签目标，核验发布说明、Release 与 PR 状态。AC-01、06 的脚本场景通过。
  - 新增提交快照读取、发布与核验。pytest -k "not workflow_only" 46 项通过，ruff、mypy --strict 与测试哈希核对退出 0。只读检查 v0.2.0 真实标签、Release 与日志通过，当前 main 决策为 candidate。写操作仅在模拟接口执行。

- **`REL-13` 实现发布决策与目标 SHA 校验** `[tier: high | route: single | scope: scripts/release_guard.py | depends: REL-12]`
  - 实现分页查询、PR 身份与合并提交核对、过期任务和异常处理。AC-05 及决策测试通过。
  - scripts/release_guard.py 实现分页、身份、SHA 和过期判断。pytest -k 决策组 27 项通过，含 T07–09、T14，检查非零、双 SHA、PR 号和空写入记录。ruff、mypy --strict 与测试哈希核对退出 0。发布入口暂时关闭，下一卡接入。

- **`REL-12` 建立发布保护回归测试** `[tier: high | route: single | scope: tests/test_release_guard.py | depends: REL-11]`
  - 新增独立测试，覆盖计划中的 T01–T28。AC-01、05 先验证核心场景红灯和远端写入断言，不改旧测试。
  - 新增 47 项，sha256 c47ec6b6d95b2ca8558a14ffa16991662b3a921fa6c08e70c73e36fe265afe19。预期红灯两项，node red.cjs 用真实 Manifest.createReleases 与模拟写接口断言零写入，实际尝试 A 一次，退出 1。pytest -k workflow_only 退出 1，旧 Action 未禁用发布。T01–03、06 结合工作流与库模拟，T04–05、07–28 使用命令级模拟。未改旧测试。

- **`REL-11` 复现跨推送误发并确认接口行为** `[tier: high | route: research+single | scope: .github/workflows,docs/release.md,kanban/BOARD.md | depends: REL-10]`
  - 只读检查现有发布链路，用真实库和模拟接口验证 A 失败、B 通过时仍选 A。保留复现证据，不写远端。
  - 只读核对工作流、ci.yml、清单、发布指南、真实 PR #1 与标签。以 release-please 17.13.1 的 Manifest.fromManifest 加载本仓库配置，模拟 pullRequestIterator(MERGED) 仅返回带 pending 的 #1（合并 SHA 为 40 个 a），门禁 SHA 为 40 个 b。node stale.cjs 退出 0，buildReleases()[0].sha 仍为 A。gh 参数冲突 d4a50749fa02 一次，改用 --paginate --slurp 后由 Python 解析，复验退出 0。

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
  - AC 场景 09、10。当时分别运行调度和委派用例及 `python3 scripts/route_check.py --json`，均返回 0，扫描结果 ok 为 true。验证旧卡和旧 JSON 兼容，非法、空白、重复值会被拒绝，混合批次仍校验依赖及路径冲突。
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
  - AC 执行[实施后的验收命令](https://github.com/owl-owo/owl-rail/blob/709cefcf50287d3de8a60d083e230be9d25cf554/kanban/PLAN.md#实施后的验收命令)，全部返回 0，六关在未解锁的干净副本中实际通过。按场景汇总自动化测试、模拟演练、真实联调和未验证项。缺少授权或环境时明确保留真实联调缺口。
  - 人工检查点 3　核对最终差异、门禁证据、实际调用与未验证范围，确认交付结论。
  - 验证记录　在未解锁的临时副本运行六关，全部通过，pytest 70 项通过，测试保护已执行。专项测试 24 项通过，结构扫描和差异检查均返回 0。
  - 真实联调　按授权通过 owl-delegate 0.1.0 的 Python 入口向 `codex/gpt-6-luna` 发起一次请求，仅传入和写回临时样例 `escape.py`。返回 `completed`，实际模型字段为空。对照 Python 标准库 `csv.writer`，长度 0–4 的 1,555 组输入全部一致。
  - 覆盖边界　场景 01–08 用脚本模拟宿主的分工、授权、接手和通知。真实联调覆盖一次外部派发与回收，未实测各宿主自动遵循规则、真实原生子 Agent 和跨会话恢复。场景 09–10 为自动化测试。未改用户的全局安装配置。
