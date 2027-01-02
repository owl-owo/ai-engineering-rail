---
name: rail-run
description: >-
  Execute approved kanban cards, safely resume in-progress or blocked work
  across sessions, enforce circuit-breaker failure accounting, and deliver
  verified milestones. Use when starting authorized cards from `kanban/BOARD.md`,
  resuming an approved task in a new session, or compiling milestone delivery
  evidence. Do not use for planning new requirements (`rail-plan`), status
  queries, casual Q&A, incidental kanban discovery, or standalone tool calls.
---

# rail-run: Authorized Card Execution & Safe Recovery

Run from the target business project root (`RAIL_ROOT` = two directories above
this skill's real directory). The main agent owns scope checks, acceptance,
failure accounting, and board updates. Always reply in the user's language
while keeping commands, paths, card IDs, and parser anchors exact.

## Scope & Triage

| Mode | Trigger | Path | Stop Point |
| :--- | :--- | :--- | :--- |
| **Start (`Todo`)** | Approved plan & dev auth; `Todo` cards | Steps 1 -> 2 -> 3 -> 4 | Verified / `Done` |
| **Resume** | New session on `In Progress`/`Blocked` | Step 1 (`--resume`) -> verify state | Resume, accept, or `Blocked` |
| **Deliver** | Milestone wrap-up or mid-way handoff | Read [milestone.md](./references/milestone.md) | Evidence-backed report |
| **Out of Scope** | Status query, Q&A, new planning | Answer read-only or use `rail-plan` | Zero claim or dispatch |

## Core Guardrails

- **Authorization first**: Require explicit dev approval, a passing
  `check_plan.py`, and satisfied project restrictions before starting.
  "Continue" never unlocks blocked cards, swaps executors, or expands scope.
- **Verify before resume**: Inspect prior request, receipt, diff, and
  `kanban/errors.json`. Unclear launch state, bare "paused" notes, or partial
  writes with unknown outcome must move to `Blocked` and stop.
- **One breaker file, strict halt**: Track failures only in `kanban/errors.json`
  (never switch paths on write error). **3 consecutive same errors or 8 total
  card failures** halt immediately — move card, boundary, AC, summary, and
  fingerprint to `Blocked` for a human. Never change card IDs or clear counts;
  missing state after known failure halts instead of assuming zero.
- **Clean context & decoupled tools**: Pass only the target card's minimal
  handoff, never full chat logs or sibling cards. Pass `rail-fix-bug`,
  `rail-review`, and `rail-commit` only facts, allowed scope, and verification
  rules (no card IDs, kanban, or counts); the main agent re-verifies and records.
- **Parallel safety**: Run 2-3 `parallel` cards max; confirm disjoint paths, no
  symlink aliases, and no shared DB, port, artifact, or interface conflicts
  (else serialize as `single`). Workers never write `kanban/BOARD.md` together.

## Workflow

### 1. Re-Verify State & Select Batch

1. Re-read `kanban/PLAN.md` approvals, `kanban/TEST.md` cases, target
   `kanban/BOARD.md` cards, and project rules. Check branch, working-tree edits,
   prerequisites, and AC; resolve contradictions first.
2. Run read-only checks from the project root (`IDS` = comma-separated batch,
   including main-agent cards; non-zero stops):
   ```bash
   python3 "$RAIL_ROOT/scripts/workflow/check_plan.py"
   python3 "$RAIL_ROOT/scripts/workflow/check_tasks.py" --cards "$IDS"          # Todo
   python3 "$RAIL_ROOT/scripts/workflow/check_tasks.py" --resume --cards "$IDS" # In Progress
   ```
   Scripts never grant approval. Any tripped entry in `kanban/errors.json` halts
   immediately; finish moving the card to `Blocked` if an earlier edit broke.
3. Column rules: `Todo` -> move to `In Progress` (keep route, executor, AC),
   re-read, launch once. `In Progress` -> check receipt & diff (accept if done,
   wait if in-flight, continue if main-owned; else `Blocked`). `Blocked` -> log
   cause/state/unblock terms; after normal unblock, return to `Todo` (unstarted)
   or `In Progress` (partial work) and re-verify (unrelated approved cards may
   still run). `Done` -> never rerun; old evidence proves only the old revision.

### 2. Scope Clean Context & Execute

1. Prefer a fresh context; when reusing a session, redefine the task with this
   5-item handoff (stop if old assumptions cannot be separated from facts):
   **Goal & Boundary** (card ID, expected/fail criteria, out-of-scope);
   **Authorized Scope** (editable paths, user edits, shared resources);
   **Constraints** (rules, contracts, visible inputs);
   **Verified Prerequisites** (commits, interfaces, artifacts, open facts);
   **Acceptance Method** (commands, expected output, stop triggers).
2. Follow `route` (`research+single`: read-only research first; when independent
   red-green isolation is required, read [red-green.md](./references/red-green.md)
   **before** authoring tests) and `executor`: `main` (default, handles most
   cards directly) or `native` (approved host subagent). **Do not invoke
   `owl-delegate` for task card dispatch** (reserved for L3 cross-model review
   only; if a legacy card carries `executor: owl-delegate`, read
   [delegate.md](./references/delegate.md) to take over or block). Log request
   ID, executor, scope, and output path; never recursively dispatch,
   redispatch, swap executors, or expand scope.

### 3. Handle Failures & Circuit Breaker

1. Separate real defects, environment issues, expected red tests, incomplete
   review bundles, and spec conflicts. Never auto-fix from read-only review, and
   never count incomplete bundles as test failures.
2. For confirmed, authorized defects (not tripped), invoke `rail-fix-bug` with
   repro steps, expected vs. actual diff, allowed files, logs, and regression
   needs (missing fix skill -> `Blocked`), then re-run failed step and all AC.
3. Run intermediate gates without `--card` and unset `CARD_ID`:
   ```bash
   env -u CARD_ID bash scripts/checks/check_all.sh
   ```
   Use `--card "$ID" --final` ONLY when all other AC pass and the gate is last
   (a passing gate does not excuse failed business AC).
4. Record each real failure once serially with unique `EVENT` (reuse on copies
   of the same run; new ID only on a new run):
   ```bash
   python3 "$RAIL_ROOT/scripts/workflow/failure_limit.py" record \
     --card "$ID" --event-id "$EVENT" --log-file "$LOG"
   ```
   Keep `  - 失败记录: <EVENT>` on the card (exact parser anchor; no counts).
   Exit `0` means recorded and not tripped (fix root cause first); non-zero halts.

### 4. Accept, Reset & Deliver

1. Diff against start state (separate agent vs. user edits), verify every AC and
   `kanban/TEST.md` case (never alter approved expectations), use `rail-review`
   in a fresh read-only context when review is needed (record isolation mode),
   and log commands, exit codes, test counts, unrun items, and risks.
2. Once all AC pass, reset the breaker if the final gate did not already reset:
   ```bash
   python3 "$RAIL_ROOT/scripts/workflow/failure_limit.py" reset \
     --card "$ID" --accepted
   ```
   If reset fails, keep `In Progress` and report. On success, remove the active
   `失败记录:` line, commit via `rail-commit` if authorized (unauthorized commit
   AC cannot mark `Done`), then move the card to `Done`.
3. Report blockers or budget overruns immediately; for milestone delivery or
   mid-way handoff, read [milestone.md](./references/milestone.md).

## Resources

- [references/delegate.md](./references/delegate.md): Reserved legacy interface
  only — read if an existing card still carries `executor: owl-delegate`
  (takeover or block; do not dispatch new implementation cards externally).
- [references/red-green.md](./references/red-green.md): Read BEFORE authoring
  tests when the approved plan requires independent red-green isolation.
- [references/milestone.md](./references/milestone.md): Read on milestone
  delivery or mid-way handoff to compile goal attainment, evidence, and risks.
