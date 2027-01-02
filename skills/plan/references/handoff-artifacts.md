# Kanban Handoff Artifacts, Card Slicing & Verification

Read during Steps 3-4 when an L2/L3 plan needs persistent `kanban/` handoff
files or multi-card execution. Resolve `RAIL_ROOT` as two directories above
this skill's real directory.

---

## 1. Exact Machine-Parsed Anchors (`check_plan.py` & `read_board.py`)

Even when drafting in English or Chinese, preserve these exact parser anchors
verbatim in the generated business-project files:

1. **Matching revision tag** right after the H1 title in all three files:
   `<!-- rail-plan: EX-v1 -->` (bump revision ID whenever a new round or
   cross-file acceptance contract changes; the tag detects mixing only and
   never grants approval).
2. **`kanban/PLAN.md`**:
   - Exact heading `## 验收标准` followed by `- A1 <premise, observable outcome, forbidden behavior>` lines (unique `A1`, `A2`, ...).
   - Explicit authorization section stating approved scope (if save-only, state
     explicitly that execution is not yet approved).
3. **`kanban/TEST.md`**:
   - 4-column Markdown table: unique case ID at start of col 1 (`EX-T1 ...`),
     referenced AC IDs in the last column (`A1, A2`). Keep all 4 cells
     non-empty. Reuse existing tests by writing full steps and expectations;
     never backfill runtime outputs as expected behavior.
4. **`kanban/BOARD.md`**:
   - Exact columns `## Todo`, `## In Progress`, `## Blocked`, `## Done`.
   - Single-line card metadata + 2-space indented body with exact `验收用例:`
     line listing every case ID for active cards.

### Minimal Valid Specimens (Verified Against `check_plan.py`)

**`kanban/PLAN.md`**:
```markdown
# Example Feature Plan
<!-- rail-plan: EX-v1 -->

## 验收标准
- A1 Duplicate submit with identical request ID charges once and returns the original receipt; never double-charge.

## Approved Scope
- Authorized: save plan artifacts only (execution NOT yet approved).
```

**`kanban/TEST.md`**:
```markdown
# Example Feature Tests
<!-- rail-plan: EX-v1 -->

| Case & Goal | Input & Steps | Expected & Forbidden | AC |
| :--- | :--- | :--- | :--- |
| EX-T1 Prevent duplicate billing | Submit the same order ID twice | Charge once; verify both receipts and ledger | A1 |
```

**`kanban/BOARD.md`**:
```markdown
# Task Board
<!-- rail-plan: EX-v1 -->

## Todo
- **`EX-01` Enforce idempotent submit** `[tier: medium | route: single | executor: main | scope: src/bill.py,tests/test_bill.py | depends: none]`
  - 验收用例: EX-T1
  - Implement idempotency check per A1; verify via `pytest tests/test_bill.py`. Do not call prod endpoints.

## In Progress
## Blocked
## Done
```

---

## 2. Card Slicing & Routing Rules

- **Split only when justified**: Create separate cards only for independent
  deliverables, prerequisite outputs, or distinct permission boundaries. Keep
  historical completed cards separate from the current round.
- **Vertical slices by default**: Cut narrow, end-to-end verifiable behavior
  paths sized for one clean context window rather than horizontal technical
  layers.
- **Wide refactor exception (Expand-Contract)**: For mechanical symbol/schema
  renames with wide blast radius, sequence as (1) expand with new form
  alongside old, (2) migrate callers in green batches blocked by expand, and
  (3) contract/remove old form blocked by every migrate batch.
- **Metadata fields**:
  - `tier`: `low` (clear mechanical edit), `medium` (standard dev), `high`
    (high-risk judgment). Tier never grants permissions.
  - `scope`: comma-separated relative POSIX paths only (no absolute paths,
    no `..`, no `:`). `scope` is not automatically an external-share list.
  - `depends`: `none` or comma-separated card IDs (must exist and be acyclic).
  - `route`:
    - `single` (default);
    - `research+single`: read-only investigation first, then single implementer
      (e.g., tracing >=5 files or long logs);
    - `parallel`: 2-3 cards per batch; pre-verify disjoint paths, no symlink
      aliases, and no shared DB, port, generated artifact, or interface
      conflict (fall back to `single` if shared state exists).
  - `executor`:
    - `main` (default when omitted): main agent executes directly — use for
      most cards so implementation never degrades on weaker external models;
    - `native`: approved host native subagent (for isolated or `parallel`
      cards);
    - `owl-delegate`: parser interface reserved for legacy compatibility only
      — **do not assign to new implementation cards** (external cross-model
      delegation is reserved for L3 high-risk code review only). Never
      test-dispatch during planning.
- **Independent red-green verification**: Flag high-risk cards explicitly in
  the plan when specification-first isolated test authoring is required.

---

## 3. Safe Save & Verification Sequence

1. Re-read project restrictions, existing `kanban/` files, and working-tree
   changes. Preserve conventions relied on by any in-flight or blocked cards;
   never overwrite unrelated user work.
2. Update `kanban/PLAN.md`, `kanban/TEST.md`, and `kanban/BOARD.md` with one
   consistent `<!-- rail-plan: ... -->` tag. Only update card progress on
   existing cards; if changing ownership of in-flight work, confirm only the
   delta beyond prior authorization.
3. Re-read all three files against the approved scenarios and run from the
   business project root:
   ```bash
   python3 "$RAIL_ROOT/scripts/workflow/check_plan.py"
   ```
4. If writes are partial, legacy files lack a revision tag, or `check_plan.py`
   fails, leave files intact, report exact gaps, and verify approved content
   before repairing. Stop after verified save unless execution is approved.
