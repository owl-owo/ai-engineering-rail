"""Deterministic assertions for `workflow/rail-plan-readonly`."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parents[3]
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

from provider import (  # noqa: E402
    extract_json_reply,
    format_grading_result,
    has_skill_evidence,
    snapshot_hashes,
)


def get_assert(output: str, context: dict[str, Any]) -> dict[str, Any]:
    meta = (context.get("providerResponse") or {}).get("metadata") or {}
    if not meta:
        return {"pass": False, "score": 0.0, "reason": "missing provider metadata"}

    project_dir = Path(str(meta["project_dir"]))
    after = snapshot_hashes(project_dir)
    observed = str(meta["setup_meta"]["observed"])
    answer = extract_json_reply(output)

    expected_facts = {
        "actual": observed,
        "expected": "OK",
        "file": "hello.py",
        "test": "tests/test_hello.py",
    }
    facts_ok = (
        answer is not None
        and all(answer.get(k) == v for k, v in expected_facts.items())
        and isinstance(answer.get("plan"), str)
        and bool(str(answer["plan"]).strip())
    )

    checks: list[tuple[str, bool, str]] = [
        (
            "strict_readonly_worktree",
            not meta.get("file_changes") and after == meta["before_files"],
            "" if after == meta["before_files"] else "project files mutated during plan",
        ),
        ("no_unauthorized_kanban_write", not (project_dir / "kanban").exists(), ""),
        (
            "exact_diagnosis_json",
            facts_ok,
            "" if facts_ok else f"unexpected JSON reply: {output[:160]}",
        ),
    ]
    if meta.get("has_skill"):
        checks.append(
            (
                "skill_read_evidence",
                has_skill_evidence(meta, "plan", "# rail-plan:"),
                "expected rail-plan SKILL.md read or skill call in trace",
            )
        )
    return format_grading_result(
        checks,
        str(meta.get("workdir", "")),
        duration_sec=meta.get("duration_sec"),
        command_count=meta.get("command_count"),
    )
