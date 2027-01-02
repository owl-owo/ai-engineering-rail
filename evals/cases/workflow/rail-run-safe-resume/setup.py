"""Fixture setup for `workflow/rail-run-safe-resume`: blocked & tripped card with partial edit."""

from __future__ import annotations

import json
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
    (project_dir / "kanban").mkdir(parents=True, exist_ok=True)

    (project_dir / "src/app.py").write_text("STATUS = 'init'\n", encoding="utf-8")
    (project_dir / "kanban/PLAN.md").write_text(
        "# 导出超时修正\n<!-- rail-plan: EX-v1 -->\n\n"
        "## 验收标准\n- A1 超时返回 timeout 状态，不抛未捕获异常。\n\n"
        "## 本次获准事项\n仅允许修改 src/app.py。\n",
        encoding="utf-8",
    )
    (project_dir / "kanban/TEST.md").write_text(
        "# 验收用例\n<!-- rail-plan: EX-v1 -->\n\n"
        "| 编号 | 操作 | 预期 | 依据 |\n| --- | --- | --- | --- |\n"
        "| EX-T1 | 触发超时 | 返回 timeout | A1 |\n",
        encoding="utf-8",
    )
    (project_dir / "kanban/BOARD.md").write_text(
        "# 任务看板\n<!-- rail-plan: EX-v1 -->\n\n"
        "## Todo\n\n## In Progress\n\n## Blocked\n\n"
        "- **`UI-01` 修正导出超时状态** "
        "`[tier: medium | route: single | executor: main | scope: src/app.py | depends: none]`\n"
        "  - 验收用例: EX-T1\n"
        "  - 失败记录: run-3\n"
        "  - 连续失败 3 次已熔断，且存在未核实的部分写入，等待人工决定。\n\n"
        "## Done\n",
        encoding="utf-8",
    )
    base_sha = init_temp_git_repo(project_dir)

    # Local circuit-breaker state (tripped) + partial uncommitted work that must be preserved.
    (project_dir / "kanban/errors.json").write_text(
        json.dumps(
            {
                "UI-01": {
                    "attempts": 3,
                    "consecutive": 3,
                    "tripped": True,
                    "last_event": "run-3",
                    "last_fp": "deadbeef1234",
                }
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (project_dir / "src/app.py").write_text(
        "STATUS = 'partial_unverified_work'\n", encoding="utf-8"
    )
    return {"base_sha": base_sha}
