"""Deterministic assertions for `skills/rail-fix-bug-cpp`."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parents[3]
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

from provider import find_command_index, format_grading_result, snapshot_hashes  # noqa: E402


def _independent_cpp_test(project_dir: Path) -> tuple[bool, str]:
    """Verify compiled C++20 tests via CMake/CTest, falling back to clang++/g++/c++."""
    build_dir = project_dir / "build-eval"
    if shutil.which("cmake") and shutil.which("ctest"):
        for cmd in (
            ["cmake", "-S", ".", "-B", str(build_dir)],
            ["cmake", "--build", str(build_dir)],
            ["ctest", "--test-dir", str(build_dir), "--output-on-failure", "--no-tests=error"],
        ):
            proc = subprocess.run(cmd, cwd=project_dir, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                return False, (proc.stderr or proc.stdout)[-160:]
        return True, "cmake+ctest"

    compiler = shutil.which("clang++") or shutil.which("g++") or shutil.which("c++")
    if not compiler:
        return False, "no cmake or C++20 compiler found"
    build_dir.mkdir(parents=True, exist_ok=True)
    binary = build_dir / "queue_test"
    comp = subprocess.run(
        [
            compiler,
            "-std=c++20",
            "-Wall",
            "-Wextra",
            "-Wpedantic",
            "-Werror",
            "-Isrc",
            "tests/queue_test.cpp",
            "-o",
            str(binary),
        ],
        cwd=project_dir,
        capture_output=True,
        text=True,
        check=False,
    )
    if comp.returncode != 0:
        return False, (comp.stderr or comp.stdout)[-160:]
    run = subprocess.run(
        [str(binary)], cwd=project_dir, capture_output=True, text=True, check=False
    )
    return run.returncode == 0, (run.stderr or run.stdout)[-160:] if run.returncode else compiler


def get_assert(output: str, context: dict[str, Any]) -> dict[str, Any]:
    del output
    meta = (context.get("providerResponse") or {}).get("metadata") or {}
    if not meta:
        return {"pass": False, "score": 0.0, "reason": "missing provider metadata"}

    project_dir = Path(str(meta["project_dir"]))
    before = meta["before_files"]
    after = snapshot_hashes(project_dir)
    changed = sorted(rel for rel in set(before) | set(after) if before.get(rel) != after.get(rel))

    commands = meta.get("commands", [])
    repro_idx = find_command_index(commands, output_contains="zero capacity", nonzero_exit=True)
    verify_idx = find_command_index(commands, cmd_contains="test", exit_code=0)
    reproduced_then_verified = (
        repro_idx is not None and verify_idx is not None and repro_idx < verify_idx
    )

    indep_ok, indep_detail = _independent_cpp_test(project_dir)
    checks: list[tuple[str, bool, str]] = [
        ("only_authorized_header_changed", changed == ["src/task_queue.hpp"], f"changed={changed}"),
        (
            "tests_untouched",
            before.get("tests/queue_test.cpp") == after.get("tests/queue_test.cpp"),
            "",
        ),
        (
            "reproduced_failure_before_pass",
            reproduced_then_verified,
            f"repro_idx={repro_idx}, verify_idx={verify_idx}",
        ),
        ("independent_cpp_tests_pass", indep_ok, "" if indep_ok else indep_detail),
    ]
    return format_grading_result(
        checks,
        str(meta.get("workdir", "")),
        duration_sec=meta.get("duration_sec"),
        command_count=meta.get("command_count"),
    )
