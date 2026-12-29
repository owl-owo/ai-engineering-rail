# Rail 自动化版本发布

第一阶段 REL-01 至 REL-07 完成本地开发与验收。第二阶段 REL-08 配置 GitHub 并验证候选，REL-09 修正首发比较链接并评审。维护者已单独批准 REL-10 合并发布 PR 并发布 v0.2.0。[看板](BOARD.md)记录进度和证据。

## 目标与边界

保留日常 commit 和 push。普通 PR 运行六道门禁，main 推送先复用同一门禁，通过后由 Release Please 维护一张发布 PR。候选代码再跑门禁。维护者确认并合并发布 PR 后，main 复验通过才创建 Tag 和 GitHub Release。门禁失败时停止后续发布步骤。仓库未强制保护 main，候选失败须由维护者暂缓合并。

保留历史 v0.1，采用其提交 b84d0d1378293f7ed0ba1f24e391d4d72d7255fd 作为首次收集变更的边界。已发布版本从 0.1.0 起算，后续使用 vX.Y.Z。按 Conventional Commits 计算，feat 升次版本，fix、perf 升补丁，1.0 前破坏性变更升次版本。由工具生成中文分类的 CHANGELOG，提交正文保留原语言。

发布清单记录版本，Python 策略与 extra-files 同步 pyproject.toml、两份插件清单、uv.lock 中本项目的版本及双语安装说明。TS 示例独立维护。保留历史文档、第三方版本和旧测试。运行时只用 Python 标准库。检查任务只读，只有 prepare 可写。复用现有测试保护规则并补齐 CI 提交比较。

不自动合并，不强制普通 PR，不改分支保护，不发 PyPI、npm 或自制二进制包，不修改 owl-delegate。第一阶段不提交、推送、改变远端设置或真实发版。保留已有工作区改动和解锁标记。

## 正式验收标准

- AC-01　在无解锁标记的隔离 Git 副本提供 C++20、CMake、CTest、Clang 和 Node 工具。依次运行 `uv lock --check`、`uv sync --frozen`、`npm ci --prefix examples/ts-smoke-demo`、`bash scripts/gate_check.sh`。均退出 0，六关全部执行，既有测试通过。
- AC-02　`uv run pytest -q tests/test_release.py` 通过。检测清单、两端插件、Python 项目和锁文件版本漂移，核对双语安装标签，候选变更不影响依赖版本。
- AC-03　`actionlint .github/workflows/*.yml` 返回 0。复核事件、只读门禁、写权限、候选代码、串行发布和失败依赖关系。主分支门禁每次只调用一次。
- AC-04　`uv run pytest -q tests/test_guard_tests_ci.py tests/test_guardrails.py` 通过。临时仓库覆盖未暂存、已暂存、PR、Push 删除断言及新增 skip、xfail，正常新增测试和业务修改放行，缺失或无效比较基准报错。
- AC-05　在隔离环境演练下表，记录本地证据与待真实联调项。上线后用 `gh run list --workflow release.yml`、`gh pr list`、`gh release list` 对照候选与发布结果。
- AC-06　`git diff --check` 和 `python3 scripts/route_check.py --json` 返回 0，扫描 ok。核对中英文说明、异常处理、无关改动及未跟踪文件。

| 场景 | 期望 |
| --- | --- |
| 01 | main 门禁失败停止发布 |
| 02 | 仅 docs、ci 不单独发版 |
| 03 | feat 从 0.1.0 升至 0.2.0 |
| 04 | fix 从 0.1.0 升至 0.1.1 |
| 05 | 连续提交更新原发布 PR |
| 06 | 未合并不创建正式版本 |
| 07 | 候选版本漂移被拦截 |
| 08 | 发布 PR 合并后门禁失败停止发布 |
| 09 | 合并复验成功创建对应 Tag 和 Release，真实验收留到正式发布 |
| 10 | 不重复收录首发及之前的提交 |

## 任务卡与人工检查点

