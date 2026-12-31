[简体中文](README.md)

![ai-engineering-rail](assets/readme/hero-en.svg)

# ai-engineering-rail 0.2.1 <!-- x-release-please-version -->

Six engineering skills for Antigravity, Claude Code and Codex CLI. The plan assigns work to the main agent, a native subagent or the optional owl-delegate skill. Rail checks project changes and dispatch constraints locally. Runtime scripts use the Python standard library. Projects supply their own build and test tools.

The [acceptance scenarios](bak_docs/rule-scenarios.md) cover task handoffs, independent test design, review coverage, per-commit verification and changes to the rules. Other guides in Chinese cover [architecture and Skill handoffs](bak_docs/README.md), [script behavior and troubleshooting](scripts/README.md), and [a hands-on walkthrough in a temporary project](bak_docs/walkthrough.md).

The [proposed design](doc/README.md) covers the full workflow, planning and Skill evaluation.

## Install and uninstall

[Latest release](https://github.com/owl-owo/ai-engineering-rail/releases/latest) · [First release notes](bak_docs/releases/v0.1.md) · [Release guide for maintainers](bak_docs/release.md) (Chinese)

The installer sets up all three hosts by default. Append `--target antigravity`, `--target claude-code` or `--target codex` to install for a single host. Keep the checkout in place because the CLI and skills link to it.

The first release (0.1.0, tagged `v0.1`) predates the three executor options. To use them, install a release or checkout that includes the feature. Existing Codex installations need a rules refresh and a new session.

```sh
tag=v0.2.1  # x-release-please-version
[ "$tag" = v0.1.0 ] && tag=v0.1
git clone --branch "$tag" --depth 1 https://github.com/owl-owo/ai-engineering-rail.git
cd ai-engineering-rail
export RAIL_ROOT="$PWD"
bash scripts/install.sh
export PATH="$HOME/.local/bin:$PATH"
rail --help
# To uninstall, run bash scripts/install.sh --uninstall
```

All three hosts use the [same engineering rules](rules/AGENTS.md). Antigravity reads them from the enabled plugin. The installer refreshes a managed block in Codex's global AGENTS.md. For Claude Code, it links the rules at `~/.claude/rules/ai-engineering-rail.md`, links six skills and registers a PreToolUse hook.

To verify Claude Code rules, start a new session and check Memory files in `/context all`. The installer preserves personal CLAUDE.md files and stops if another file or link occupies the rule path. See [installation, verification and removal](scripts/README.md#claude-rules).

![Workflow](assets/readme/workflow-en.svg)

## Workflow

Native `/plan` starts with the user's scenario, checks project facts as needed and clarifies decisions that affect scope or acceptance. Rerun the installer and start a new session after upgrading.

1. **rail-init** runs `rail init` in the project. Keep existing project files. Use `--lang cpp,py,ts` or a subset to select packs.
2. **rail-run** works from the approved PLAN.md and BOARD.md. From the project root use `python3 "$RAIL_ROOT/scripts/route_check.py" --cards TASK-01`, with RAIL_ROOT set to the plugin checkout. Without --cards the script only checks structure. Parallel batches require 2–3 independent cards. Stop after three consecutive matching failures or eight failures overall.
3. [rail-fix-bug](skills/fix-bug/SKILL.md) checks defect evidence, repairs only authorized defects and verifies regressions. A failed card retains its original scope, ID and failure count.
4. **rail-review** runs local checks and prepares review material for the host. Default scope includes staged and unstaged tracked changes separately. `--staged` narrows the diff while checks still run on the working tree. Untracked names, binaries and diffs over 24,000 characters require follow-up. An incomplete bundle exits 2. Tool failures also propagate. Exit 0 does not certify semantic review.
5. **rail-commit** checks the actual index, isolates authorized changes and preserves unrelated work.
6. **rail-prune** audits instructions and compares isolated task replays. See the [M5 evaluation plan](bak_docs/M5-evaluation.md).

## Assign work

Break down the work first, then choose among the capabilities in the current session. Existing cards need no edits.

```markdown
- **`CSV-01` Define the export API** `[tier: medium | route: single | scope: api.md | depends: none]`
- **`CSV-02` Check callers** `[tier: low | route: single | executor: native | scope: export.py | depends: CSV-01]`
- **`CSV-03` Escape CSV fields** `[tier: medium | route: single | executor: owl-delegate | scope: escape.py | depends: CSV-02]`
```

Omit `executor` for the main agent (`main`). Use `native` for a host subagent. Only the third card calls the separately installed [owl-delegate](https://github.com/owl-owo/owl-delegate) skill. Without it, native subagents remain available where supported. Without either option, the main agent can work sequentially.

Approve assignments, recipients, files and read/write permissions once per plan. Ask again only for changes outside that scope. If ordinary delegated work could not start and nothing was written, the main agent takes over and records why. On execution errors, timeouts or partial writes, pause and notify the user. The main agent verifies the result before marking the card Done. See [handoff rules](skills/run/SKILL.md) and [CSV scenarios](bak_docs/rule-scenarios.md).

## Verify

Install Python 3.12, uv, Node 24, npm, a C++20 compiler, CMake, CTest, clang-format and clang-tidy. Run from the plugin root.

```sh
uv sync --frozen
npm ci --prefix examples/ts-smoke-demo
bash scripts/gate_check.sh
```

Use `rail format` to check formatting or add `--write` to apply it. Run `rail check` in a project. Review skipped checks separately. A local .rail-unlock or ALLOW_TEST_MODIFY=1 suppresses test protection. Verify in a clean, locked checkout.

See the [language pack interface](language-packs/README.md), [C++ queue](examples/cpp-smoke-demo/) and [TypeScript state machine](examples/ts-smoke-demo/).
