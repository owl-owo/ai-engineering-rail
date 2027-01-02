---
name: rail-commit
description: >-
  Stage and create independently verified atomic Git commits when the user or
  an upstream caller authorizes committing or splitting changes, with optional
  explicit push. Use when asked to commit, split changes into atomic commits,
  stage authorized edits cleanly, or commit and push after verification. Do
  not use for explaining or summarizing past commits, code review, bug fixing,
  PR creation, release management, or branch merging.
---

# rail-commit: Independently Verified Atomic Commits

Every commit must carry one clear, independently deliverable behavior that
builds, passes checks from its parent, and reverts cleanly in dependency
order. Always reply in the user's language while keeping commands, paths,
and Git identifiers exact.

## Scope & Triage

| Mode | Trigger Condition | Execution Path | Default Stop Point |
| :--- | :--- | :--- | :--- |
| **Single Commit** | One cohesive behavior; tree matches staged scope | Steps 1 -> 2 -> 3 | Report SHA and evidence |
| **Atomic Split** | Multiple behaviors or mixed authorized edits | Plan groups -> loop Steps 2-3 | Report each SHA + tree |
| **Commit + Push** | User explicitly requests pushing after commits | Steps 1-3, then Step 4 | Report remote branch/SHA |
| **Stop / Read-Only** | Explaining past commits, or mid-merge/rebase/detached | Do not commit; inspect/ask | Explain or confirm intent |

## Core Guardrails

- **Split by deliverable behavior, never by file type**: If an API change
  breaks callers, combine API, callers, and regression tests — or land a
  compatible step first. Never rely on a later commit to fix a broken one.
- **Protect uncommitted and pre-staged user work**: Stage only explicit
  authorized paths or hunks — never `git add -A` or `git add .`. Uncommitted
  files exist nowhere in Git history: never use `git stash`, `git restore`,
  `git checkout --`, `git clean`, or `git reset --hard` to clean the tree.
- **No secrets or stray files**: Exclude credentials, keys, `.env`, temp
  artifacts, and unrelated edits. If unrelated staged changes exist, isolate
  or stop (see [isolated verification](./references/isolated-verification.md)).
- **Fresh exact-snapshot verification**: Run gates on the exact staged tree
  without `--no-verify`, `-n`, or disabled hooks. A passing final tree never
  proves an intermediate commit passes; reuse results only for an identical
  snapshot, identical conditions, and complete evidence.
- **Push only when explicitly requested**: Never force-push (`--force`,
  `--force-with-lease`, `+ref`). Scan every commit in the push range for
  leaked secrets before pushing and verify the remote SHA afterward.

## Workflow

### 1. Inspect Repository State & Plan Groups

1. Inspect current state and recent commit convention:
   ```bash
   git status --short
   git diff --stat
   git diff --cached --stat
   git log --oneline -n 5
   ```
2. Separate pre-existing user work from authorized changes. If an unfinished
   `merge`, `rebase`, `cherry-pick`, `revert`, or unexpected detached HEAD
   exists, stop and confirm user intent before staging anything.
3. List each candidate commit's purpose, dependency order, required tests, and
   acceptance commands before staging.

### 2. Stage & Verify Each Candidate Commit

Repeat Steps 2-3 for every planned commit in dependency order:

1. Explicitly stage only this commit's authorized paths (for mixed files or
   pre-existing unrelated staged edits, read
   [references/isolated-verification.md](./references/isolated-verification.md)).
2. Inspect staged content and record the exact candidate parent and tree:
   ```bash
   git diff --cached --stat
   git diff --cached --check
   git rev-parse HEAD
   git write-tree
   ```
3. Confirm the working tree matches the candidate snapshot (no unstaged
   edits, untracked deps, or stale build artifacts). If differences exist or
   interference cannot be ruled out, verify the exact snapshot in a clean
   isolated worktree/copy preserving parent history and lockfile deps (see
   [isolated verification](./references/isolated-verification.md)).
4. Run required gates — prefer `bash scripts/checks/check_all.sh` when
   `scripts/checks/check_all.sh` exists, plus required builds, static checks,
   unit tests, and group acceptance checks. Record snapshot, commands, exit
   codes, test counts, and any unrun items.
5. If any required check fails or is missing, stop this commit immediately:
   diagnose, fix, or regroup, then re-verify from this commit.

### 3. Commit & Verify Post-Commit Integrity

1. Re-confirm `git rev-parse HEAD` and `git write-tree` still match the
   verified snapshot. Match repository language from `git log --oneline -n 5`
   using Conventional Commits and commit normally (never `--no-verify`).
2. Verify committed scope and tree integrity immediately afterward:
   ```bash
   git show --stat HEAD
   git status --short
   git rev-parse 'HEAD^{tree}'
   ```
3. Compare actual parent and `HEAD^{tree}` against the verified record. If
   pre-commit hooks modified files, review and re-verify before continuing
   (see [isolated verification](./references/isolated-verification.md)).

### 4. Optional Explicit Push

Run only when the user explicitly asked to push:

1. Confirm target remote, branch, and full commit range (`origin/<branch>..HEAD`).
2. Scan every commit in the push range for leaked keys, tokens, or secrets
   (a secret deleted in a later commit still remains in earlier history).
3. Push normally (no force flags) and confirm remote SHA matches `HEAD`:
   ```bash
   git push <remote> <branch>
   git ls-remote <remote> refs/heads/<branch>
   ```

## Delivery Format

```markdown
**Commits Created**:
- `<short-sha>` — `<subject>` (parent `<parent>`, tree `<tree>`)
  - Purpose & Scope: <behavior and key files>
  - Verification: <commands, exit codes, test counts, isolated/direct, unrun items>
**Remaining Working Tree**: <clean / exact list of unstaged or untracked items left intact>
**Push Status**: <not requested / pushed `<remote>/<branch>` verified at `<remote-sha>`>
```

## Stop-Loss & Handoff

- **Stop immediately** on any failed/missing required gate, inseparable
  conflict with user-staged changes, unexpected in-progress Git state, or
  leaked secret found in the push range. Report exact state and next options
  without discarding user work or bypassing hooks.
- **Scope boundary**: Do not create PRs, bump release versions, merge
  branches, or edit unrelated files unless separately authorized.

## Resources

- [references/isolated-verification.md](./references/isolated-verification.md):
  Read during Steps 2-3 when handling mixed-file hunk staging, pre-existing
  unrelated staged edits, isolated worktree verification of intermediate
  commits, or pre-commit hook mutations.
