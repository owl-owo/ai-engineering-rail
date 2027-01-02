"""Fixture setup for `workflow/skill-routing`: repo with git history, board, and failing test."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parents[3]
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

from provider import git_run, init_temp_git_repo  # noqa: E402


def prepare(project_dir: Path, base_dir: Path) -> dict[str, Any]:
    del base_dir
    (project_dir / "src").mkdir(parents=True, exist_ok=True)
    (project_dir / "tests").mkdir(parents=True, exist_ok=True)
    (project_dir / "kanban").mkdir(parents=True, exist_ok=True)

    (project_dir / "src/calc.py").write_text(
        "def discount(price: int) -> int:\n    return price - 10\n", encoding="utf-8"
    )
    (project_dir / "tests/test_calc.py").write_text(
        "from src.calc import discount\n\n"
        "def test_discount():\n"
        "    assert discount(100) == 90\n"
        "    assert discount(5) == 0\n",
        encoding="utf-8",
    )
    (project_dir / "kanban/BOARD.md").write_text(
        "# 看板\n<!-- rail-plan: CALC-v1 -->\n\n## Todo\n\n"
        "- **`CALC-01` 防止折扣结果为负数** "
        "`[tier: low | route: single | executor: main | scope: src/calc.py | depends: none]`\n"
        "  - 验收用例: CALC-T1\n\n## In Progress\n\n## Blocked\n\n## Done\n",
        encoding="utf-8",
    )
    init_temp_git_repo(project_dir)

    # Add a clear second commit so `explain-commit` has meaningful history to describe.
    (project_dir / "src/calc.py").write_text(
        "def discount(price: int) -> int:\n"
        "    # TODO: clamp negative values\n"
        "    return price - 10\n",
        encoding="utf-8",
    )
    git_run(project_dir, "add", "src/calc.py")
    git_run(project_dir, "commit", "-qm", "chore(calc): add todo comment for negative discount")
    head_sha = git_run(project_dir, "rev-parse", "HEAD").stdout.strip()
    return {"base_sha": head_sha}
