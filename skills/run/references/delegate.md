# External Delegation Interface (Reserved / Legacy Cards Only)

**Policy**: Do not assign or invoke `owl-delegate` for task-card
implementation dispatch — implementation defaults to `main` (or approved
host `native` subagents) to avoid weaker-model degradation. External
`owl-delegate` invocation is reserved for authorized L3 cross-model code
review (`rail-review`). The `executor: owl-delegate` parser field remains
supported for backward compatibility only.

Read this file ONLY when resuming or inspecting a legacy card that already
carries `executor: owl-delegate`.

## Handling Legacy `executor: owl-delegate` Cards

1. **Do not dispatch new external implementation runs**: Never start a fresh
   `owl-delegate` implementation request from this path, never recursively
   delegate, and never let an external process edit `kanban/BOARD.md`.
2. **Inspect prior state first**: Confirm the card status and check whether an
   earlier external request already ran or wrote files to the workspace.
3. **Controlled main-agent takeover**: If no external run started and the
   workspace has zero writes from it, the main agent may record the policy
   takeover and execute the card under `main` (keeping the same card ID,
   scope, AC, and failure count) when approved by the user/plan.
4. **Stop-loss on in-flight or partial writes**: If a legacy external request
   already wrote partial changes, timed out, or has an unclear receipt,
   preserve the workspace as-is, move the card to `Blocked`, and ask the user
   how to proceed before touching code.
