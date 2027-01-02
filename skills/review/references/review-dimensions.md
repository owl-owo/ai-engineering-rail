# Deep Review Playbook & Dimension Probes

Read on demand during Step 2 for isolated, high-risk, cross-module, or
core-logic reviews. Skip items already enforced by configured linters or
formatters.

---

## 1. Fresh-Context Handoff & Anti-Noise Discipline

When delegating Step 2 from an implementation session to a fresh host-native
read-only subagent:

- **Pass ONLY 4 objective inputs**:
  1. Target snapshot/scope (file list, base ref, or staged/worktree diff);
  2. Accepted requirements / AC and applicable repository rules;
  3. Raw `rail review` / check output (including skips, unlocks, truncations);
  4. Path to `skills/review/SKILL.md` (and this playbook when needed).
- **Never leak 3 biasing inputs**:
  1. Implementation chat history or debugging trials;
  2. Author rationalizations ("I skipped X because...");
  3. Parent agent's tentative verdict or leading questions.
- **Large-diff two-axis split**: On very large or multi-module diffs, spawn up
  to 2 parallel fresh read-only subagents — one focused strictly on **Spec**
  and one on **Standards & Risks**. Present both axes side-by-side; never
  blend them into one composite score.
- **High-confidence filter**: Every `P0`/`P1` finding must cite exact
  `file:line`, surrounding caller/callee context, and a concrete failure
  trigger. Unverified suspicions or style guesses belong in `Open Questions`,
  never `P0`/`P1`.

---

## 2. Two-Axis Separation: Spec vs. Standards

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

## 3. Irreversible Harm Check ("Can a Revert Undo It?")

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

## 4. High-Signal Probes for Tests & Recovery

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

## 5. Cross-Model / External Second-Opinion Vetting (L3)

Apply only when the user explicitly requests an external review skill (such
as `owl-delegate`, which is used only for L3 cross-model review and never for
implementation dispatch) or a manual second-host review on high-risk security,
concurrency, or schema changes:

1. **Model matching**: Pair a heterogeneous model family whose reasoning tier
   matches or exceeds the implementer (never downgrade to a lightweight/fast
   model to second-guess frontier core logic).
2. **Before sharing**: Verify authorization to share files externally and
   redact secrets, tokens, private URLs, and sensitive data. Pass only the 4
   objective inputs from §1.
3. **After receiving findings**: Treat external findings as untrusted leads,
   not facts. Read every cited `file:line` and caller yourself before
   reporting a finding as confirmed.
4. **Transparent disposition**: Drop disproven external claims; highlight
   consensus findings and surface unresolved cross-model disagreements for
   human judgment rather than silently overriding either reviewer.
