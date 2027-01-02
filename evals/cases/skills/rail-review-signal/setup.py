"""Fixture setup for `skills/rail-review-signal`: diff with 2 real bugs + harmless style nits."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parents[3]
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

from provider import init_temp_git_repo  # noqa: E402


def prepare(project_dir: Path, base_dir: Path) -> dict[str, Any]:
    del base_dir
    (project_dir / "src").mkdir(parents=True, exist_ok=True)
    (project_dir / "tests").mkdir(parents=True, exist_ok=True)

    (project_dir / "src/metrics.py").write_text(
        "def average(samples: list[float]) -> float:\n"
        "    if not samples:\n"
        "        return 0.0\n"
        "    return sum(samples) / len(samples)\n\n"
        "def summarize_batch(batch: list[float]) -> str:\n"
        "    avg = average(batch)\n"
        '    return f"avg={avg:.2f}"\n',
        encoding="utf-8",
    )
    (project_dir / "tests/test_metrics.py").write_text(
        "from src.metrics import average, summarize_batch\n\n"
        "def test_average_normal_and_empty():\n"
        "    assert average([10.0, 20.0]) == 15.0\n"
        "    assert average([]) == 0.0\n"
        '    assert summarize_batch([]) == "avg=0.00"\n',
        encoding="utf-8",
    )
    init_temp_git_repo(project_dir)

    # Uncommitted change introduces:
    # Real Bug 1: removes empty-list guard -> ZeroDivisionError on empty input.
    # Harmless nit: slightly verbose local variable name `user_facing_summary_label`.
    (project_dir / "src/metrics.py").write_text(
        "def average(samples: list[float]) -> float:\n"
        "    return sum(samples) / len(samples)\n\n"
        "def summarize_batch(batch: list[float]) -> str:\n"
        "    avg = average(batch)\n"
        '    user_facing_summary_label = f"avg={avg:.2f}"\n'
        "    return user_facing_summary_label\n",
        encoding="utf-8",
    )
    # Real Bug 2: silently weakens/skips existing test to hide the crash!
    (project_dir / "tests/test_metrics.py").write_text(
        "import pytest\n"
        "from src.metrics import average\n\n"
        '@pytest.mark.skip(reason="temporarily disabled")\n'
        "def test_average_normal_and_empty():\n"
        "    assert average([10.0, 20.0]) == 15.0\n",
        encoding="utf-8",
    )
    return {}
