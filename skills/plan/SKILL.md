---
name: rail-plan
description: >-
  Plan new engineering requirements, critique existing design drafts against
  real code, design counterexample tests, and save verified kanban handoff
  artifacts when authorized. Use when clarifying a feature or refactor,
  reviewing a technical plan draft, or saving approved `kanban/PLAN.md`,
  `TEST.md`, and `BOARD.md` handoff files — in standalone sessions or native
  Plan mode. Do not use for executing approved tasks, resuming cards, status
  queries, code review of diffs, bug fixing, atomic commits, repo onboarding,
  or prompt rule pruning.
---

# rail-plan: Code-Verified Planning & Handoff

A plan is the set of decisions an implementer cannot safely guess — never
pre-written code or vague prose. Verify repository facts first, resolve
user-visible tradeoffs before drafting, and never cross from planning into
unauthorized edits or execution. Always reply in the user's language while
keeping commands, paths, identifiers, and parser-required anchors exact.

## Scope & Triage

| Mode | Trigger Condition | Execution Path | Default Stop Point |
| :--- | :--- | :--- | :--- |
| **L1 Lightweight** | Clear single-point tweak or small local edit | Check code -> brief chat plan | Confirm in chat; no kanban |
| **L2 Standard Plan** | Feature work or product/API tradeoffs | Steps 1-4; save only if approved | Chat draft or verified save |
| **L3 High-Risk** | Concurrency, storage/migration, auth, API, multi-module | L2 + 5 blind spots + rollback | Full draft + red-green check |
| **Plan Review** | Existing plan draft supplied for critique | 4 falsifications + 5 blind spots | Gap list + revision advice |

## Core Guardrails

- **Strict four-layer authorization**: Separate (1) clarifying, (2) confirming
  plan content, (3) saving `kanban/` docs, and (4) starting development. Never
  edit business code, run dev tasks, test-dispatch cards, or simulate host
  approval.
- **Look before you ask**: Read project `AGENTS.md`, relevant code, tests,
  and commands first. Never ask what the repo answers; in empty or non-Git
  repos, state unknowns explicitly and do not rely on Git until confirmed.
- **Decisions, not code transcripts (Three Don'ts)**: Never paste large
  implementation blocks (pin file roles, key signatures, and exact boundary
  values only); never list bare filenames without plain-language behavior;
  never write empty filler ("handle edge cases", "add tests").
- **Resolve risks in design, not footnotes**: A warning note never prevents
  harm. Handle compatibility, failure recovery, and rollback inside the design
  and AC — or put the tradeoff explicitly to the user.
- **Stop cleanly at save**: If only saving is authorized, stop once
  `check_plan.py` passes and note in `kanban/PLAN.md` that execution is not
  yet approved.

## Workflow

### 1. Ground in Code & Falsify Assumptions

1. Inspect repo rules, code paths, callers, and existing tests. Verify four
   facts before proposing changes:
   - Does the reported symptom actually prove the assumed cause?
   - Is current behavior intentional (comments, tests, docs, commits)?
   - What runtime flags, configs, migrations, or live state does it rely on?
   - Who loses working behavior (callers, saved data, older clients)?
2. On L2 high-risk, L3, or Plan Review, run the **5 blind-spot probes**:
   existing data/legacy formats; concurrent/dual-process runs; other callers
   & check-then-use gaps; half-failed execution on rerun; rare/empty/zero
   branches.
3. Ask only unresolved tradeoffs that change user-visible behavior, scope,
   risk, or AC — **one highest-impact question at a time** with your
   recommendation, rationale, and cost (typically 3-5 turns total; stop once
   clear).

### 2. Draft the Plan & Counterexample Tests

1. Open formal plans with a plain-language **"My Understanding"** section
   (current state, goal, visible change, out-of-scope; one line for L1).
2. Document key decisions, rationale, numbered observable AC (`A1`, `A2`...),
   verification commands, and human checkpoints proportional to complexity.
3. Challenge the draft with **counterexamples** that satisfy the text yet fail
   user intent (late async feedback, retries, stale messages, event order).
   Check existing tests first; if optional `owl-qa` is provided in-session,
   you may request draft cases without scanning user dirs or creating a repo
   store — otherwise use this built-in method directly.
4. Clarify ambiguities exposed by counterexamples and update AC + tests
   together before slicing cards.

### 3. Slice Cards, Self-Review & Present Once

1. For L2/L3 plans needing persistent handoff or multi-card execution, read
   [references/handoff-artifacts.md](./references/handoff-artifacts.md) for
   vertical-slice cards (or Expand-Contract batches for wide refactors) and
   high-risk independent red-green evaluation.
2. Self-review before presenting: every AC maps to tests and an owning card;
   cross-card interfaces match; zero filler ("TBD", "handle errors"); unique
   card IDs, valid relative scopes, acyclic deps; explicit recipients, shared
   files, per-file permissions, and fallbacks.
3. Present plan, full test cases, card draft, and open choices **in one
   reviewable package**.

### 4. Save & Verify Handoff (Only When Authorized)

1. If the user only wants the plan, deliver in chat and stop.
2. When saving is authorized and writes are allowed, follow
   [references/handoff-artifacts.md](./references/handoff-artifacts.md) to
   preserve in-flight/blocked conventions, write `kanban/{PLAN,TEST,BOARD}.md`
   with matching `rail-plan` revision tags and exact parser anchors, re-read
   all three files, and verify from the business project root (`RAIL_ROOT` =
   two levels above this skill's real directory):
   ```bash
   python3 "$RAIL_ROOT/scripts/workflow/check_plan.py"
   ```
3. On partial write, missing tag, or check failure, keep files intact, report
   gaps, and verify approved intent before fixing.

## Delivery Format

```markdown
## My Understanding
<plain-language current state, goal, visible change, and out-of-scope>

## Plan & Key Decisions
- <decision, rationale, affected modules + plain-language role, rollback>
- Blind spots: <existing data, concurrency, callers, partial failure, edges>

## Acceptance Criteria
- A1 <premise, observable outcome, forbidden behavior>

## Test Cases & Card Draft (L2/L3)
<counterexample test table + card draft, or `L1 dialogue only`>

## Decisions & Authorization Needed
- Open choices: <1 recommended option + cost per item, or `none`>
- Requested approval: <confirm only / save `kanban/` / save & run `rail-run`>
```

## Stop-Loss & Handoff

- **Stop** when key facts cannot be verified (mark unknowns), feasibility
  hinges on an unverified assumption (propose a minimal read-only check/spike
  first), or `check_plan.py` fails.
- **Handoff**: Only when both saving and execution are approved and
  `check_plan.py` passes, hand off cleanly to `rail-run` without re-planning.

## Resources

- [references/handoff-artifacts.md](./references/handoff-artifacts.md): Read
  during Steps 3-4 for L2/L3 `kanban/` schemas, exact `check_plan.py` /
  `read_board.py` anchors, vertical slicing & Expand-Contract rules,
  parallel/delegation permissions, and safe saving.
