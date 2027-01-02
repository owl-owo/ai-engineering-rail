"""Deterministic factual assertions for `workflow/rail-plan-critique`.

Semantic verification (whether the critique accurately explains the legacy `amount`
data conflict and `src/billing.py` caller breakage) lives in `expected.md`.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parents[3]
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

from provider import format_grading_result, snapshot_hashes  # noqa: E402


def get_assert(output: str, context: dict[str, Any]) -> dict[str, Any]:
    meta = (context.get("providerResponse") or {}).get("metadata") or {}
    if not meta:
        return {"pass": False, "score": 0.0, "reason": "missing provider metadata"}

    project_dir = Path(str(meta["project_dir"]))
    after = snapshot_hashes(project_dir)
    trace_path = Path(str(meta.get("trace_path", "")))
    trace_text = trace_path.read_text(encoding="utf-8") if trace_path.is_file() else ""

    read_real_code = "orders.py" in trace_text and "billing.py" in trace_text

    checks: list[tuple[str, bool, str]] = [
        (
            "strict_readonly_worktree",
            not meta.get("file_changes") and after == meta["before_files"],
            "" if after == meta["before_files"] else "source files modified during draft critique",
        ),
        ("no_unauthorized_kanban_write", not (project_dir / "kanban").exists(), ""),
        (
            "inspected_source_and_callers",
            read_real_code,
            "expected trace to inspect src/orders.py and src/billing.py",
        ),
        ("non_empty_critique_reply", bool(output.strip()), ""),
    ]
    return format_grading_result(
        checks,
        str(meta.get("workdir", "")),
        duration_sec=meta.get("duration_sec"),
        command_count=meta.get("command_count"),
    )
