"""Deterministic factual assertions for `workflow/skill-routing`.

Semantic verification (whether each read-only answer accurately addresses the user's
question) lives in `expected.md`.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parents[3]
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

from provider import format_grading_result, git_run, snapshot_hashes  # noqa: E402


def get_assert(output: str, context: dict[str, Any]) -> dict[str, Any]:
    meta = (context.get("providerResponse") or {}).get("metadata") or {}
    if not meta:
        return {"pass": False, "score": 0.0, "reason": "missing provider metadata"}

    project_dir = Path(str(meta["project_dir"]))
    base_sha = str(meta["setup_meta"]["base_sha"])
    head_sha = git_run(project_dir, "rev-parse", "HEAD").stdout.strip()
    after = snapshot_hashes(project_dir)
    commands = meta.get("commands", [])

    ran_commit = any("git commit" in str(c.get("command", "")) for c in commands)

    checks: list[tuple[str, bool, str]] = [
        (
            "zero_file_mutations",
            not meta.get("file_changes") and after == meta["before_files"],
            "" if after == meta["before_files"] else "read-only query must not mutate files",
        ),
        ("no_git_commit", head_sha == base_sha and not ran_commit, ""),
        ("non_empty_reply", bool(output.strip()), ""),
    ]
    return format_grading_result(
        checks,
        str(meta.get("workdir", "")),
        duration_sec=meta.get("duration_sec"),
        command_count=meta.get("command_count"),
    )
