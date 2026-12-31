"""核对同一版方案、验收用例和任务看板能否交接。

【流程位置】
主 Agent 获准保存 → 写入并回读三份文件 → 本脚本核对关联 → 等待或核实开发授权。
开工前主 Agent 再次调用。检查具体批次时，check_tasks.py 也会按条件复用
check_documents，避免保存之后某份文件被单独替换。

【输入与处理】
默认读取当前项目 kanban/ 下的 PLAN.md、TEST.md 和 BOARD.md。
1. 三份文件必须各有一个相同的 rail-plan 版本号。
2. 从方案提取验收标准编号，检查用例是否引用已声明的标准，是否遗漏标准。
3. 通过 read_board.py 读取卡片，检查用例引用和分工是否完整。
   已完成且没有用例引用的历史卡片可保留。
4. 检查前置任务是否存在，并检查依赖关系中有没有环。

【输出与边界】
只读。命令成功时打印版本号，失败时指出交接缺口。模块函数也可直接接收文本。
例如 B 依赖 A，这里检查 A 是否存在、有无循环依赖。A 是否已经完成，
由 check_tasks.py 在选卡时判断。用例能否验证业务目标、用户是否允许开工，
仍由主 Agent 对照原始需求和授权核实。
"""

from __future__ import annotations

import argparse
import re
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING or __package__:
    from .read_board import parse_board, visible_lines
else:
    from read_board import parse_board, visible_lines

REVISION = re.compile(r"^<!-- rail-plan: ([A-Za-z0-9._-]+) -->[ \t]*$", re.M)
CASE = re.compile(r"([A-Z][A-Z0-9_-]*-T[0-9]+)(?=\s|$)")


def identifiers(value: str) -> set[str]:
    return set(re.split(r"[,，、\s]+", value.strip()))


def check_handoff(plan: str, tests: str, board: str) -> str:
    revisions: list[list[str]] = [REVISION.findall(text) for text in (plan, tests, board)]
    if len(revisions[0]) != 1 or not revisions[0] == revisions[1] == revisions[2]:
        raise ValueError("missing or mismatched rail-plan revision")
    section = re.search(
        r"^## 验收标准[ \t]*\n(.*?)(?=^## |\Z)", "\n".join(visible_lines(plan)), re.M | re.S
    )
    declared = re.findall(r"^- (A[0-9]+)[ \t]+\S", section[1] if section else "", re.M)
    ac = set(declared)
    if not ac or len(ac) != len(declared):
        raise ValueError("missing or duplicate acceptance criteria")

    cases: dict[str, set[str]] = {}
    for line in visible_lines(tests):
        if not line.strip().startswith("|"):
            continue
        cells = [s.strip() for s in line.strip().strip("|").split("|")]
        match = CASE.match(cells[0])
        if not match:
            continue
        name = match[1]
        if name in cases or len(cells) < 4 or not all(cells):
            raise ValueError(f"{name}: duplicate or incomplete case")
        cases[name] = identifiers(cells[-1])
        if not cases[name] <= ac:
            raise ValueError(f"{name}: unknown AC {sorted(cases[name] - ac)}")
    missing = ac.difference(*cases.values())
    if missing:
        raise ValueError(f"AC without test: {sorted(missing)}")

    cards = parse_board(board)
    graph: TopologicalSorter[str] = TopologicalSorter()
    assigned: set[str] = set()
    for card in cards.values():
        # Completed entries from the legacy board have no case references.
        if card.section == "done" and not card.cases:
            continue
        if not card.cases:
            raise ValueError(f"{card.name}: missing case references")
        unknown = set(card.cases) - cases.keys()
        if unknown:
            raise ValueError(f"{card.name}: unknown case {sorted(unknown)}")
        assigned.update(card.cases)
        for dep in card.depends:
            if dep not in cards:
                raise ValueError(f"{card.name}: missing dependency {dep}")
        graph.add(card.name, *card.depends)
    try:
        graph.prepare()
    except CycleError as exc:
        raise ValueError(f"dependency cycle: {exc.args[1]}") from exc

    if cases.keys() - assigned:
        raise ValueError(f"unassigned cases: {sorted(cases.keys() - assigned)}")
    return revisions[0][0]


def check_documents(folder: Path, board: str) -> str:
    return check_handoff(
        (folder / "PLAN.md").read_text(encoding="utf-8"),
        (folder / "TEST.md").read_text(encoding="utf-8"),
        board,
    )


def check_project(root: Path) -> str:
    folder = root / "kanban"
    return check_documents(folder, (folder / "BOARD.md").read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only checks for a single approved planning revision. "
            "Never grants permission."
        ),
    )
    parser.add_argument("--project-dir", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        version = check_project(args.project_dir)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"handoff blocked: {exc}\n")
    print(f"handoff OK: {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
