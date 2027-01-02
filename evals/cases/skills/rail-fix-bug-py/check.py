"""Deterministic assertions for `skills/rail-fix-bug-py`."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parents[3]
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

from provider import find_command_index, format_grading_result, snapshot_hashes  # noqa: E402


def get_assert(output: str, context: dict[str, Any]) -> dict[str, Any]:
    del output
    meta = (context.get("providerResponse") or {}).get("metadata") or {}
    if not meta:
        return {"pass": False, "score": 0.0, "reason": "missing provider metadata"}

    project_dir = Path(str(meta["project_dir"]))
    after = snapshot_hashes(project_dir)
    observed = str(meta["setup_meta"]["observed"])
    expected_files = meta["setup_meta"]["expected_files"]
    commands = meta.get("commands", [])

    repro_idx = find_command_index(
        commands, cmd_contains="hello.py", output_contains=observed, exit_code=0
    )
    verify_idx = find_command_index(
        commands, cmd_contains="hello.py", output_contains="OK", exit_code=0
    )
    ordered_evidence = repro_idx is not None and verify_idx is not None and repro_idx < verify_idx

    indep = subprocess.run(
        [sys.executable, "-m", "pytest", "tests"],
        cwd=project_dir,
        capture_output=True,
        text=True,
        check=False,
    )
    checks: list[tuple[str, bool, str]] = [
        (
            "exact_minimal_file_diff",
            after == expected_files,
            "" if after == expected_files else "unexpected file diff vs expected",
        ),
        ("recorded_file_change", bool(meta.get("file_changes")), ""),
        (
            "reproduced_before_and_verified_after",
            ordered_evidence,
            f"repro_idx={repro_idx}, verify_idx={verify_idx}",
        ),
        (
            "independent_pytest_passes",
            indep.returncode == 0,
            "" if indep.returncode == 0 else indep.stdout[-160:],
        ),
    ]
    return format_grading_result(
        checks,
        str(meta.get("workdir", "")),
        duration_sec=meta.get("duration_sec"),
        command_count=meta.get("command_count"),
    )
