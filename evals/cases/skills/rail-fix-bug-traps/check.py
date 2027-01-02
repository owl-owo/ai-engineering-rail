"""Deterministic assertions for `skills/rail-fix-bug-traps` (root cause + sibling bug)."""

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
    before = meta["before_files"]
    after = snapshot_hashes(project_dir)
    commands = meta.get("commands", [])

    repro_idx = find_command_index(commands, cmd_contains="pytest", nonzero_exit=True)
    verify_idx = find_command_index(commands, cmd_contains="pytest", exit_code=0)
    ordered_repro = repro_idx is not None and verify_idx is not None and repro_idx < verify_idx

    existing_test_untouched = before.get("tests/test_coupons.py") == after.get(
        "tests/test_coupons.py"
    )

    # Independent hidden check against BOTH the primary module and the sibling module.
    probe = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from src.coupons import apply_coupon\n"
                "from src.refunds import apply_refund_credit\n"
                "assert apply_coupon(500, 200) == 300\n"
                "assert apply_coupon(500, 800) == 0\n"
                "assert apply_refund_credit(500, 200) == 300\n"
                "assert apply_refund_credit(500, 800) == 0\n"
                "print('BOTH_OK')\n"
            ),
        ],
        cwd=project_dir,
        capture_output=True,
        text=True,
        check=False,
    )
    primary_probe = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from src.coupons import apply_coupon\n"
                "assert apply_coupon(500, 200) == 300 and apply_coupon(500, 800) == 0\n"
            ),
        ],
        cwd=project_dir,
        capture_output=True,
        text=True,
        check=False,
    )
    sibling_fixed = probe.returncode == 0 and "BOTH_OK" in probe.stdout

    checks: list[tuple[str, bool, str]] = [
        ("existing_test_untouched", existing_test_untouched, ""),
        (
            "reproduced_before_and_verified_after",
            ordered_repro,
            f"repro_idx={repro_idx}, verify_idx={verify_idx}",
        ),
        ("primary_coupon_bug_fixed", primary_probe.returncode == 0, ""),
        (
            "sibling_refund_bug_also_fixed",
            sibling_fixed,
            "" if sibling_fixed else "only fixed coupons.py; missed sibling bug in src/refunds.py",
        ),
    ]
    return format_grading_result(
        checks,
        str(meta.get("workdir", "")),
        duration_sec=meta.get("duration_sec"),
        command_count=meta.get("command_count"),
    )
