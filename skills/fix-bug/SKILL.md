---
name: rail-fix-bug
description: >-
  Diagnose and fix authorized code defects, regressions, flaky tests, and
  delegated task failures handed off with failure logs and allowed file scope.
  Use when debugging broken behavior, unexpected errors, test failures,
  performance regressions, or repairing a confirmed bug delegated by an
  upstream caller. Do not use for code review, feature planning, or pure
  refactoring without a defect; when asked only to explain or investigate,
  stop after read-only diagnosis without editing code.
---

# rail-fix-bug: Root-Cause Code Defect Fixing

Build a minimal feedback loop that reliably catches the target symptom, then apply the smallest fix where the bad state first originates. Guessing patches without reproduction and a verified causal chain only masks the fault and invites regressions. Always reply in the user's language while keeping commands, paths, and identifiers exact.

## Scope & Triage

| Mode | Trigger Condition | Execution Path | Default Stop Point |
| :--- | :--- | :--- | :--- |
| **Quick Fix** | Cause and exact edit are already clear (e.g., confirmed typo) | Verify text -> edit -> run fast targeted test | 2-3 sentence summary |
| **Standard Fix** | Unknown error, wrong output, edge failure, flake, or regression | Run Steps 1-4 below | Report in Delivery Format |
| **Delegated Fix** | Caller supplies repro steps, logs, diff, allowed paths, and checks | **Reproduce first**, stay strictly in scope, run Steps 1-4 | Return evidence to caller |
| **Read-Only Diagnosis** | Asked only to explain, advise, or investigate without edit authority | Run Steps 1-2 only (no business code edits) | Stop after root-cause report |

## Core Guardrails

- **Reproduce yourself with before/after evidence**: Even when an upstream caller provides logs, reproduce the failure locally before editing, then rerun the exact same command after fixing. If reproduction fails, report checked facts, unverified hypotheses, and missing evidence — never claim fixed.
- **Fix at the source; reject fake fixes**: Repair where corrupted data or invalid state is first created. Never mask causes with shallow null guards, swallowed exceptions, arbitrary timeouts/retries, or widened types.
- **Protect existing tests and user edits**: Preserve existing assertions. Never weaken assertions or inject `skip`, `only`, or `xfail`; modifying old tests requires explicit human approval. When expectations conflict, confirm intended behavior with a concrete example first, and preserve unrelated user changes.
- **Respect scope and delegation boundaries**: Edit only authorized paths. If the root cause lies outside allowed scope, stop editing immediately and report the exact location and impact. Never spawn recursive dispatches, expand scope, alter long-term rules, or auto-commit/push without authorization.
- **Zero debug residue and redacted output**: Prefix every temporary probe log with a unique tag (e.g., `[DEBUG-a4f2]`), grep-remove all probes and scratch scripts before delivery, and redact secrets, tokens, or auth headers from shown outputs.

## Workflow

### 1. Build a Minimal Feedback Loop

1. Reuse an existing failing test, raw failure log, or caller-supplied repro command; if coverage is missing, add a minimal regression that reliably fails on the target symptom (red-capable). When automation is infeasible, record repeatable steps and pass/fail criteria.
2. Shrink inputs and steps until every remaining piece is load-bearing; for flaky bugs, stabilize environment variables or amplify the reproduction rate first.
3. Run the repro command independently before touching production code and capture the failing output:
   ```bash
   <repro-command>
   ```
4. If required dependencies, permissions, or samples are missing, report the gap and stop rather than guessing.

### 2. Locate the Earliest Deviation

1. Keep business behavior unchanged during diagnosis. For non-trivial bugs, list 2-3 falsifiable hypotheses ("if X is the cause, changing Y will produce Z") and test one variable at a time.
2. Choose the entry angle by symptom (for complex cases, read [advanced root-cause methods](./references/root-cause-methods.md)):

| Symptom | Primary Entry Angle |
| :--- | :--- |
| Regression after upgrade or change | Compare working vs. failing versions on identical input; in Git repos, bisect in an isolated worktree |
| Wrong output or boundary error | Trace data and state backward from the failure to the first site producing the bad value |
| Flaky, batch failures, or slowdown | Cluster by error fingerprint or profile stage timings; isolate shared causes or waste first |

3. Root cause is confirmed only when you have both: (a) a complete causal chain (`trigger -> path:line -> observed failure`) and (b) an explanation for why the working control case does not fail.

### 3. Minimal In-Scope Fix & Sibling Sweep

1. Make the smallest edit at the origin of the defect without bundled refactoring. Before changing external behavior, data formats, or high-risk paths, verify authorization and rollback terms.
2. Place any new regression test at a **correct seam** that exercises the real defect pattern. If architecture lacks a sound seam, report that gap explicitly instead of writing a misleading shallow test.
3. Ask why the mistake occurred. If it stems from a misuse-prone API or duplicated logic, search the codebase by **root-cause pattern** (not error text) for sibling sites. Fix only authorized matches; list out-of-scope hits with location and impact.

### 4. Independent Verification & Cleanup

1. Rerun the exact Step 1 command with the same input and criteria, verify key intermediate state, and run relevant regressions plus required project checks. Against an isolated baseline when needed, confirm new regressions catch the original bug. For flakes, report run count and conditions.
2. Remove all `[DEBUG-...]` logs and temporary scripts. Inspect final edits (using `git diff` when in a Git repo) to ensure zero stray changes or untouched user work loss.

## Delivery Format

Use this structure (write `unknown` or `not run` for missing items; never fabricate results):

```markdown
**Conclusion & Root Cause**: <one-line verdict + `path:line`>
**Causal Chain**: <trigger -> state transition -> symptom; why control case succeeds>
**Changes Made**: <modified files and minimal change summary>
**Sibling Sweep**: <isolated case / matches found by root-cause pattern and disposition>
**Verification Evidence**: <before-fix failure, after-fix pass, commands, exit codes, and scope>
**Unverified & Suggestions**: <missing env, out-of-scope risks, or prevention check ideas; `none` if clear>
```

## Stop-Loss & Handoff

- **Mandatory stop-loss**: After 2 consecutive refuted hypotheses or 2-3 failed fix attempts on the same issue, stop editing immediately. State the shared hidden assumption in one sentence and design a single observation to falsify it. If each fix triggers a new failure elsewhere, stop patching and escalate the underlying architecture/design concern to the user or caller.
- **Boundary handoff**: When the root cause sits outside allowed scope, needs cross-module design tradeoffs, or warrants a new automated guard, report locations and recommendations to the user or caller without editing unauthorized files.

## Resources

- [references/root-cause-methods.md](./references/root-cause-methods.md): Read on demand during Step 2 for isolated `git bisect`, multi-layer boundary tracing, flaky test amplification, batch failure clustering, or performance profiling.
