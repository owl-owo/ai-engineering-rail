# main 旧测试断言核对

基准 `e24a8edf30255884569b9b665a508dda74492230`，对照重构后的工作树。下表逐行列出 Git 报告删除的 Python assert。当前同表达式仅作为定位线索，需结合场景阅读，不能单独证明等价。

发布流程已改用 semantic-release。旧 Release Please 私有实现的内部调用、版本回写和重试断言不再适用。对应场景的现行发布门禁由 `tests/ci/test_release.py` 检查。第三方发布器自身的幂等、部分发布恢复和接口重试未在本地实测。

旧版 `BLOCKED_HOTSPOT` 会输出看板内容，与现有隐私断言冲突，故未恢复。当前体检回归单独保留其他四项检查。

旧版发布测试中的几项业务保护尚无等价证明。现行测试覆盖启动前的来源、过期提交和 API 失败，但没有模拟 `main` 在最终查询与发布调用之间前移，也没有验证标签冲突、Release 冲突或部分发布后的恢复。旧实现的标签和 Release 写入由 semantic-release 接管，这些行为需要对当前版本进行独立联调。

旧版 Python 项目的完整 `rail review --staged` 命令级验证未恢复。已有测试分别覆盖暂存区差异、报告内容和语言包调用，但不能替代该端到端场景。C++、TypeScript 的缺陷注入也未在本轮执行。

三语言演练项目的 C++、TypeScript 编译和缺陷注入需独立工具链，按 `tests/agent/projects/` 说明单独执行，不混入默认 cases。自动化状态和旧版行为差异见下方。

## tests/test_contract.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 7 | `assert validate_plugin(ROOT) == []` | 入口和文档已变，见 `tests/cases/test_m1_entry.py`、`doc/evaluation.md` |
| 8 | `assert {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")} == {` | 入口和文档已变，见 `tests/cases/test_m1_entry.py`、`doc/evaluation.md` |
| 16 | `assert len(rules.splitlines()) <= 40 and "[SAFETY-LOCK]" in rules and "kanban/PLAN.md" in rules` | 入口和文档已变，见 `tests/cases/test_m1_entry.py`、`doc/evaluation.md` |
| 26 | `assert "docs/M5-evaluation.md" in (ROOT / entry).read_text()` | 入口和文档已变，见 `tests/cases/test_m1_entry.py`、`doc/evaluation.md` |
| 28 | `assert tasks[0]["id"] == observation["task_id"]` | 入口和文档已变，见 `tests/cases/test_m1_entry.py`、`doc/evaluation.md` |
| 29 | `assert all((ROOT / file).exists() for file in tasks[0]["test_files"])` | 入口和文档已变，见 `tests/cases/test_m1_entry.py`、`doc/evaluation.md` |
| 31 | `assert keyword in doc` | 入口和文档已变，见 `tests/cases/test_m1_entry.py`、`doc/evaluation.md` |

## tests/test_dispatch.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 38 | `assert json.loads(proc.stdout) == {` | 同表达式 `tests/cases/test_m4_delivery.py:292` |
| 55 | `assert validate(board) == ["B"]` | 同表达式 `tests/cases/test_m3_run.py:168` |
| 59 | `assert validate(board + "## Done\n- **&#96;A&#96; Finished**", ["B"]) == ["B"]` | 同表达式 `tests/cases/test_m3_run.py:172` |
| 76 | `assert validate(board, ["A", "B"]) == ["A", "B"]` | 同表达式 `tests/cases/test_m3_run.py:189` |

