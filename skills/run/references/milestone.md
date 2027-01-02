# Milestone Delivery & Anomaly Retrospective

Compiled by the main agent on milestone completion or mid-way handoff. Lead
with goal attainment, blockers, and decisions needed from the user before
supporting evidence. For partial completion, mark only verified cards as done.
Never estimate missing test or cost numbers as zero.

Verify against the user's original request, round AC, and `kanban/TEST.md`
using raw reports from the exact target revision. Separate implementation
complete, test design coverage, and business-verified ratios (deduplicated
by business requirement). Mark missing proof as pending and excluded goals as
out-of-scope; old revisions and `Done` never prove a new revision passes. Note
whether verification was independent, what is authorized to commit or archive,
and where raw evidence lives.

## 1. Goals & Delivered Scope

- State achieved, unfinished, and deviated items vs. approved plan with causes.
- Summarize every card's actual scope and traceable proof (when verified but
  uncommitted, record working-tree state without fabricating commit SHAs).

| Card & Status | Actual Scope & Commit / Snapshot | AC, Command & Exit Code | Tests & Unrun Items | Remaining Risk / Decision |
| :--- | :--- | :--- | :--- | :--- |
| `<card-id>` | `<files & rev/tree>` | `<AC -> evidence>` | `<pass/fail/skip + reason>` | `<impact, owner, next step>` |

## 2. Anomalies & Recovery

- Group recurring failure fingerprints: affected cards, failing step, count,
  root cause, fix, and re-verification result (write `none` if clear; mark
  unconfirmed causes as hypotheses + verification method).
- For remaining `Blocked` cards: record threshold hit, reproducible input,
  attempts tried, impacted downstream cards, and unblock criteria (redact logs).
- Separate expected red verification runs, real failures, and incomplete
  review bundles; count only real failures without double-counting log copies.

## 3. Cost & Follow-Up Improvements

- Include verifiable timing, retry counts, or host-reported token/cost metrics
  with source when available; otherwise write `unknown` or omit (never guess
  or rank without reliable data). Flag abnormal waste with concrete evidence
  (e.g., repeatedly running identical gates on the same snapshot).
- List missing regression tests, candidate rule updates, and open watch items
  linked to task IDs or fingerprints, distinguishing project-specific notes
  from reusable lessons. Hand off rule candidates to `rail-prune` before
  changing any rule files.
