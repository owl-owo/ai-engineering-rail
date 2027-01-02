# Independent Red-Green Verification for High-Risk Cards

Read **before authoring tests** whenever an approved plan requires independent
verification. The main agent manages two isolated contexts and all acceptance
evidence. Before starting, confirm the specification defines observable
expected behavior and both test paths and implementation paths are authorized.
Role isolation is mandatory.

## 1. Red — Spec-First Isolated Test Authoring

- Provide the test author **only** the spec, public interface signatures,
  business constraints, boundary inputs, and minimal runtime setup needed to
  run tests (the main agent may extract public signatures separately). Never
  pass the target implementation, patches, implementer reasoning, or history
  that leaks implementation details.
- The test author must never read or edit target implementation code and may
  add cases only within authorized test paths. Every assertion must trace to
  the spec across normal, error, boundary, and property-preserving cases
  (derive expected results from the spec — never call the function under test
  to compute expected values).
- If the test author has already seen the implementation, switch to a fresh
  isolated context. If the host cannot isolate contexts, ask a human to author
  tests or approve an alternative, disclose the limit, and never claim
  independent verification.
- Run the new tests before implementation changes and record baseline,
  command, failing cases, and output. Failures must stem from missing target
  behavior — missing deps, syntax errors, or unrelated breaks are not valid
  red baselines. If tests already pass, check existing behavior and test
  discriminative power; never sabotage code to fake a red test.

## 2. Lock — Freeze Acceptance Artifacts

The main agent checks AC-to-test mapping and records relative file paths plus
comparable content snapshots or checksums covering all tracked, staged, and
untracked new tests, fixtures, and test-discovery configs — stored outside the
implementer's editable scope. Record actual collected test cases and red
evidence; never rely on `git diff` or hooks alone to prove tests stayed
unchanged.

## 3. Green — Isolated Implementation

Provide the implementer the spec, public interface, frozen test contract,
authorized source scope, and verification commands. The implementer may read
implementation and needed deps and edit only authorized source files. Never
alter expected values, weaken/delete tests, tamper with fixtures, filter out
tests, hardcode test samples, or detect test environments to fake green runs.

## 4. Verify — Cross-Check & Dispute Resolution

1. Compare pre- and post-freeze file lists, content checksums, and collected
   test sets (including untracked files). If any file is missing, altered, or
   skipped, halt acceptance and locate the diff.
2. Re-run target tests plus full project gates. Confirm previously failing
   cases actually ran and passed and general business constraints hold. Record
   red, green, freeze-diff, and unrun evidence; approve only when complete.
3. If any stage uncovers spec ambiguity or spec-vs-test conflict, halt
   affected implementation and escalate to a human with conflicting spec,
   inputs, expected, and observed behavior. After approved contract updates,
   re-run Red -> Lock cleanly; the implementer must never edit the exam.