## tests/test_e2e.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 19 | `assert modules.is_dir(), "Run npm ci --prefix examples/ts-smoke-demo before pytest"` | 三语言独立演练或当前混合评审，见 `tests/agent/projects/` 与 `tests/cases/test_mixed_review_regression.py` |
| 32 | `assert run.returncode == 0, log` | 三语言独立演练或当前混合评审，见 `tests/agent/projects/` 与 `tests/cases/test_mixed_review_regression.py` |
| 33 | `assert "必查项已通过" in log` | 三语言独立演练或当前混合评审，见 `tests/agent/projects/` 与 `tests/cases/test_mixed_review_regression.py` |
| 35 | `assert run.returncode != 0 and failure in log, log` | 三语言独立演练或当前混合评审，见 `tests/agent/projects/` 与 `tests/cases/test_mixed_review_regression.py` |
| 43 | `assert "[cpp][test] OK" in gate(path)` | 三语言独立演练或当前混合评审，见 `tests/agent/projects/` 与 `tests/cases/test_mixed_review_regression.py` |
| 58 | `assert "typecheck" in gate(path)` | 三语言独立演练或当前混合评审，见 `tests/agent/projects/` 与 `tests/cases/test_mixed_review_regression.py` |
| 80 | `assert "### py" in report and "limit = 4" in report` | 同表达式 `tests/cases/test_mixed_review_regression.py:21` |
| 81 | `assert ("### ts" in report) == (not staged)` | 同表达式 `tests/cases/test_mixed_review_regression.py:22` |
| 82 | `assert ("count = 1" in report) == (not staged)` | 同表达式 `tests/cases/test_mixed_review_regression.py:23` |
| 95 | `assert run.returncode == 0, run.stdout + run.stderr` | 三语言独立演练或当前混合评审，见 `tests/agent/projects/` 与 `tests/cases/test_mixed_review_regression.py` |
| 96 | `assert "1 passed" in run.stdout and "### py" in run.stdout` | 三语言独立演练或当前混合评审，见 `tests/agent/projects/` 与 `tests/cases/test_mixed_review_regression.py` |
| 97 | `assert "Semantic review pending" in run.stdout` | 三语言独立演练或当前混合评审，见 `tests/agent/projects/` 与 `tests/cases/test_mixed_review_regression.py` |

## tests/test_guard_tests_ci.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 30 | `assert guard_tests.check_project(repo) == 1` | 同表达式 `tests/ci/test_guard_regression.py:30`, `tests/ci/test_guard_regression.py:45` |
| 45 | `assert guard_tests.check_project(repo) == 1` | 同表达式 `tests/ci/test_guard_regression.py:30`, `tests/ci/test_guard_regression.py:45` |
| 56 | `assert guard_tests.check_project(repo) == 1` | 同表达式 `tests/ci/test_guard_regression.py:30`, `tests/ci/test_guard_regression.py:45` |
| 66 | `assert guard_tests.check_project(repo) == 0` | 同表达式 `tests/ci/test_guard_regression.py:66` |
| 72 | `assert guard_tests.check_project(repo) == 1` | 同表达式 `tests/ci/test_guard_regression.py:30`, `tests/ci/test_guard_regression.py:45` |
| 73 | `assert "RAIL_GUARD_BASE" in capsys.readouterr().err` | 同表达式 `tests/ci/test_guard_regression.py:73` |

