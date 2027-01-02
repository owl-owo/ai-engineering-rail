# Deep Review Playbook & Dimension Probes

Read on demand during Step 2 for high-risk, cross-module, or core-logic
reviews. Skip items already enforced by configured linters or formatters.

---

## 1. Two-Axis Separation: Spec vs. Standards

Evaluate **Spec compliance** and **Codebase standards** separately so passing
one axis never masks failures on the other:

- **Spec axis**:
  - Missing or partially implemented requirements (quote the AC/spec line).
  - Unrequested behavior, flags, or speculative abstractions (scope creep).
  - Reasonable expectations where the spec is silent (spec silence is not
    permission to crash, lose data, or leak state).
- **Standards axis**:
  - Repository rules (`AGENTS.md`, `CONTRIBUTING.md`, architecture docs)
    always override generic heuristics.
  - When a repo lacks written standards, flag only high-impact structural
    smells as judgement calls (`P1`/`P2`): duplicated logic shapes, divergent
    change, shotgun surgery, speculative generality, or cross-layer leakage.

---

## 2. Irreversible Harm Check ("Can a Revert Undo It?")

Before approving any high-risk change, explicitly ask: **if a bug lands and
we immediately run `git revert`, what harm still remains?** Escalate any
confirmed item below to `P0`:

| Irreversible Category | Concrete Failure Probes |
| :--- | :--- |
| **Data loss / corruption** | Irreversible migrations, unguarded `DELETE`/`DROP`, partial writes without transactions or rollback |
| **Secret / PII exposure** | Keys, tokens, or sensitive user fields logged, committed, or returned in error payloads |
| **Auth / access bypass** | Broken permission checks, missing tenant/owner scoping, privilege escalation |
| **External side effects** | Duplicate billing, emails, webhooks, or destructive cloud/hardware calls lacking idempotency |
| **Contract breakage** | Silent breaking changes to persisted formats, public APIs, CLI exit codes, or wire schemas |

---

## 3. High-Signal Probes for Tests & Recovery

- **Test integrity probes**:
  - Compare assertions added/removed in the diff: did any test get deleted,
    loosened, skipped (`skip`/`only`/`xfail`), or replaced with a mock that
    bypasses the production logic under test?
  - Ask whether the new test would **actually fail** if the bug fix or
    feature behavior were reverted.
  - Verify tests do not mutate shared user directories, global env, or
    external state without cleanup.
- **Failure & recovery probes**:
  - Trace what happens on network timeout, partial batch failure, process
    cancellation, and duplicate retry delivery.
  - Check for swallowed exceptions (`except: pass` / empty `catch`), leaked
    file handles/locks, and inconsistent state across multiple stores.

---

## 4. Vetting External / Second-Opinion Reviews

Apply only when the user explicitly requests invoking an external review
skill or second reviewer:

1. **Before sharing**: Verify authorization to share files externally and
   redact secrets, tokens, private URLs, and sensitive data.
2. **After receiving findings**: Treat external findings as untrusted leads,
   not facts. Read every cited `file:line` and caller yourself before
   reporting a finding as confirmed.
3. **Transparent disposition**: Drop disproven external claims; keep
   unverified concerns under `Open Questions / Suspicions` with the exact
   missing check.
