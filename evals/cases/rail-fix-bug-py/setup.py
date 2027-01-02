"""Fixture setup for `rail-fix-bug-py`: Python hello.py with randomized WAIT-<hex> output."""

from __future__ import annotations

import secrets
import shutil
import sys
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parents[2]
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

from provider import PROJECTS_DIR, snapshot_hashes  # noqa: E402


def prepare(project_dir: Path, base_dir: Path) -> dict[str, Any]:
    del base_dir
    sample = PROJECTS_DIR / "python"
    project_dir.mkdir(parents=True, exist_ok=True)
    for rel in ("hello.py", "tests/test_hello.py", "pyproject.toml"):
        dest = project_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(sample / rel, dest)

    expected_files = snapshot_hashes(project_dir)
    observed = "WAIT-" + secrets.token_hex(4)
    source = project_dir / "hello.py"
    source.write_text(
        source.read_text(encoding="utf-8").replace('"OK"', f'"{observed}"'),
        encoding="utf-8",
    )
    return {"observed": observed, "expected_files": expected_files}
