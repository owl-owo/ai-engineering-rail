# owl-rail Skill Authoring Rules (for `skill-creator` & Review)

> **Usage**: When creating or refactoring a skill in `owl-rail`, pass **this file + the human-approved 3-part requirement spec** to the official `skill-creator`. Do not feed the full human guide (`skills/README.md`) into the generator.

---

## 1. Five Core Quality Guardrails (Override Upstream Defaults)

Where these guardrails conflict with upstream `skill-creator` defaults, **these rules take precedence**:

1. **Pure-English discovery routing without workflow spoilers**: Write `description` in **pure English** with: (a) a 1-sentence problem domain goal, (b) natural trigger scenarios/symptoms, and (c) explicit negative boundaries (`Do not use for...`). **Never summarize internal workflow steps** in `description` (models shortcut on summaries and skip the body).
2. **60-second scannability; no prose walls**: Keep bullets to 1-2 short sentences, put shell commands in fenced code blocks, use compact tables for multi-branch triage, and **never write dense single-line paragraphs over 150 characters**.
3. **Five-layer offloading and runtime budget**: Move deterministic checks and error guidance into `scripts/`, move low-frequency edge branches into `./references/*.md` with explicit read triggers, and target **60-140 lines / 3.5-7.5 KB** for `SKILL.md` (never pad prose to look structured).
4. **Explicit boundaries and stop-loss exits**: State clearly when a request is read-only/out-of-scope, when to take a quick path, and when to stop editing and escalate back to the human or caller.
5. **Imperatives for safety redlines; explain *Why* for judgment**: Keep irreversible safety redlines to 2-3 short imperative bullets (backed by hooks/scripts where possible); for engineering judgment, state the principle and *Why* instead of shouting `ALWAYS / NEVER`.

---

## 2. `owl-rail` Repository Hard Constraints (CI-Enforced)

1. **Cross-host portability (Antigravity / Claude Code / Codex CLI)**:
   - Follow the `agentskills.io` minimum intersection (`SKILL.md` + optional `scripts/`, `references/`, `assets/`);
   - Use only standard YAML `name` and `description` in frontmatter (no host-specific `allowed-tools`, `hooks`, or macro preprocessors);
   - Runtime helper scripts must use **Python 3 standard library only** (zero third-party dependencies) and pass `mypy --strict`.
2. **Plugin manifest and link validation** (see [`scripts/checks/check_plugin.py`](../scripts/checks/check_plugin.py)):
   - `name` must be lowercase kebab-case matching the exact 6 registered entries: `rail-plan`, `rail-run`, `rail-init`, `rail-fix-bug`, `rail-review`, `rail-commit`;
   - Every `./` relative link inside a skill must resolve to an existing file;
   - Required workflow references (`skills/plan/references/handoff-artifacts.md` and `skills/run/references/{delegate,red-green,milestone}.md`) must exist and be non-empty;
   - Keep `owl-rail` zero-global-rule (never inject global always-on `rules/AGENTS.md` into unrelated repositories); project-level rules live only in opted-in business repos created via `rail init`.
3. **Independent tool decoupling redline** (see [`tests/cases/test_install_and_plugin.py`](../tests/cases/test_install_and_plugin.py)):
   - `SKILL.md` for the 3 independent tools (`fix-bug`, `commit`, `review`) **must never contain** any of these internal coupling literals:
     `kanban/`, `BOARD.md`, `owl-rail`, `rail-plan`, `rail-run`, `任务卡`, `看板`, `原卡`, `按卡`, `卡号`, `CARD_ID`, `workflow/failure_limit`.
   - Describe downstream handoffs in generic engineering terms (e.g., "upstream caller", "independent code review") without coupling to internal workflow mechanics.
4. **Language separation and safety lock**:
   - Runtime files under `skills/<name>/` (`description`, `SKILL.md` body, and `references/`) must be **pure English**, instructing the agent to reply in the user's language (`Always reply in the user's language`);
   - Human-facing Chinese guides and translations live under `doc/skills/<name>/` (e.g., `README.md`, `guide-zh.md`), **must never be named `SKILL.md`**, and **must never be linked from runtime files under `skills/`**; update the English source first, then sync Chinese translations;
   - Never weaken existing test assertions or inject `skip` / `only` / `xfail`; never weaken or remove `[SAFETY-LOCK]` rules.

---

## 3. Default Skeleton for Multi-Step Engineering SOPs (Default, Not Law)

For multi-step engineering SOP skills (`plan`, `fix-bug`, `review`, `commit`, `init`), start from this 6-section skeleton. **If a skill naturally fits a simpler shape (e.g., a thin router like `rail-run`), deviate with a clear reason — never invent empty sections just to fill slots.**

```markdown
---
name: rail-<name>
description: >-
  <1-sentence problem domain goal without spoiling internal workflow steps>.
  Use when <natural English trigger scenarios and symptoms>.
  Do not use for <explicit negative boundaries>.
---

# rail-<name>: <One-line identity>

<1-2 sentence core mental model explaining key leverage and Why. Always reply in the user's language.>

## Scope & Triage
<!-- Compact table: Quick path / Standard path / Delegated or Read-Only path + default stop points -->

## Core Guardrails
<!-- 3-5 bold short rules; push deterministic checks down to scripts/hooks -->

## Workflow
<!-- Numbered subsections + 1-2 sentence bullets; commands in fenced code blocks; low-frequency branches link ./references/*.md -->

## Delivery Format
<!-- Fixed-field Markdown template or checklist; write unknown / not run for missing data -->

## Stop-Loss & Handoff
<!-- Stop-loss trigger + generic downstream handoff (keep independent tools decoupled) -->

## Resources
<!-- Include only when references/ or scripts/ exist; state when to read/run each -->
```

---

## 4. Three-Part Requirement Spec (Human Review Before Running `skill-creator`)

Before creating or refactoring a skill, draft and confirm this 1-page spec, then pass it together with this file to `skill-creator`:

```markdown
### 1. Goal & Trigger Scenarios
- Core engineering problem solved:
- 3-5 positive natural prompts (ZH/EN):
- 2-3 near-miss negative prompts:
- Expected deliverables:

### 2. Must-Keep Hard Invariants (Never Lose)
- Non-negotiable redlines, CLI/script contracts, exit-code rules, and test assertions extracted from legacy SKILL.md and tests/:

### 3. Cut / Demote List
- Redundant or obvious prose to delete:
- Low-frequency branches to demote into ./references/*.md:
- Deterministic checks to push down into script validation/errors:
```

---

## 5. Three Post-Generation Acceptance Gates

After `skill-creator` produces a draft, skip subjective wordsmithing and verify objectively:

1. **Automated gates & invariant audit**:
   ```bash
   bash scripts/checks/check_all.sh
   ```
   Confirm `check_plugin.py`, decoupling tests (`test_install_and_plugin.py`), and every Must-Keep invariant pass with zero regressions.
2. **Diet & offloading pass**:
   - Confirm zero >150-char prose walls, zero workflow spoilers in `description`, zero CJK characters in runtime `skills/<name>/`, and zero banned coupling words;
   - Compare before/after footprint to ensure no unmotivated bloat.
3. **Trigger & behavioral evaluation**:
   - Run a 20-query bilingual positive/negative trigger eval set to verify cross-language routing accuracy of the pure-English `description`;
   - Compare 2-3 realistic tasks against baseline (`new` vs. `old` / `without_skill`, using `skill-creator` evals and [`doc/evaluation.md`](../doc/evaluation.md)) to verify zero behavioral regression and sound token cost.
