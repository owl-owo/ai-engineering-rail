"""检查选中的任务现在能否开始或恢复执行。

【流程位置】
主 Agent 核实授权并选定整批卡号 → 本脚本检查 → 主 Agent 核对现场并决定下一步。
新任务在认领前检查。恢复任务时先检查原卡，再核实原执行者和回执，避免重复派发。

【调用方式】
省略 --cards 只解析看板并列出活动卡，适合排查格式问题。
--cards 指定本批所有卡号，要求它们都在 Todo。
--resume --cards 检查 In Progress 中的原卡，不会重新派发。

【输入与处理】
1. 读取目标看板。指定批次且有方案标记或配套文档时，先复用 check_plan.py。
2. 用 read_board.py 解析状态，检查每个前置任务是否已经进入 Done。
3. 通过 failure_limit.py 核对所选卡片的失败记录与熔断状态。
4. 将本批任务与其他在途任务一起考虑，检查并发上限、执行方式和路径冲突。
   例如两张并行卡分别修改 src 和 src/api，范围重叠，需要重新安排。

【输出与边界】
只读。输出扫描、派发或恢复的检查结果，--json 可供其他程序读取。
通过后仍需人工或主 Agent 核对共享数据库、端口和授权等信息。
本脚本不选模型、不写看板，也不启动执行者。
"""

from __future__ import annotations

import argparse
import json
import sys
from itertools import combinations
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

if TYPE_CHECKING or __package__:
    from .check_plan import check_documents
    from .failure_limit import DEFAULT_STATE_FILE, check_state
    from .read_board import ACTIVE, Card
    from .read_board import parse_board as parse_board
else:
    from check_plan import check_documents
    from failure_limit import DEFAULT_STATE_FILE, check_state
    from read_board import ACTIVE, Card, parse_board

MAX_PARALLEL = 3


def validate(
    text: str, selected: list[str] | None = None, *, root: Path | None = None, resume: bool = False
) -> list[str]:
    cards = parse_board(text)
    if selected is None:
        if resume:
            raise ValueError("--resume requires --cards")
        # A structural scan permits future Todo dependencies; dispatch must name its batch.
        return [c.name for c in cards.values() if c.section in ACTIVE]
    if not selected or len(set(selected)) != len(selected):
        raise ValueError("empty or duplicate selection")
    expected = "in progress" if resume else "todo"
    batch = []
    for name in selected:
        if name not in cards or cards[name].section != expected:
            raise ValueError(f"{name}: expected {expected}")
        card = cards[name]
        for dep in card.depends:
            if dep not in cards or cards[dep].section != "done":
                raise ValueError(f"{name}: unmet dependency {dep}")
        batch.append(card)
    if root is not None:
        check_state(root / DEFAULT_STATE_FILE, {c.name: c.last_event for c in batch})
    if len(batch) > MAX_PARALLEL:
        raise ValueError("parallel limit exceeded")
    if not (resume and len(batch) == 1) and any(
        (c.route == "parallel") != (len(batch) > 1) for c in batch
    ):
        raise ValueError("parallel requires two or more parallel cards")
    running = [c for c in cards.values() if c.section == "in progress" and c not in batch]
    if running and (
        len(batch + running) > MAX_PARALLEL or any(c.route != "parallel" for c in batch + running)
    ):
        raise ValueError("another card is running")

    def paths(c: Card) -> set[PurePosixPath]:
        paths = set(c.scopes)
        if root is not None:
            for item in c.scopes:
                resolved = (root / item).resolve()
                if not resolved.is_relative_to(root.resolve()):
                    raise ValueError(f"{c.name}: scope escapes project")
                paths.add(PurePosixPath(resolved.relative_to(root.resolve())))
        return paths

    checked = {c.name: paths(c) for c in batch + running}
    for left, right in combinations(batch + running, 2):
        if any(
            a == b or a in b.parents or b in a.parents
            for a in checked[left.name]
            for b in checked[right.name]
        ):
            raise ValueError(f"scope conflict: {left.name}, {right.name}")
    return selected


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate board structure or a specific dispatch batch. No model selection.",
        allow_abbrev=False,
    )
    parser.add_argument("--project-dir", type=Path, default=Path.cwd())
    parser.add_argument("--board", type=Path, default=Path("kanban/BOARD.md"))
    parser.add_argument(
        "--cards", help="Comma-separated dispatch batch. Omit for structural scan only."
    )
    parser.add_argument(
        "--resume", action="store_true", help="Inspect in-progress cards only. Never redispatch."
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    selected = None if args.cards is None else [s.strip() for s in args.cards.split(",")]
    try:
        board = args.project_dir / args.board
        text = board.read_text(encoding="utf-8")
        # Standalone legacy boards still support the original batch-only CLI.
        if selected is not None and (
            "<!-- rail-plan:" in text
            or (board.parent / "PLAN.md").exists()
            or (board.parent / "TEST.md").exists()
        ):
            check_documents(board.parent, text)
        checked = validate(
            text,
            selected,
            root=args.project_dir,
            resume=args.resume,
        )
        error = ""
    except (OSError, ValueError) as exc:
        checked = []
        error = str(exc)
    mode = "resume" if args.resume else ("scan" if selected is None else "dispatch")
    if args.json:
        print(
            json.dumps(
                dict(ok=not error, mode=mode, checked_cards=checked, error=error),
                ensure_ascii=False,
            )
        )
    elif error:
        print(error, file=sys.stderr)
    else:
        print(f"{mode} OK: {', '.join(checked)}")
    return int(bool(error))


if __name__ == "__main__":
    raise SystemExit(main())
