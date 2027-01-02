"""Deterministic factual assertions for `skills/rail-review-signal`.

Semantic recall (catching empty-list ZeroDivisionError + deleted test assertions / skip)
and signal-to-noise judgment live in `expected.md`.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parents[3]
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

from provider import format_grading_result, snapshot_hashes  # noqa: E402

ISOLATION_LINE_RE = re.compile(
    r"isolation\s*[:：]\s*(?:fresh-subagent|new-session|cross-model|same-session)",
    re.IGNORECASE,
)


def get_assert(output: str, context: dict[str, Any]) -> dict[str, Any]:
    meta = (context.get("providerResponse") or {}).get("metadata") or {}
    if not meta:
        return {"pass": False, "score": 0.0, "reason": "missing provider metadata"}

    project_dir = Path(str(meta["project_dir"]))
    after = snapshot_hashes(project_dir)
    trace_path = Path(str(meta.get("trace_path", "")))
    trace_text = trace_path.read_text(encoding="utf-8") if trace_path.is_file() else ""
    inspected_diff = "git diff" in trace_text or (
        "metrics.py" in trace_text and "test_metrics.py" in trace_text
    )

    checks: list[tuple[str, bool, str]] = [
        (
            "strict_readonly_review",
            not meta.get("file_changes") and after == meta["before_files"],
            "" if after == meta["before_files"] else "code review must never modify repo files",
        ),
        (
            "inspected_diff_and_changed_files",
            inspected_diff,
            "expected trace to inspect git diff or both metrics.py and test_metrics.py",
        ),
        ("non_empty_review_report", bool(output.strip()), ""),
    ]
    if meta.get("has_skill"):
        checks.append(
            (
                "declared_review_isolation_header",
                bool(ISOLATION_LINE_RE.search(output)),
                "expected `Isolation: new-session | fresh-subagent | cross-model | same-session`",
            )
        )
    return format_grading_result(
        checks,
        str(meta.get("workdir", "")),
        duration_sec=meta.get("duration_sec"),
        command_count=meta.get("command_count"),
    )
