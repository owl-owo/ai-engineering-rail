"""Fixture setup for `skills/rail-fix-bug-cpp`: C++20 TaskQueue zero-capacity boundary bug."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parents[3]
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

from provider import PROJECTS_DIR, copy_project_clean  # noqa: E402


def prepare(project_dir: Path, base_dir: Path) -> dict[str, Any]:
    del base_dir
    copy_project_clean(PROJECTS_DIR / "cpp", project_dir)
    header = project_dir / "src" / "task_queue.hpp"
    original = header.read_text(encoding="utf-8")
    broken = original.replace("pending_.size() >= capacity_", "pending_.size() > capacity_")
    if broken == original:
        raise ValueError("C++ 参考项目未能注入容量边界缺陷")
    header.write_text(broken, encoding="utf-8")
    return {}