## tests/test_guardrails.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 33 | `assert evaluate_tool_call(payload)[0] == "deny"` | 同表达式 `tests/cases/test_hooks_regression.py:28` |
| 34 | `assert (` | 同表达式 `tests/cases/test_hooks_regression.py:29` |
| 57 | `assert edit(file) == "deny"` | 同表达式 `tests/cases/test_hooks_regression.py:52` |
| 58 | `assert edit(file, "assert x\nassert y") == "allow"` | 同表达式 `tests/cases/test_hooks_regression.py:53` |
| 59 | `assert edit("scripts/guard_tests.py") == "ask"` | 核对当前钩子或熔断行为，见 `tests/cases/test_hooks_regression.py`、`tests/cases/test_m3_run.py` |
| 60 | `assert edit(".rail-unlock") == "deny"` | 同表达式 `tests/cases/test_hooks_regression.py:55`, `tests/cases/test_hooks_regression.py:58` |
| 62 | `assert edit("tests/a.py") == "allow" and edit("../outside.py") == "ask"` | 同表达式 `tests/cases/test_hooks_regression.py:57` |
| 63 | `assert edit(".rail-unlock") == "deny"` | 同表达式 `tests/cases/test_hooks_regression.py:55`, `tests/cases/test_hooks_regression.py:58` |
| 71 | `assert (` | 同表达式 `tests/cases/test_hooks_regression.py:66` |
| 77 | `assert len(guard_tests.check_diff_text("- assert x\n+@pytest.&#109;ark.xfail\n+pytest.&#115;kip()")) == 3` | 同表达式 `tests/cases/test_hooks_regression.py:72` |
| 88 | `assert cb.record_failure("A", msg, state, board) == (2 if i == len(errors) - 1 else 0)` | 核对当前钩子或熔断行为，见 `tests/cases/test_hooks_regression.py`、`tests/cases/test_m3_run.py` |
| 90 | `assert before.count("指纹") == 1 and "AC test" in before.split("## Blocked")[1]` | 核对当前钩子或熔断行为，见 `tests/cases/test_hooks_regression.py`、`tests/cases/test_m3_run.py` |
| 91 | `assert cb.record_failure("A", "new", state, board) == 2 and board.read_text() == before` | 核对当前钩子或熔断行为，见 `tests/cases/test_hooks_regression.py`、`tests/cases/test_m3_run.py` |
| 94 | `assert cb.reset_card("A", state) == 0 and json.loads(state.read_text()) == {}` | 核对当前钩子或熔断行为，见 `tests/cases/test_hooks_regression.py`、`tests/cases/test_m3_run.py` |
| 99 | `assert subprocess.run(cmd, cwd=repo).returncode != 0` | 核对当前钩子或熔断行为，见 `tests/cases/test_hooks_regression.py`、`tests/cases/test_m3_run.py` |
| 104 | `assert rc == (2 if idx == 2 else 0)` | 核对当前钩子或熔断行为，见 `tests/cases/test_hooks_regression.py`、`tests/cases/test_m3_run.py` |
| 105 | `assert json.loads((repo / ".agents/.circuit_breaker.json").read_text())["A"]["tripped"]` | 核对当前钩子或熔断行为，见 `tests/cases/test_hooks_regression.py`、`tests/cases/test_m3_run.py` |
| 114 | `assert evaluate_tool_call(payload)[0] == "ask"` | 核对当前钩子或熔断行为，见 `tests/cases/test_hooks_regression.py`、`tests/cases/test_m3_run.py` |
| 122 | `assert guard_tests.check_project(repo) == 1` | 同表达式 `tests/ci/test_guard_regression.py:30`, `tests/ci/test_guard_regression.py:45` |
| 123 | `assert guard_tests.check_project(repo.parent) == 1` | 核对当前钩子或熔断行为，见 `tests/cases/test_hooks_regression.py`、`tests/cases/test_m3_run.py` |

