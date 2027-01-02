# `owl-rail` 传统测试大纲（`tests/README.md`）

> **阅读目的**：帮人工在 3 分钟内看懂 `tests/` 里**有哪些测试、当初为什么写它们、每条测试到底在防什么翻车**。
>
> **分工边界**：编写红线与目录映射见 [AGENTS.md](AGENTS.md)；本文只讲结构与意图，**不维护手工通过状态**（实时结果以 `pytest` 为准）。涉及真实大模型的 Skill 沙盒评测独立放在 [evals/README.md](../evals/README.md)。

---

## 全景总览

| 分组 | 文件数 | 函数 / 用例数 | 运行方式 | 存在理由 |
| :--- | :---: | :---: | :--- | :--- |
| [tests/cases/](#一核心业务测试testscases) | 6 | 59 函数 / 119 用例 | `uv run python -m pytest tests/cases`（每次 CI 必跑） | 保护安装、安全钩子、交接校验、任务派发、熔断恢复、CLI 语言包与评审等全部确定性逻辑 |
| [tests/ci/](#二ci-与发布保护测试testsci) | 5 | 25 函数 / 63 用例 | `uv run python -m pytest tests/ci`（受保护，禁止删断言） | 保护 `Makefile` 分组、防测试篡改护栏、迁移授权边界与防误发自动发布流水线 |
| `tests/cases/env/` & `tests/ci/env/` | 4 | 夹具模块 | 自动供测试复用 | 提供隔离临时 Git 仓库、与文档解耦的 `UI-v1` 夹具、离线模拟 GitHub API |

---

## 一、核心业务测试（`tests/cases/`）

### 1. 安装、卸载与插件结构校验 — [test_install_and_plugin.py](cases/test_install_and_plugin.py)

**为什么要有这组测试**：`owl-rail` 要同时装进 Antigravity / Claude Code / Codex 三个宿主并改写配置和软链；一旦安装器写错，就会覆盖用户个人规则、留下半升级残骸，或者发出残缺插件包。

| 测试用例 | 为什么存在（防什么风险） | 测试目的（验证什么） |
| :--- | :--- | :--- |
| `test_install_and_uninstall_preserve_host_entries_and_user_settings` | 防止升级或卸载覆盖用户的 `settings.json`、`AGENTS.md` 或偷偷注入全局规则 | 验证全新/旧版升级、重复安装和卸载后：三端恰好 6 入口、零全局规则注入、原有 hook 与个人规则原样保留 |
| `test_foreign_symlink_prevents_partial_upgrade` | 防止误删用户自己安装的同名外部 Skill 软链 | 遇到指向外部目录的同名软链时安装必须中止，卸载也不会删除外部链接 |
| `test_incomplete_workflow_leaves_existing_install_untouched` | 防止源码缺文件时把已装好的旧环境破坏成半成品 | 清空必需 `delegate.md` 后安装直接失败，且原已安装软链保持原样 |
| `test_retired_skill_cleanup_is_scoped_to_owned_links` | 防止退役旧入口清理波及用户自建文件或其他仓库检出 | 只清理指向本仓的退役链接，保留外部软链和用户同名普通文件 |
| `test_installed_entries_expose_plan_and_run_workflows` | 防止安装后宿主读不到核心规划/执行引用手册 | 验证安装后的 `rail-plan` / `rail-run` 能解析到非空 `references/` |
| `test_piped_installer_supports_local_checkout` | 防止通过 `curl \| bash` 管道模式安装时路径解析失效 | 验证 `bash -s` 管道执行安装与卸载在 `RAIL_HOME` 下正常工作 |
| `test_claude_upgrade_preserves_hook_order_backup_and_user_rules` | 防止带空格的 `HOME` 路径、多次升级打乱用户 hook 顺序或覆盖备份 | 验证 Claude 多次升级与卸载保持 hook 顺序、旧 `.bak` 备份、个人 `CLAUDE.md` 与其他规则不变 |
| `test_independent_tools_do_not_require_dispatch_context` | 防止独立工具（`fix-bug`/`commit`/`review`）耦合看板或调度内部词导致脱离工作流不可用 | 扫描三份独立 `SKILL.md`，断言不含 `kanban/`、`BOARD.md`、`rail-run`、`CARD_ID` 等内部词 |
| `test_plugin_validator_rejects_broken_links_doc_refs_and_invalid_names` | 防止 `check_plugin.py` 漏拦坏链接、中文译本污染运行时或非法 Skill 名 | 在临时插件副本中逐项注入 5 类违规（运行时链到 `doc/skills/`、断链、译本命名为 `SKILL.md`、非法大写名、空 reference），验证全部被检出 |

---

### 2. 安全钩子与测试防篡改 — [test_hooks_and_guards.py](cases/test_hooks_and_guards.py)

**为什么要有这组测试**：AI 在修 Bug 或赶进度时最危险的两件事是执行破坏性命令（`git reset --hard`、强推、`--no-verify`、`rm tests/`）以及偷偷删测试断言/加 `skip` 蒙混过关。

| 测试用例 | 为什么存在（防什么风险） | 测试目的（验证什么） |
| :--- | :--- | :--- |
| `test_dangerous_shell_commands_are_denied` | 防止高危命令在 Antigravity 或 Claude Code 任一钩子协议下漏拦 | 覆盖 12 类危险命令（含强推、`--no-verify`、`rm -rf tests/foo`、自建 `.rail-unlock`、`ALLOW_TEST_MODIFY=1`）全部返回 `deny`，常规 `git commit && git log` 返回 `allow` |
| `test_file_edits_respect_workspace_boundaries_and_unlock` | 防止 AI 删改既有测试、越界改工作区外文件，或擅改护栏脚本与解锁标记 | 校验修改既有测试被拒、末尾追加允许、改 `scripts/` 须人工确认、越界路径须确认、`.rail-unlock` 永远禁止 AI 编辑、人工创建 `.rail-unlock` 后仅解锁工作区内测试 |
| `test_batch_edit_overwrite_and_diff_protection` | 防止通过批量编辑接口或整文件覆写绕过检查 | 验证 `edit_file` 批量改断言与 `write_file(Overwrite=True)` 覆写测试被拒，以及 `check_test_edits` 检出删断言和 `skip`/`xfail` |

---

### 3. 计划交接三文件契约 — [test_plan_handoff.py](cases/test_plan_handoff.py)

**为什么要有这组测试**：`rail-plan` 保存的 `PLAN.md`、`TEST.md`、`BOARD.md` 是跨会话移交给 `rail-run` 的唯一契约；如果三份文件版本错位、漏用例、卡号重复或依赖成环，后续开工必然跑偏。

| 测试用例 | 为什么存在（防什么风险） | 测试目的（验证什么） |
| :--- | :--- | :--- |
| `test_late_feedback_case_specifies_two_distinct_observations` | 防止反例用例只看最终结果、漏掉“第 5 秒超时、第 6 秒迟到恢复”中间态 | 验证标准夹具 `UI-T3` 明确包含两个先后观察点 |
| `test_approved_handoff_allows_progress_updates_without_mutating_plan_or_tests` | 防止推进看板状态时误报交接损坏，或误改原定方案与测试预期 | 验证仅将卡片从 Todo 移到 In Progress 时 `check_project` 仍通过且 `PLAN`/`TEST` 不变 |
| `test_incomplete_or_mismatched_handoff_is_rejected` | 防止缺项、混版或成环的坏计划流进开发阶段 | 参数化覆盖 10 种错误（版本不匹配、重复用例、未知 AC、AC 无用例、未知用例、未分配用例、缺验收用例行、依赖成环、缺失依赖、重复卡号）全部报错 |
| `test_approved_plan_revision_requires_matching_versions` | 防止需求变更只改了 `PLAN.md` 忘了同步 `TEST.md`/`BOARD.md` | 验证单边升级 `UI-v2` 被拒，三份同步升级后通过且保留未受影响用例 |
| `test_closed_card_in_current_plan_cannot_mask_dependency_cycle` | 防止把成环卡片挪到 Done 后绕过依赖环检测 | 验证即便卡片在 Done 列，存在依赖环仍被拒绝 |
| `test_hidden_criteria_and_duplicate_case_lists_do_not_count` | 防止 HTML 注释里残留的旧 AC 或重复声明的 `验收用例:` 行干扰校验 | 验证注释中的 AC 不被计入、重复用例声明行被拒绝 |
| `test_changed_plan_blocks_previously_checked_batch` | 防止方案中途改版后，旧会话拿着之前的通过结论继续执行或续做 | 验证 `PLAN.md` 版本变动后，派发和 `--resume` 检查都会被阻断，而无参结构扫描仍可供诊断 |

---

### 4. 任务派发、并发冲突与执行者校验 — [test_task_dispatch.py](cases/test_task_dispatch.py)

**为什么要有这组测试**：并行任务如果写到重叠路径或符号链接别名，会互相覆盖代码；中断或部分写入后若再次误派，会导致重复工作甚至破坏现场。

| 测试用例 | 为什么存在（防什么风险） | 测试目的（验证什么） |
| :--- | :--- | :--- |
| `test_claim_resume_and_unblock_state_transitions` | 防止前置未完就开工、重复派发进行中卡片，或误放行 Blocked/Done 卡 | 校验 Todo/In Progress/Blocked/Done 在派发与 `--resume` 模式下的全部合法与非法状态迁移 |
| `test_single_parallel_card_can_be_resumed_without_new_dispatch` | 防止并行批次里只剩 1 张进行中卡时无法单独续做检查 | 验证单张 `route: parallel` 的 In Progress 卡允许 `--resume`，但禁止当作新派发 |
| `test_scan_ignores_comments_and_dispatch_checks_dependencies` | 防止注释模板卡干扰扫描，或绕过前置依赖与重复卡号检查 | 验证结构扫描忽略 HTML 注释、前置未 Done 与重复卡号均被拒 |
| `test_unsafe_parallel_batches_are_rejected` | 防止父子目录重叠、同路径、根目录、超 3 张并发、单卡并行或 `../` 越界 | 6 组非法并行批次全部被拒绝 |
| `test_parallel_batch_and_invalid_card_metadata` | 防止错别字 `route`、空 `scope` 或绝对路径溜进调度 | 验证合法并行批次放行，非法元数据全部报错 |
| `test_symlink_aliases_and_escapes_cannot_hide_scope_overlap` | 防止通过符号链接把同一目录伪装成不同路径或逃逸项目根目录 | 验证软链别名重叠报 `conflict`、指向仓外软链报 `escapes` |
| `test_uncertain_partial_write_blocks_re_dispatch_until_explicit_takeover` | 防止委派超时留下一半改动后被自动重派 | 验证暂停并移入 Blocked 后派发和续做均被拒、半成品文件与请求日志原样保留，人工移回 In Progress 后才可 `--resume` |
| `test_executor_parsing_is_independent_of_tier_and_route` | 防止省略 `executor` 或组合不同 `tier`/`route` 时解析出错 | 验证省略/`main`/`native`/`owl-delegate` 独立正确解析 |
| `test_invalid_executor_stops_dispatch` | 防止拼写错误或重复填写 `executor` 静默退化 | 6 组非法 `executor` 值全部阻断调度 |
| `test_mixed_executor_batch_checks_all_paths_and_dependencies` | 防止混合执行者批次跳过主 Agent 卡片的路径冲突或依赖检查 | 验证含 `main`/`native`/`owl-delegate` 的并行批次统一校验全部路径与依赖 |
| `test_external_executor_card_preserves_dispatch_json_without_plugin` | 防止历史外发卡在未安装外部插件或空 `PATH` 环境下崩掉解析器 | 验证无外部插件时 `check_tasks.py --json` 仍返回标准 JSON 契约 |

---

### 5. 失败熔断、计数复位与端到端交付 — [test_failure_circuit_breaker.py](cases/test_failure_circuit_breaker.py)

**为什么要有这组测试**：AI 遇到反复报错容易陷入死循环空耗 Token；同时交付时还存在“拿工作区通过的结果冒充暂存区提交”或“拿旧版本 Done 冒充新代码通过”的虚假验收风险。

| 测试用例 | 为什么存在（防什么风险） | 测试目的（验证什么） |
| :--- | :--- | :--- |
| `test_duplicate_log_is_idempotent_and_third_identical_failure_trips` | 防止重放同一份失败日志重复计数，以及同错 3 次不停机 | 验证同 `event-id` 幂等、同 ID 不同内容报错、第 3 次同错返回退出码 `2` 并移入 Blocked、熔断后禁止复位 |
| `test_interrupted_board_move_still_blocks_tripped_card` | 防止熔断写入后看板更新失败导致卡片还能被继续派发 | 模拟看板写入异常后，计数仍标记 `tripped` 且阻断后续派发与续做 |
| `test_missing_earlier_failure_record_blocks_fresh_checkout` | 防止换新工作区丢了本地失败计数后把历史失败当成 0 重头试 | 看板有 `失败记录:` 指针但本地缺少匹配记录或结构损坏时，调度一律阻断 |
| `test_interrupted_counter_write_preserves_previous_state` | 防止磁盘满/中断写入把 `kanban/errors.json` 写坏清空 | 模拟 `replace` 失败时旧计数文件字节级完好 |
| `test_eight_distinct_failures_trip_and_block_original_card` | 防止每次换不同报错绕过“连续同错 3 次”上限 | 验证累计 8 次不同错误必触发熔断、移入 Blocked 且第 9 次不重复写看板 |
| `test_only_final_gate_resets_non_tripped_card_counter` | 防止中间某次门禁通过就把失败计数提前清零 | 跑真实 `check_all.sh`：不带 `--final` 保留原计数（再错一次即熔断），显式 `--final` 才清空非熔断计数 |
| `test_failed_reset_preserves_failure_and_in_progress_state` | 防止复位写盘失败后看板误标完成 | 模拟写盘失败时原计数与 In Progress 状态均保持不变 |
| `test_failure_state_uses_project_root_from_another_directory` | 防止在子目录或其他 cwd 执行脚本时把计数写错目录或污染旧路径 | 验证 `--project-dir` 精准写目标项目 `kanban/errors.json`，不触碰 cwd 与旧 `.agents/` |
| `test_failure_reference_requires_matching_record` | 防止看板挂了不存在的失败记录号仍放行派发 | 验证缺失对应记录时 `check_tasks` 报错阻断 |
| `test_end_to_end_reproduce_partial_recovery_and_frozen_regression` | 防止各脚本单测都过，但串成完整 `init → plan → claim → 失败恢复 → 冻结旧版对照 → 交付` 流程时断链 | 在真实 Node 测试项目里走完 3 张卡端到端全链路，验证旧版红灯、修复版绿灯、复位失败不推进、最终不篡改 `PLAN`/`TEST` |
| `test_staged_candidate_cannot_borrow_worktree_report` | 防止暂存区是坏代码、工作区已修好时，用工作区绿灯冒充暂存区通过 | 验证从索引检出快照会复现红灯，仅重新暂存修复版并核对 `HEAD^{tree}` 一致后才可提交 |
| `test_done_card_cannot_prove_different_code_version` | 防止卡片标 Done 后代码又被改坏，却拿旧 Done 状态代替复验 | 验证记录 SHA 变更后测试仍能抓出回归，Done 状态不能证明新版本正确 |

---

### 6. `rail` CLI、三语言包与只读评审 — [test_cli_languages_and_review.py](cases/test_cli_languages_and_review.py)

**为什么要有这组测试**：`bin/rail` 与 `language-packs/{cpp,py,ts}` 直接跑在各种业务项目里；既要准确识别语言、尊重用户已有配置，又要防止 `rail review` 偷偷调用外部模型、泄露 `.env` 或修改任务看板。

| 测试用例 | 为什么存在（防什么风险） | 测试目的（验证什么） |
| :--- | :--- | :--- |
| `test_independent_language_packs_init_and_local_exclude` | 防止初始化漏挂规则、污染 `git status` 或暴露 `kanban/` | 验证三语言包完整、`init` 生成 `Makefile`/`AGENTS.md`、软链配置和 `kanban/` 写入本地 `.git/info/exclude` 保持工作区干净 |
| `test_init_respects_existing_user_configs_and_symlinks` | 防止重复 `rail init` 覆盖用户自己写的规则或配置文件 | 验证已有 `AGENTS.md`、`.clang-format` 与用户软链 `.clang-tidy` 两次初始化均原样保留 |
| `test_language_detection_uses_configuration_before_sources` | 防止配置文件与散落脚本并存时误识别语言 | 验证配置优先于源码探测，以及 `--lang` 显式覆写 |
| `test_language_detection_without_configuration` | 防止极简无配置项目无法自动识别 | 验证仅靠 `src/*.cpp` / `tests/*.tsx` 仍可识别对应语言 |
| `test_nested_demo_directories_do_not_select_root_language` | 防止仓库内嵌演练项目干扰根目录语言识别 | 验证根目录跳过嵌套演练目录，直接切入演练目录时仍可识别自身语言 |
| `test_nested_examples_cpp_demo_is_not_a_root_target` | 防止 `examples/` 下的多语言样例把 Python 项目误判成 C++ | 验证根项目只选 `py`，单独进 `examples/cpp` 仍识别 `cpp` |
| `test_real_guard_catches_test_deletion_in_nested_repos` | 防止在子目录仓库里删测试文件绕过三语言防篡改护栏 | 覆盖 Python / C++ / TypeScript 在工作区删除、暂存删除后均被拦，`.rail-unlock` 解锁后放行 |
| `test_typescript_missing_checks_block` | 防止缺少检查工具时 TypeScript 门禁静默放行 | 模拟缺失工具时 `cmd_check` 必须返回非零 |
| `test_bin_rail_launcher_routes_cwd_and_lang_flags` | 防止顶层 Shell 启动器 `bin/rail` 转发参数出错 | 从其他目录通过 `bash bin/rail --cwd <repo> init --lang py` 验证实际初始化成功 |
| `test_python_runner_resolves_tool_precedence` | 防止 Python 工具解析顺序错乱（如忽略项目 `.venv` 或 `uv.lock`） | 验证优先级严格为 `uv run` > `.venv/bin/` > 系统 `PATH` |
| `test_cpp_runner_fallback_compiles_without_cmake_and_guards_missing_formatter` | 防止无 `cmake` / `clang-format` 环境下 C++ 语言包崩溃或误判写格式化成功 | 验证无 `clang-format` 时只读返回 0、`--write` 返回非零；无 `cmake` 时自动回退 C++20 编译器编出并跑通 `build/add_test` |
| `test_review_never_invokes_external_runners` | 防止 `rail review` 私自启动外部 AI CLI 或接受旧版 `--ai`/`--model` 参数 | 验证传入 `--ai`/`--model` 报错退码 `2`，正常评审绝不触发任何伪造外部 CLI |
| `test_review_does_not_claim_todo_card_or_start_executor` | 防止单独代码评审误认领看板任务或修改业务代码 | 验证评审输出纯净评审包、不含看板内部词、不触发执行者、看板与源码零改动 |
| `test_review_language_scope_matches_actual_diff` | 防止改了 Python 文件却把 C++/TS 风险清单全塞进评审包 | 验证按实际改动后缀精准加载风险清单，通用配置改动加载全部清单 |
| `test_review_collects_partial_and_nested_changes_safely` | 防止收集差异时带入子目录外文件或泄露未跟踪 `.env` 内容 | 验证 `--staged` 与工作区差异边界清晰，绝不嵌入仓外代码或未跟踪敏感文件内容 |
| `test_review_mixed_languages_against_staged_and_unstaged_changes` | 防止混合语言项目中已暂存与未暂存改动互相串味 | 验证同时改了暂存 `.py` 与未暂存 `.ts` 时，`staged=True/False` 各自只含对应范围 |
| `test_review_propagates_check_failure_and_marks_truncation` | 防止前置检查失败被吞，或超大 diff 截断后被当成完整评审 | 验证透传检查失败码、非 Git 目录报错、超长 diff 返回 `2` 并标 `INCOMPLETE` + `truncated` |

---

## 二、CI 与发布保护测试（`tests/ci/`）

> 本目录受 `scripts/checks/check_test_edits.py` 绝对保护，任何迁移授权均不放行断言删减。

| 测试文件 | 为什么存在（防什么风险） | 核心测试用例与验证目的 |
| :--- | :--- | :--- |
| [test_groups.py](ci/test_groups.py) | 防止 `Makefile` 路由错乱、CI 误跑耗 Token 的 `evals/`，或 Agent 不可用时伪装成通过 | 4 函数：验证 `TEST=cases/ci/agent/all` 精确分组、失败不中断全量汇总、CI 工作流不含 `evals/` 与 `tests/ci`、`evals/runner.py` 在缺 CLI/权限/额度/证据时必返回退出码 `2` 与 `未完成` |
| [test_guard_regression.py](ci/test_guard_regression.py) | 防止 `check_test_edits.py` 在本地或 GitHub PR/Push 场景漏拦测试删改 | 5 函数：验证本地删断言、整个推送提交范围、PR 合并父提交对比、正常新增放行、非法 `RAIL_GUARD_BASE` 严格失败关闭（fail-closed） |
| [test_migration.py](ci/test_migration.py) | 防止一次性测试迁移授权被滥用、过期仍生效，或放行新增 `skip`/`xfail` 与 `tests/ci` 改动 | 6 函数：验证授权严格绑定 `base:HEAD:tests` 且主干前进后自动失效、绝不覆盖工作区/暂存区改动、绝不放行任何跳过标记、绝不豁免 `tests/ci/` |
| [test_release.py](ci/test_release.py) | 防止未过门禁、直接强推、无关 PR 或过期流水线误发 GitHub Release | 8 函数（离线模拟 GitHub API）：验证必须通过当前提交门禁、仅发布到 GitHub、拒绝无关 PR/直推 `main`/检出 SHA 不符/被新提交取代、API 报错与发布失败均不静默重试 |
| [test_release_regression.py](ci/test_release_regression.py) | 防止多处清单和 README 安装命令里的版本号/标签漂移不一致 | 2 函数：验证 `plugin.json`、`.claude-plugin/plugin.json`、`pyproject.toml` 单版本源一致，中英文 `README` 安装标签一致 |
