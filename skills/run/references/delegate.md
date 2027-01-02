# External Delegation (`executor: owl-delegate`)

Read ONLY for cards explicitly assigned `executor: owl-delegate`. Never
recursively delegate, and never let the delegated executor edit
`kanban/BOARD.md`. Before dispatching, confirm the card is already claimed
in `In Progress` and check the status of any prior request first.

## Dispatch & Verification Flow

1. **Verify target authorization**: Match recipients against the approved
   plan. When only one target is approved, pass `--target`; before using
   `--tier`, verify **every** candidate in that tier is approved (tier never
   grants permission). If approval is missing or an irreplaceable target is
   unavailable, move the card to `Blocked` and explain the gap.
2. **Issue one clean `run` request**: Follow the independent skill's v1
   interface. Include only this card's goal and required AC in `task`, and
   only approved shared files in `scope` (read-only by default). List
   editable UTF-8 files explicitly and never mix read-only inputs into
   writable paths. Keep shell commands, deletions, renames, builds, and tests
   on the main host.
3. **Verify results independently**: When results return (including
   `completed`), inspect the actual file diff first, then re-verify against
   the card's original `kanban/TEST.md` cases on the main host. Skipped
   candidates are not individually counted as card failures.
4. **Controlled main-agent takeover**: Only when the request is confirmed
   **unstarted with zero writes** AND the approved plan allows main-agent
   fallback for an ordinary task, the main agent may log the reason and take
   over using the same card ID, permissions, and failure count. Otherwise move
   the card to `Blocked`.
5. **Stop-loss on anomalies**: On timeout, missing receipt, partial writes,
   unclear outcome, or invalid config, preserve the workspace as-is, move the
   card to `Blocked`, and notify the user. Never auto-retry, auto-rollback, or
   re-assign. Resume only after confirming the prior executor stopped,
   checking actual diffs, and receiving the user's decision.