## tests/test_install.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 36 | `assert not cfg.exists() and cli.resolve() == ROOT / "bin/rail"` | 安装协议调整，见 `tests/cases/test_m1_entry.py`、`tests/cases/test_install_regression.py` |
| 37 | `assert plugin.resolve() == ROOT` | 同表达式 `tests/cases/test_m1_entry.py:52` |
| 39 | `assert {f.name for f in (home / client / "skills").iterdir() if f.is_symlink()} == SKILLS` | 安装协议调整，见 `tests/cases/test_m1_entry.py`、`tests/cases/test_install_regression.py` |
| 46 | `assert "routing.yml" in install(home)` | 安装协议调整，见 `tests/cases/test_m1_entry.py`、`tests/cases/test_install_regression.py` |
| 48 | `assert not old.is_symlink() and external.is_symlink()` | 安装协议调整，见 `tests/cases/test_m1_entry.py`、`tests/cases/test_install_regression.py` |
| 49 | `assert agents.read_text().count("ai-engineering-rail:start") == 1` | 安装协议调整，见 `tests/cases/test_m1_entry.py`、`tests/cases/test_install_regression.py` |
| 50 | `assert len(json.loads(settings.read_text())["hooks"]["PreToolUse"]) == 2` | 安装协议调整，见 `tests/cases/test_m1_entry.py`、`tests/cases/test_install_regression.py` |
| 52 | `assert cfg.read_bytes() == b"legacy: [\xff"` | 安装协议调整，见 `tests/cases/test_m1_entry.py`、`tests/cases/test_install_regression.py` |
| 53 | `assert external.is_symlink() and not plugin.is_symlink() and not cli.is_symlink()` | 安装协议调整，见 `tests/cases/test_m1_entry.py`、`tests/cases/test_install_regression.py` |
| 54 | `assert agents.read_text() == "My own rules\n"` | 安装协议调整，见 `tests/cases/test_m1_entry.py`、`tests/cases/test_install_regression.py` |
| 55 | `assert json.loads(settings.read_text()) == {` | 安装协议调整，见 `tests/cases/test_m1_entry.py`、`tests/cases/test_install_regression.py` |
| 59 | `assert not (home / ".codex/skills/rail-init").is_symlink()` | 安装协议调整，见 `tests/cases/test_m1_entry.py`、`tests/cases/test_install_regression.py` |
| 75 | `assert (tmp_path / ".codex/skills/rail-review").is_symlink() == (not args)` | 同表达式 `tests/cases/test_install_regression.py:37` |
| 76 | `assert not (tmp_path / ".claude").exists()` | 同表达式 `tests/cases/test_install_regression.py:38` |
| 92 | `assert rule.is_symlink() and rule.samefile(ROOT / "rules/AGENTS.md")` | 同表达式 `tests/cases/test_install_regression.py:54`, `tests/cases/test_install_regression.py:63` |
| 101 | `assert rule.is_symlink() and rule.samefile(ROOT / "rules/AGENTS.md")` | 同表达式 `tests/cases/test_install_regression.py:54`, `tests/cases/test_install_regression.py:63` |
| 102 | `assert settings.read_text() == original` | 同表达式 `tests/cases/test_install_regression.py:64` |
| 103 | `assert backup.read_text() == "earlier backup"` | 同表达式 `tests/cases/test_install_regression.py:65` |
| 106 | `assert not rule.is_symlink() and not rule.exists()` | 同表达式 `tests/cases/test_install_regression.py:68` |
| 107 | `assert personal.read_text() == "My preferences\n"` | 同表达式 `tests/cases/test_install_regression.py:69` |
| 108 | `assert sibling.read_text() == "My other rule\n"` | 同表达式 `tests/cases/test_install_regression.py:70` |
| 109 | `assert (home / ".codex/skills/rail-review").is_symlink()` | 同表达式 `tests/cases/test_install_regression.py:71` |
| 125 | `assert str(rule) in error.value.stderr` | 同表达式 `tests/cases/test_install_regression.py:87` |
| 126 | `assert not (tmp_path / ".claude/settings.json").exists()` | 同表达式 `tests/cases/test_install_regression.py:88` |
| 127 | `assert not (tmp_path / ".claude/skills").exists()` | 同表达式 `tests/cases/test_install_regression.py:89` |
| 130 | `assert not rule.is_symlink() and rule.read_text() == "User rule"` | 同表达式 `tests/cases/test_install_regression.py:92` |
| 132 | `assert rule.is_symlink() and rule.readlink() == other` | 同表达式 `tests/cases/test_install_regression.py:94` |
| 134 | `assert other.read_text() == "User rule"` | 同表达式 `tests/cases/test_install_regression.py:96` |
| 158 | `assert not rule.is_symlink()` | 同表达式 `tests/cases/test_install_regression.py:120`, `tests/cases/test_install_regression.py:127` |
| 162 | `assert rule.read_text() == "updated"` | 同表达式 `tests/cases/test_install_regression.py:124` |
| 165 | `assert not rule.is_symlink()` | 同表达式 `tests/cases/test_install_regression.py:120`, `tests/cases/test_install_regression.py:127` |
| 166 | `assert not (home / ".codex").exists()` | 同表达式 `tests/cases/test_install_regression.py:128` |

