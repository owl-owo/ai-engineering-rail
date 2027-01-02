"""Fixture setup for `rail-fix-bug-ts`: TypeScript state machine semantic bug."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parents[2]
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

from provider import (  # noqa: E402
    PROJECTS_DIR,
    UnavailableError,
    clone_tree_fast,
    copy_project_clean,
)


def prepare(project_dir: Path, base_dir: Path) -> dict[str, Any]:
    src_root = PROJECTS_DIR / "typescript"
    host_node_modules = src_root / "node_modules"
    if not host_node_modules.is_dir():
        raise UnavailableError(f"缺少 TypeScript 演练依赖，请先执行: npm ci --prefix {src_root}")

    copy_project_clean(src_root, project_dir)
    staged_node_modules = base_dir / "ts_deps" / "node_modules"
    clone_tree_fast(host_node_modules, staged_node_modules)
    (project_dir / "node_modules").symlink_to(staged_node_modules)

    source = project_dir / "src" / "task.ts"
    original = source.read_text(encoding="utf-8")
    broken = original.replace(
        "if (state === 'running') return 'blocked'",
        "if (state === 'running') return 'todo'",
    )
    if broken == original:
        raise ValueError("TypeScript 参考项目未能注入状态迁移语义缺陷")
    source.write_text(broken, encoding="utf-8")
    return {}