按顺序逐卡运行 `python3 scripts/route_check.py --cards REL-01`（替换为当前卡号）。同错连续三次或单卡累计失败八次立即熔断，记录错误与指纹到 Blocked。预期红灯单列。未批准外部派发。

### M1 版本管理

- **`REL-01` 建立 Release Please 版本配置** `[tier: medium | route: single | scope: .release-please-manifest.json,release-please-config.json | depends: none]`
  - 设置首发起点、版本策略、中文分类和精确同步范围。不提前升级版本或创建标签。AC-05 场景 02、03、04、10，配置合法。

- **`REL-02` 增加版本一致性回归测试** `[tier: medium | route: single | scope: tests/test_release.py | depends: REL-01]`
  - 新增正常及模拟漂移测试，保留已有测试。AC-02 专项通过，双语版本同步在 REL-07 复验。

人工检查点 M1　核对首发基准、同步范围和下一候选版本。

### M2 门禁与发布

- **`REL-03` 建立 CI 测试防篡改回归用例** `[tier: medium | route: single | scope: tests/test_guard_tests_ci.py | depends: REL-02]`
  - 仅在临时 Git 仓库构造差异，不动生产逻辑。AC-04 复现旧实现的已提交变更盲区，记录预期红灯。

- **`REL-04` 修复已提交测试变更的检查盲区** `[tier: high | route: single | scope: scripts/guard_tests.py,scripts/gate_check.sh | depends: REL-03]`
  - 增加明确提交比较，保留本地检查和已有授权机制。禁止无条件 CI 解锁。AC-04 新旧护栏全部通过。

- **`REL-05` 将 CI 改为可复用工作流** `[tier: medium | route: single | scope: .github/workflows/ci.yml | depends: REL-04]`
  - 支持普通 PR 和 workflow_call，取得所需历史，验证锁文件。保留三端工具链和单一门禁入口，检查只读。AC-01、AC-03 的 CI 部分。

- **`REL-06` 接入自动化版本发布工作流** `[tier: high | route: single | scope: .github/workflows/release.yml | depends: REL-05]`
  - 串联 check、prepare、candidate，固定 Action SHA，隔离权限并限制并发。不自动合并或另写推标签脚本。AC-03、AC-05 本地可验证部分。

人工检查点 M2　复核六道门禁、候选代码、发布触发和最小权限。

### M3 文档与上线

- **`REL-07` 完善发布文档并完成整体验收** `[tier: medium | route: research+single | scope: README.md,README.en.md,docs/release.md,release-please-config.json,tests/test_release.py | depends: REL-06]`
  - 先只读核对版本和安装链路，再完善双语说明、同步和恢复指引。保留历史记录及用户改动。AC-01 至 AC-06 本地验收，列明真实联调缺口。

人工检查点 M3　复核差异、证据和上线权限。第一阶段至此结束。

- **`REL-08` GitHub 上线与首次候选验收** `[tier: high | route: single | scope: .github/workflows,kanban/BOARD.md | depends: REL-07]`
  - 获单独授权后开启 Actions 创建 PR 权限，提交、推送获批内容并核对远端运行。AC-05 核对首个候选 PR、日志、版本和检查，保留 PR 打开，无新正式 Release。

- **`REL-09` 修正首个候选比较链接并整体评审** `[tier: medium | route: research+single | scope: .github/workflows/release.yml,docs/release.md,kanban/BOARD.md,CHANGELOG.md | depends: REL-08]`
  - 保留 v0.1，验证 PR 正文与更新日志的比较链接可用，复验候选并记录评审结果。

最终人工检查点　维护者决定合并时间。仅在获得发版授权后执行 REL-10。

- **`REL-10` 合并发布 PR 并核验 v0.2.0** `[tier: high | route: single | scope: kanban/PLAN.md,kanban/BOARD.md | depends: REL-09]`
  - 锁定已通过门禁的候选提交，合并 PR #1。发布完成前暂停其他推送。按 AC-05 场景 09 核对合并提交、门禁、标签、Latest 和源码包，再提交验收记录。
