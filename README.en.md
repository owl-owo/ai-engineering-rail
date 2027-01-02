<p align="center">
  <img src="./assets/readme/hero-en.svg" width="100%" alt="owl-rail — An engineering workflow for Antigravity, Claude Code, and Codex CLI connecting PLAN.md, TEST.md, and BOARD.md across planning, counterexample verification, scoped execution, and circuit-breaker guardrails">
</p>

<p align="center">
  <a href="https://github.com/owl-owo/owl-rail/releases/latest"><img src="https://img.shields.io/github/v/release/owl-owo/owl-rail?style=flat-square&color=34C77B&labelColor=171C24&label=release" alt="Latest release"></a>
  &nbsp;·&nbsp;
  <a href="README.md">简体中文</a>
  &nbsp;·&nbsp;
  <a href="#how-it-works">How it works</a>
  &nbsp;·&nbsp;
  <a href="#install">Install</a>
  &nbsp;·&nbsp;
  <a href="#quick-start">Quick start</a>
  &nbsp;·&nbsp;
  <a href="#six-entry-points">Six entry points</a>
  &nbsp;·&nbsp;
  <a href="doc/README.md">Docs</a>
</p>

**owl-rail** brings a verifiable engineering workflow to Antigravity, Claude Code, and Codex CLI: turn a request into an approved plan and counterexample tests, execute scoped task cards with cross-session resume and guardrails, then review and commit with evidence.

Three files anchor every handoff: **`kanban/PLAN.md`** captures goals, boundaries, and approval; **`kanban/TEST.md`** holds acceptance cases and pass criteria; **`kanban/BOARD.md`** tracks task scope, dependencies, and status. Save the handoff once reviewed, and carry out implementation strictly within your authorization. See the [workflow and handoff guide](doc/workflow.md) (Chinese).

## How it works

<p align="center">
  <img src="./assets/readme/workflow-en.svg" width="100%" alt="owl-rail dual-rail loop: upper rail runs rail-plan, rail-run, rail-review, and rail-commit for AI judgment, backed by lower-rail stdlib Python checks for handoff and batch validation, a 3/8 circuit breaker with rail-fix-bug, and language-pack checks with pre-tool hooks">
</p>

- **Align before editing**: `rail-plan` confirms the plan, counterexample tests, and card breakdown in a single review before any code changes happen.
- **Scoped, resumable, breaker-protected**: the three handoff files let new sessions verify state and resume safely; 3 consecutive repeats of the same error or 8 failures on a card automatically trip the circuit breaker and switch it to `Blocked`.
- **Single verification owner**: task cards run on the main agent (or host native subagents) by default, with the main agent verifying every case; the optional [owl-delegate](https://github.com/owl-owo/owl-delegate) is reserved for high-risk cross-model second-opinion review.

## Install

Install this branch's workflow from a source checkout:

```sh
git clone https://github.com/owl-owo/owl-rail.git
cd owl-rail
bash scripts/tools/install.sh
export PATH="$HOME/.local/bin:$PATH"
```

To install the [latest release](https://github.com/owl-owo/owl-rail/releases/latest), clone its tag first (for an [older release](https://github.com/owl-owo/owl-rail/releases), set `tag` to the exact tag name and follow that checkout's README):

```sh
url=$(curl -fsSL -o /dev/null -w '%{url_effective}' https://github.com/owl-owo/owl-rail/releases/latest)
tag=${url##*/}
git clone --branch "$tag" --depth 1 https://github.com/owl-owo/owl-rail.git
```

<details>
<summary>Single host, upgrade, and uninstall options</summary>

- **Install for one host**: append `--target antigravity`, `--target claude-code`, or `--target codex` to `install.sh` (all three hosts are linked by default).
- **Keep the checkout & upgrade**: the CLI and skills link directly to the checkout directory; after pulling updates, rerun `bash scripts/tools/install.sh` and start a new session.
- **Uninstall**: run `bash scripts/tools/install.sh --uninstall` from the checkout. If you previously installed the plugin under its former name, uninstall it with that version first. See the [installation guide](scripts/README.md) (Chinese).

</details>

## Quick start

Initialize Rail once in your project's root directory (preserves existing rules/files and detects languages automatically):

```sh
rail init
```

Then describe your task in plain language inside your host:

- **Plan a feature**: “Make a plan and acceptance cases for this feature.” — runs `rail-plan` (standalone or in native Plan mode) to clarify and save approved handoff files; once implementation is authorized, `rail-run` executes cards and resumes cleanly across sessions.
- **Fix a scoped bug**: “Fix the report date, changing only the report module.” — reproduces the defect, traces the root cause within scope, and verifies the fix.
- **Review changes**: “Review the current changes against the requirements and tests.” — runs read-only local checks, diffs, and risk checklists before reporting findings.

If auto-detection misses a language, follow the [rail-init setup guide](skills/init/SKILL.md).

## Six entry points

| Entry point | What it does |
| :--- | :--- |
| [rail-plan](skills/plan/SKILL.md) | Clarify requirements, review drafts, design counterexample cases, and save approved handoff files. |
| [rail-run](skills/run/SKILL.md) | Execute approved task cards, resume safely across sessions, and deliver milestones. |
| [rail-init](skills/init/SKILL.md) | Onboard a repository to Rail while preserving existing rules and checks. |
| [rail-fix-bug](skills/fix-bug/SKILL.md) | Reproduce a defect, trace its root cause, and verify the fix within scope. |
| [rail-review](skills/review/SKILL.md) | Run read-only checks and inspect diffs against requirements and risk checklists. |
| [rail-commit](skills/commit/SKILL.md) | Verify staged changes against test evidence and create authorized atomic Git commits. |

Runtime scripts use only the Python 3 standard library (zero third-party dependencies); projects supply their own build and test tools. Built-in [language packs](language-packs/README.md) support C++, Python, and TypeScript.

## Learn more

[Design & overview](doc/README.md) · [Workflow & handoff](doc/workflow.md) · [Plan & deliverables](doc/plan.md) · [Script guide](scripts/README.md) · [Test guide](tests/AGENTS.md) · [Sandboxed evals](evals/README.md) *(docs in Chinese)*