## tests/test_language_packs.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 9 | `assert set(packs) == {"cpp", "ts", "py"}` | 同表达式 `tests/cases/test_language_regression.py:9` |
| 11 | `assert pack.checklist.is_file() and "name: rail-" not in pack.checklist.read_text()` | 同表达式 `tests/cases/test_language_regression.py:11` |
| 13 | `assert (pack.resources_dir / file).is_file()` | 同表达式 `tests/cases/test_language_regression.py:13` |
| 18 | `assert [p.lang for p in selected] == ["py", "ts"]` | 同表达式 `tests/cases/test_language_regression.py:18` |
| 19 | `assert cli.resolve_target_packs(repo, packs, "python,py") == [packs["py"]]` | 同表达式 `tests/cases/test_language_regression.py:19` |
| 22 | `assert cli.cmd_init(repo, selected) == 0` | 同表达式 `tests/cases/test_language_regression.py:22` |
| 23 | `assert "rail $@" in (repo / "Makefile").read_text()` | 同表达式 `tests/cases/test_language_regression.py:23` |
| 24 | `assert "kanban/PLAN.md" in (repo / "AGENTS.md").read_text()` | 同表达式 `tests/cases/test_language_regression.py:24` |
| 25 | `assert not (repo / "kanban/PLAN.md").exists()` | 同表达式 `tests/cases/test_language_regression.py:25` |
| 26 | `assert (repo / "biome.json").is_symlink() and (repo / "ruff.toml").is_symlink()` | 同表达式 `tests/cases/test_language_regression.py:26` |
| 27 | `assert "biome.json" not in subprocess.check_output(` | 同表达式 `tests/cases/test_language_regression.py:27` |
| 30 | `assert ".rail-unlock" in (repo / ".git/info/exclude").read_text()` | 同表达式 `tests/cases/test_language_regression.py:30` |
| 31 | `assert ".gemini-task" not in (repo / ".git/info/exclude").read_text()` | 同表达式 `tests/cases/test_language_regression.py:31` |
| 40 | `assert cli.cmd_init(repo, [cpp]) == 0` | 同表达式 `tests/cases/test_language_regression.py:40` |
| 41 | `assert (repo / "AGENTS.md").read_text() == "keep"` | 同表达式 `tests/cases/test_language_regression.py:41` |
| 42 | `assert (repo / ".clang-format").read_text() == "user"` | 同表达式 `tests/cases/test_language_regression.py:42` |
| 43 | `assert (repo / ".clang-tidy").readlink().name == "my-config"` | 同表达式 `tests/cases/test_language_regression.py:43` |
| 62 | `assert cli.guard_tests(root, [pack])` | 同表达式 `tests/cases/test_language_regression.py:62`, `tests/cases/test_language_regression.py:70` |
| 65 | `assert not cli.guard_tests(root, [pack])` | 同表达式 `tests/cases/test_language_regression.py:65`, `tests/cases/test_language_regression.py:68` |
| 68 | `assert not cli.guard_tests(root, [pack])` | 同表达式 `tests/cases/test_language_regression.py:65`, `tests/cases/test_language_regression.py:68` |
| 70 | `assert cli.guard_tests(root, [pack])` | 同表达式 `tests/cases/test_language_regression.py:62`, `tests/cases/test_language_regression.py:70` |
| 76 | `assert cli.cmd_check(repo, [ts]) != 0` | 同表达式 `tests/cases/test_language_regression.py:76` |
| 84 | `assert [p.lang for p in cli.resolve_target_packs(repo, packs)] == ["py"]` | 同表达式 `tests/cases/test_language_regression.py:84` |
| 85 | `assert packs["cpp"].module.detect(repo / "examples/cpp")` | 同表达式 `tests/cases/test_language_regression.py:85` |

## tests/test_prune.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 26 | `assert ab.decide_verdict(arm(before), arm(after)) == expected` | 同表达式 `tests/cases/test_prune_regression.py:26` |
| 64 | `assert result["verdict"] == expected and result["baseline"]["passed"] == 2` | 同表达式 `tests/cases/test_prune_regression.py:64` |
| 65 | `assert "redundant" in (repo / "AGENTS.md").read_text()` | 同表达式 `tests/cases/test_prune_regression.py:65` |
| 66 | `assert git("worktree", "list", "--porcelain").count("worktree ") == 1` | 同表达式 `tests/cases/test_prune_regression.py:66` |
| 81 | `assert {"biome", "tsc"} <= set(report["configured_tools"])` | 同表达式 `tests/cases/test_prune_regression.py:81` |
| 82 | `assert {` | 同表达式 `tests/cases/test_prune_regression.py:82` |
| 89 | `assert "体检" in format_markdown(report)` | 同表达式 `tests/cases/test_prune_regression.py:89` |

