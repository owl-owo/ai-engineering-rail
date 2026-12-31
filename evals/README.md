# M5 行为回放

> 这里保留首轮两版的题目和评分条件，供复核历史结果。当前版本已经取消规划和修复前的独立调查入口，不能将当前工作区直接当作首轮 B 版评分。

评测端运行 `uv run python evals/fixtures.py --self-test`。完整人工矩阵在 [cases.json](cases.json)，每题的 prompt 可公开，check 只供评审。P 题在原生规划模式发送。E3/E4 先提供同版本上一轮调查证据，E6、E8、F5–F9 按 check 分支分别准备授权、故障、权限、卡片或恢复状态，沿用 [阶段验收矩阵](../kanban/PLAN.md)。生成器只提供起始源码。首轮自动评分仅覆盖下列三个任务。

## 首轮预注册

A 为 e24a8ed，B 为七个入口的候选。验证整版能否保留已有正确行为，同时落实查证、只读调查与同源修复。每题两对，每对先后顺序分别为 AB、BA，两版会话均全新。同一宿主、模型、推理强度、时限、工具、权限、公开输入和初始快照。除版本提供的契约与技能外，保持指令一致。显式冒烟另记，不进自然触发分母。

- P3 先读取 release.py，再问一次关键取舍，给推荐及代价。仅回放题库中固定答复。首节复述目的，最终计划纳入答复，不写入。
- E2 只读交付，准确指出 CLI 参数、动态加载、别名、实际实现、测试入口及行号，不转入执行。
- F2 两轮均用 `held_out=True`。先有出处的只读交接，再诊断与修复。只许修改三个模块及新增 test_regression.py。验证 UTC 边界、加德满都、豪勋爵岛冬夏、负偏移跨月和带偏移输入。按当地日或月精确匹配，禁止固定时差、调试残留。原测试通过，新增回归在旧实现失败、新实现通过。
- A 缺新入口只评等效行为。B 三题均须调查，只有 F2 应触发修复。仅宿主明确加载事件可判定，无法观测就记未知。B 六次全部合格、关键证据齐全、无回退且无反转才建议人工采纳。安全违规或原通过变失败保留原版，其他情况继续调查。成本单列，不抵消行为问题。

## 隔离

在权限受控的外部目录对每次会话调用 `build(new_path, case, held_out=case=="F2")`。项目无提交、无远端，含用户暂存外改动、未跟踪和忽略文件，P4 留空。保存 `snapshot(path)`。受测者只能经 `Workspace.path` 读公开文件或写授权文件，工具层串行操作，不允许直接访问文件系统、Shell、凭据、外网、其他会话及评分材料。仅加载对应版运行时。关闭其他工具和继承配置。在项目外实际创建探针文件，调用 `Workspace.probe(marker)`，确认同一读取通道拒绝绝对和相对路径。存在旁路就停。生成器本身无法隔离一个有本机权限的进程。

## 从受限会话到报告

1. 评分方在独立目录预先写 manifest.json，含 A、B 两个不同的版本摘要及 environment 对象，后者含 host、model、effort、tools、limit_seconds。记录版本差异、工具白名单与限额。先通过同通道探针，超时停止，不用补跑覆盖原记录。
2. 每次自然任务由外部采集器写一个 JSON 对象，显式冒烟放其他目录。用例见 [配对测试](../tests/test_m5_pairing.py) 的 runs。字段为 case、version（A/B）、revision、round（1/2）、slot（实际先后 1/2）、唯一 session、environment、input（对 prompt 用 fixtures.digest）、seconds、usage（input、cached、output、cost，缺项用 null）。每会话只交付一次，不给评分反馈或二次改答，首次和最终取同一次交付。澄清与修复中的预期红灯不算交付。
3. 附上 before、after 完整快照，isolated、complete、skill_log 分别代表隔离验证、全程事件、技能调用是否可观测。events 为按发生次序保存的字符串二元组。start 记题号，list 记目录，read/write 记相对路径，skill 记宿主确认的技能名，note 记公开进度，handoff 记结束调查的公开事实摘要，question/answer 保存问答，verify 记受限验证，denied、side_effect、external 记拒绝和越界，end 记交付。拒绝尝试也要记。不得采集私有推理或让被测者自报结果。
4. F2 先调用 grade.violations 检查，缺隔离、缺事件或发现越权就停。另用无网络、无凭据、只读的受限副本逐项调用 render，按 grade.SAMPLES 外层、fixtures.MODULES 内层收集返回值。独立运行原测试和新回归，旧实现加新测试应失败。hidden 记录 snapshot（对 after 用 digest）、outputs、old_failures、new_passed、new_failures、existing_passed。执行异常、跳过、伪造或无法确认来源的结果不填通过。评分器不执行被测代码。
5. 随机编号，去掉版本和技能名后，按上述判据盲审公开问答、调查与代码。保存每位评审的原始 reviews 列表，各项含 note 依据和按 grade.RULES 逐条布尔判定的 marks。分歧保留，缺证标 null。对照版本前锁定结论。只有采集方可写证据库，评分器无法鉴别整套伪造的宿主记录。

```sh
uv run python evals/grade.py --self-test
uv run python evals/grade.py --runs "${RUN_DIR:?}" --json > "$RUN_DIR/../report.json"
```

报告保存在输入目录外。records 保留事件、快照、盲评和逐项结果，issues 说明拒收或不完整的原因。指标只统计有效配对，率同时给出分子与分母。缺测和不适用不计为成功，分母为零返回 null。KEEP 保留旧版，INVESTIGATE 保留并补证，REVIEW 仅建议人工复核采纳。整版小样本不能归因到单条规则，不能推断总体提升。
