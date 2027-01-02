---
name: rail-init
description: >-
  Onboard a C++, Python, TypeScript, or mixed business repository to Rail or
  adapt its existing project rules and verification entry points. Use when
  initializing a repository with `rail init`, filling missing onboarding
  files, or wiring existing CI/build checks into project rules. Do not use
  for installing the plugin into host user directories, feature planning,
  code review, bug fixing, or atomic commits.
---

# rail-init: Minimal Repository Onboarding

Surface the repository's existing build, test, and acceptance entry points
for developers and hosts with minimal intrusion. Shared rules and runners
live in the plugin — the business repository only fills missing context.
Always reply in the user's language while keeping commands, paths, and
identifiers exact.

## Scope & Triage

| Mode | Trigger Condition | Execution Path | Default Stop Point |
| :--- | :--- | :--- | :--- |
| **Fresh Onboarding** | First-time setup of a supported repo | Steps 1 -> 2 -> 3 | Report files + check status |
| **Incremental Repair** | Repo already partially onboarded | Diff first -> fill gaps only | Report delta + check status |
| **Conflict / Blocked** | Wrong root, file conflict, or unignored links | Stop; report path & fix | No overwrite / no `.gitignore` edit |

## Core Guardrails

- **Preserve existing project infrastructure**: Keep existing rules,
  `Makefile`, language configs, and CI commands. Never create a parallel
  check pipeline just to unify naming, and never delete or overwrite user
  files on conflict (report path and purpose first).
- **Keep shared assets in the plugin**: Never copy generic workflows,
  language basics, formatting trivia, model configs, shared scripts, or
  language packs into the business repository.
- **Never pre-fill plans, tests, or approvals**: Initialization creates only
  a missing initial `kanban/BOARD.md`. Preserve any existing `PLAN.md`,
  `TEST.md`, `BOARD.md`, and working-tree edits; never fabricate plans,
  test cases, or approvals.
- **Protect shared Git ignores and tracked scope**: `rail init` registers
  local rule symlinks, `.rail-unlock`, and `kanban/` in `.git/info/exclude`.
  Never let local absolute paths, rule symlinks, `.rail-unlock`, or `kanban/`
  enter the committable area by accident, and never silently edit a shared
  `.gitignore`.
- **Separate generation from verification**: Never report project checks as
  passed when required tools are missing or skipped.

## Workflow

### 1. Verify Project Boundary & Existing Setup

1. Confirm the working directory is the real target project root (watch for
   monorepo subprojects, examples, and detached worktrees).
2. Inspect pre-existing state (run Git checks when in a Git repository):
   ```bash
   git status --short
   ```
   Inventory existing modifications, untracked files, project rules,
   `Makefile`, language configs, and the exact commands used by CI.
3. Check whether existing entry points already satisfy the goal; if already
   onboarded, identify and fill only missing pieces.

### 2. Run Minimal Initialization & Adapt Rules

1. Run `rail init` at the target project root (auto-detection checks config
   files first, then source files):
   ```bash
   rail init
   # If auto-detection misses or misidentifies languages:
   rail init --lang cpp,py,ts   # use the applicable subset
   ```
   For mixed repositories, verify every language requiring acceptance is
   included.
2. Inspect `AGENTS.md`, `kanban/BOARD.md`, `Makefile`, and local rule
   symlinks. If an existing `Makefile` lacks Rail targets, use the `rail`
   CLI directly while keeping existing business acceptance commands.
3. Update generated `AGENTS.md` to explain the separation of `PLAN.md`,
   `TEST.md`, and `BOARD.md`, replace template placeholders with project
   purpose, directory roles, project-specific constraints, and real
   verification commands, keep `[SAFETY-LOCK]` redlines, and note module
   scope/source for local exceptions.

### 3. Verify Checks, Ignores & Handoff

1. Run `rail check` plus any project-native required checks:
   ```bash
   rail check
   ```
   Record actual tools executed, test counts, and any missing required tools
   (list blockers clearly; never claim checks passed if a required tool is
   missing).
2. Compare before/after `git status --short` and actual diff. Inspect every
   local rule symlink and verify ignore provenance:
   ```bash
   git check-ignore -v -- <path>
   ```
   Nested subprojects or worktrees may not receive local `.git/info/exclude`
   entries automatically. If local absolute paths, rule symlinks,
   `.rail-unlock`, or `kanban/` appear in committable scope, stop handoff and
   explain how to resolve it without editing shared `.gitignore`.

## Delivery Format

```markdown
**Onboarding Status**: <files generated: yes/no> | <project checks passed: yes/no/blocked>
**Generated / Updated**: <exact paths created or edited>
**Preserved**: <existing rules, Makefile, CI configs, and user edits kept intact>
**Ready Commands**: <verified commands for check, review, and project-native tests>
**Verification & Ignore Audit**: <tools run, exit codes, test counts, missing blockers, and `git check-ignore` results>
```

## Stop-Loss & Handoff

- **Stop immediately** if the directory is not the intended project root, a
  file conflict requires overwriting user files, or unignored local symlinks/
  absolute paths/`.rail-unlock` enter tracked/committable scope. Report exact
  paths and options without modifying shared `.gitignore` or committing.
