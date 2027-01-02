# Advanced Root-Cause Debugging Methods

Read on demand when single-file inspection does not isolate the root cause. State a falsifiable prediction before each probe, change one variable at a time, and remove all temporary logs and worktrees afterward.

---

## 1. Regression Bisection in an Isolated Worktree (Git Repos Only)

Confirm the project is a Git repository with known good and bad commits. When few commits separate them, inspect `git log --oneline <good>..<bad> -- <path>` and `git diff` directly. For large spans, run `git bisect` inside a detached worktree so the user's working tree and index stay untouched:

```bash
git worktree add --detach /tmp/bisect-repro <bad-commit>
cd /tmp/bisect-repro
git bisect start <bad-commit> <good-commit>
git bisect run <repro-command>
git bisect reset
cd -
git worktree remove --force /tmp/bisect-repro
```

- **Uncommitted repro scripts**: Copy into the temp worktree under a new filename so checkout switches never collide with tracked files.
- **Exit codes**: `0` = good, `1-127` (except `125`) = bad, `125` = untestable/unbuildable commit (skip).
- **Dependencies**: Detached worktrees lack untracked caches; ask before installing dependencies or hitting the network.
- Read the full diff of the identified commit to confirm causality rather than trusting its commit message alone.

---

## 2. Multi-Layer Boundary Probing & Backward Data-Flow Tracing

When failures surface deep in a call stack or across process/service boundaries (e.g., API -> Service -> DB, CI -> Build -> Signing):

1. **Instrument every boundary once**: Log inputs, outputs, and relevant config/env at each layer entry and exit using a unique `[DEBUG-<id>]` prefix (redact secrets).
2. **Isolate the broken seam in one run**: Find the exact boundary where layer N outputs valid state and layer N+1 receives or emits corrupted state, then inspect only that seam.
3. **Trace backward to origin**: Walk callers upward from the first bad value until you reach the original producer and fix there.

---

## 3. Flaky & Non-Deterministic Test Stabilization

A 1% flake rate is nearly undebuggable; raise reproduction rate first, then eliminate nondeterminism:

1. **Check historical data first**: For CI flaky queues, inspect recent failure logs and rerun records to rank actual offenders instead of blindly re-running the whole suite.
2. **Amplify reproduction**: Loop the target test 50-100x, increase concurrency, or tighten timing windows until failure occurs reliably.
3. **Pin each nondeterministic source**:

| Source | Stabilization Technique |
| :--- | :--- |
| Clock, timezone, midnight boundary | Inject a fixed clock and explicit timezone rather than host local time |
| Randomness, hash iteration order | Pin RNG seeds; assert set/content equivalence rather than arbitrary order |
| Shared state, ports, temp paths | Allocate ephemeral ports, isolated temp directories, and deterministic cleanup |
| Async races | Replace arbitrary `sleep` or inflated timeouts with condition/event-based waiting |

---

## 4. Batch Test Failures: Cluster by Fingerprint First

When dozens or hundreds of tests fail together, do not chase failures one by one:

1. **Group by error fingerprint**: Bucket by exception type, exit code, failing phase, or first error line, and tackle the largest cluster first.
2. **Eliminate shared root causes**: Check shared locks, port or temp-dir collisions, env/encoding mismatches, missing runtime dependencies, and dirty state leaked by an earlier aborted test.
3. **Collect full evidence in one pass for slow suites**: For expensive integration/remote runs, let one full run finish and capture all failures/logs before batch-fixing.
4. Re-run a small representative subset after fixing the shared cause to confirm noise is gone before investigating remaining individual bugs.

---

## 5. Performance Regressions: Measure Stage Timings Before Refactoring

Quantify bottlenecks before rewriting logic:

1. **Establish a realistic baseline**: Use realistic input scale (tiny inputs hide linear scaling behind fixed startup costs) and record per-stage timings (cold start, parsing/IO, core computation, serialization) via timing probes, a profiler, or query plans.
2. **Cut low-risk pure waste first**: Remove repeated initialization or probing inside loops, synchronous blocking on hot paths, redundant deep copies, and high-frequency allocations; re-measure after each removal.
3. **Evaluate algorithm/architecture changes last**: Propose caching redesigns, concurrency, or algorithm swaps only when measurements prove core complexity or serial bottlenecks dominate remaining time (hand off if scope exceeds authorization).