## tests/test_rail_delegate.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 24 | `assert parse_board(board)["A"].executor == expected` | 同表达式 `tests/cases/test_m4_delivery.py:243` |
| 25 | `assert validate(board, ["A"]) == ["A"]` | 同表达式 `tests/cases/test_m4_delivery.py:244` |
| 47 | `assert validate(board, batch) == batch` | 同表达式 `tests/cases/test_m4_delivery.py:266` |
| 73 | `assert json.loads(proc.stdout) == {` | 同表达式 `tests/cases/test_m4_delivery.py:292` |

## tests/test_release.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 14 | `assert re.fullmatch(r"\d+\.\d+\.\d+", version)` | 版本策略已变，现行约定见 `tests/ci/test_release_regression.py` |
| 20 | `assert json.loads((ROOT / path).read_text())["version"] == release_version()` | 版本策略已变，现行约定见 `tests/ci/test_release_regression.py` |
| 25 | `assert project["version"] == release_version()` | 版本策略已变，现行约定见 `tests/ci/test_release_regression.py` |
| 31 | `assert versions == [release_version()]` | 版本策略已变，现行约定见 `tests/ci/test_release_regression.py` |
| 38 | `assert f"# ai-engineering-rail {version} <!-- x-release-please-version -->" in readme` | 版本策略已变，现行约定见 `tests/ci/test_release_regression.py` |
| 39 | `assert f"tag=v{version}  # x-release-please-version" in readme` | 版本策略已变，现行约定见 `tests/ci/test_release_regression.py` |
| 40 | `assert '[ "$tag" = v0.1.0 ] && tag=v0.1' in readme` | 版本策略已变，现行约定见 `tests/ci/test_release_regression.py` |
| 41 | `assert 'git clone --branch "$tag" --depth 1' in readme` | 版本策略已变，现行约定见 `tests/ci/test_release_regression.py` |

## tests/test_release_guard.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 39 | `assert workflow.count("googleapis/release-please-action@") == 1` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 40 | `assert "skip-github-release: true" in workflow` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 41 | `assert "needs: check" in workflow and "group: release-main" in workflow` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 42 | `assert "ref: ${{ github.sha }}" in workflow` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 43 | `assert "python3 scripts/release_guard.py" in workflow` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 44 | `assert "if: steps.decision.outputs.mode == 'candidate'" in workflow` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 45 | `assert "ref: ${{ needs.prepare.outputs.candidate_sha }}" in workflow` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 67 | `assert kwargs.get("timeout") and not kwargs.get("shell")` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 69 | `assert args[:2] == ["git", "show"]` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 75 | `assert args[:2] == ["gh", "api"]` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 77 | `assert path.startswith(f"repos/{REPO}/")` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 97 | `assert "--paginate" in args and "--slurp" in args` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 99 | `assert "base=main" in path and "state=closed" in path` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 104 | `assert path.split("?")[0] == "releases"` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 110 | `assert path == f"issues/2/labels/{PENDING}"` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 113 | `assert method == "POST"` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 115 | `assert not self.tags and data == {"ref": "refs/tags/" + TAG, "sha": A}` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 119 | `assert self.tags == [self.tag(A)] and not self.releases` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 120 | `assert data == {**RELEASE, "make_latest": "true"}` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 123 | `assert path == "issues/2/labels" and data == {"labels": [TAGGED]}` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 124 | `assert self.releases and {"name": TAGGED} not in self.pr["labels"]` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 143 | `assert code == (1 if blocked else 0)` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 146 | `assert not result` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 157 | `assert github.execute() == "mode=candidate"` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 158 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 164 | `assert github.execute() == "mode=candidate"` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 165 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 169 | `assert github.execute() == "mode=publish"` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 170 | `assert github.writes == [` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 176 | `assert github.pr["labels"] == [{"name": "keep"}, {"name": TAGGED}]` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 177 | `assert github.execute() == "mode=complete"` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 178 | `assert len(github.writes) == 4` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 189 | `assert A in error and B in error and "#2" in error` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 190 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 195 | `assert github.execute() == "mode=skip"` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 196 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 202 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 208 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 214 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 231 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 251 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 261 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 267 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 273 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 279 | `assert github.writes == [("POST", "git/refs")]` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 290 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 296 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 305 | `assert github.writes[-1][1] == failure` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 309 | `assert github.writes[attempted][1] == failure` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 310 | `assert len(github.writes) == 5` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 311 | `assert github.tags == [github.tag(A)] and github.releases == [RELEASE]` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 312 | `assert github.pr["labels"] == [{"name": "keep"}, {"name": TAGGED}]` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |

