[简体中文](README.md)

![owl-rail: organize work from request to delivery with a plan, tests and a board](assets/readme/hero-en.svg)

# owl-rail

[![Latest release](https://img.shields.io/github/v/release/owl-owo/owl-rail)](https://github.com/owl-owo/owl-rail/releases/latest)

An engineering workflow for Antigravity, Claude Code and Codex CLI: turn a request into a plan and acceptance cases, work through task cards, then review and deliver. Task cards run on the main agent by default (or host native subagents when needed); the separately installed [owl-delegate](https://github.com/owl-owo/owl-delegate) is reserved for high-risk cross-model code review (parser interface preserved).

Three files connect the work: **PLAN.md** records the approach, **TEST.md** holds acceptance cases, and **BOARD.md** tracks tasks and their status. Save the plan after review and carry out development within the user's authorization. See the [workflow and handoff guide](doc/workflow.md) (Chinese).

## Install

Install this branch's workflow from a source checkout:

```sh
git clone https://github.com/owl-owo/owl-rail.git
cd owl-rail
bash scripts/tools/install.sh
export PATH="$HOME/.local/bin:$PATH"
```

The installer sets up all three hosts by default. To select one, append `--target codex`, `--target claude-code` or `--target antigravity` to the install command. Keep the checkout: the CLI and skills link to it. After upgrading owl-rail, rerun the installer and start a new session. If you installed the plugin under its former name, uninstall it with that version first. The current installer leaves those links and rules untouched.

To install the [latest release](https://github.com/owl-owo/owl-rail/releases/latest), clone its tag with the commands below. For an [older release](https://github.com/owl-owo/owl-rail/releases), set `tag` to its exact tag name. Follow the README in that checkout, as script paths can differ.

```sh
url=$(curl -fsSL -o /dev/null -w '%{url_effective}' https://github.com/owl-owo/owl-rail/releases/latest)
tag=${url##*/}
git clone --branch "$tag" --depth 1 https://github.com/owl-owo/owl-rail.git
```

To uninstall, run `bash scripts/tools/install.sh --uninstall` from the checkout. See the [installation guide](scripts/README.md) (Chinese).

## Get started

Initialize Rail in your project's root directory:

```sh
rail init
```

Then describe a task in your host, for example:

- “Make a plan and acceptance cases for this feature.”
- “Fix the report date, changing only the report module.”
- “Review the current changes against the requirements and tests.”

Use `rail-plan` (standalone or inside native Plan) to clarify and review the approach; after approval, save the three handoff files and run authorized cards with `rail-run`. When resuming, inspect the existing task state and results first. Initialization preserves existing project files and detects languages from configuration, then from source files when no configuration matches. If detection misses a language, see the [setup guide](skills/init/SKILL.md). Failure counts are stored in `kanban/errors.json`; old state files are neither read nor migrated.

## Six entry points

| Entry point | What it does |
| --- | --- |
| [rail-plan](skills/plan/SKILL.md) | Clarify requirements, review drafts, design acceptance cases and save approved handoff files. |
| [rail-run](skills/run/SKILL.md) | Execute approved task cards, resume safely across sessions and deliver milestones. |
| [rail-init](skills/init/SKILL.md) | Set up Rail while preserving existing project rules and checks. |
| [rail-fix-bug](skills/fix-bug/SKILL.md) | Reproduce a defect, trace its cause and verify the fix. |
| [rail-review](skills/review/SKILL.md) | Collect local checks and change material for review. |
| [rail-commit](skills/commit/SKILL.md) | Check the index and create authorized atomic commits. |

Runtime Python scripts use the standard library; projects supply their own build and test tools. Rail provides [language packs](language-packs/README.md) for C++, Python and TypeScript.

## Learn more

[Design and documentation](doc/README.md) · [Plan and handoff files](doc/plan.md) · [Test guide](tests/AGENTS.md) · [Sandboxed evals](evals/README.md) · [Script guide](scripts/README.md) (Chinese)