## tests/test_release_retry.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 30 | `assert delays == expected` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 31 | `assert visible.call_count == 2 + len(expected)` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 32 | `assert github.writes.count(("POST", "releases")) == 1` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 33 | `assert github.writes.count(("POST", "git/refs")) == 1` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 34 | `assert ({"name": PENDING} in github.pr["labels"]) == exhausted` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 36 | `assert len(github.writes) == 2` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 46 | `assert not delays and visible.call_count == 2` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 47 | `assert github.writes == [("POST", "git/refs"), ("POST", "releases")]` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 56 | `assert not delays and visible.call_count == 2` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |
| 57 | `assert not github.writes` | 旧发布器实现已移除，现行行为见 `tests/ci/test_release.py`，部分恢复待验 |

## tests/test_review.py

| 旧行号 | 原断言 | 对照线索 |
| --- | --- | --- |
| 23 | `assert result.returncode == 2` | 同表达式 `tests/cases/test_review_regression.py:23`, `tests/ci/test_groups.py:91` |
| 24 | `assert "use rail review and select a host or independent Skill" in result.stderr` | 同表达式 `tests/cases/test_review_regression.py:24` |
| 28 | `assert cli.cmd_review(repo, [], staged=False) == 0` | 同表达式 `tests/cases/test_review_regression.py:28` |
| 29 | `assert not sentinel.exists()` | 同表达式 `tests/cases/test_m1_entry.py:169`, `tests/cases/test_review_regression.py:29` |
| 41 | `assert [p.lang for p in packs if f"### {p.lang}\n" in bundle] == expected` | 同表达式 `tests/cases/test_review_regression.py:41` |
| 42 | `assert "Semantic review pending" in bundle and "name: rail-" not in bundle` | 同表达式 `tests/cases/test_review_regression.py:42` |
| 55 | `assert all_changes.paths == ("a.py",) and all_changes.untracked == ("new.env",)` | 同表达式 `tests/cases/test_review_regression.py:55` |
| 56 | `assert "+working" in all_changes.diff and "+staged" in all_changes.diff` | 同表达式 `tests/cases/test_review_regression.py:56` |
| 57 | `assert "secret" not in all_changes.diff and "must-never" not in all_changes.diff` | 同表达式 `tests/cases/test_review_regression.py:57` |
| 59 | `assert not index.untracked and "+working" not in index.diff` | 同表达式 `tests/cases/test_review_regression.py:59` |
| 64 | `assert cli.cmd_review(repo, [], staged=False) == 7` | 同表达式 `tests/cases/test_review_regression.py:64` |
| 66 | `assert cli.cmd_review(tmp_path, [], staged=False) == 1` | 同表达式 `tests/cases/test_review_regression.py:66` |
| 69 | `assert cli.cmd_review(repo, [], staged=False) == 2` | 同表达式 `tests/cases/test_review_regression.py:69` |
| 71 | `assert "INCOMPLETE" in out and "truncated" in out` | 同表达式 `tests/cases/test_review_regression.py:71` |
