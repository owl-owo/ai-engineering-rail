"""守护 PLAN/TEST/BOARD 三文件交接契约（check_plan.py）与版本一致性校验。"""

import pytest
from scripts.workflow.check_plan import check_handoff, check_project

from cases.env.helpers import example_files, move, rail

PLAN, TEST, BOARD = example_files()


def test_late_feedback_case_specifies_two_distinct_observations():
    rows = [line for line in TEST.splitlines() if line.startswith("| UI-T")]
    assert [row.split()[1] for row in rows] == [f"UI-T{i}" for i in range(1, 6)]
    late = rows[2].split("|")[3]
    assert late.index("5 秒") < late.index("等待超时") < late.index("6 秒") < late.index("运行中")


def test_approved_handoff_allows_progress_updates_without_mutating_plan_or_tests(repo):
    folder = repo / "kanban"
    folder.mkdir()
    for name, text in zip(("PLAN", "TEST", "BOARD"), (PLAN, TEST, BOARD)):
        (folder / f"{name}.md").write_text(text)
    assert check_project(repo) == "UI-v1"
    (folder / "BOARD.md").write_text(BOARD.replace("## Todo", "## In Progress"))
    assert check_project(repo) == "UI-v1"
    assert (folder / "TEST.md").read_text() == TEST
    assert (folder / "PLAN.md").read_text() == PLAN


@pytest.mark.parametrize(
    "plan,tests,board,error",
    [
        (PLAN, TEST, BOARD.replace("UI-v1", "old"), "revision"),
        (PLAN, TEST.replace("UI-T3", "UI-T2"), BOARD, "duplicate"),
        (PLAN, TEST.replace("A3", "A9"), BOARD, "unknown AC"),
        (PLAN, TEST.replace("、A3", ""), BOARD, "AC without test"),
        (PLAN, TEST, BOARD.replace("UI-T5", "UI-T9"), "unknown case"),
        (PLAN, TEST, BOARD.replace(",UI-T3", ""), "unassigned"),
        (PLAN, TEST, BOARD.replace("验收用例", "其他", 1), "UI-01"),
        (PLAN, TEST, BOARD.replace("depends: none", "depends: UI-03"), "cycle"),
        (PLAN, TEST, BOARD.replace("depends: UI-01", "depends: UI-09"), "dependency"),
        (PLAN, TEST, BOARD.replace("UI-03", "UI-02"), "duplicate ID"),
    ],
)
def test_incomplete_or_mismatched_handoff_is_rejected(plan, tests, board, error):
    with pytest.raises(ValueError, match=error):
        check_handoff(plan, tests, board)


def test_approved_plan_revision_requires_matching_versions():
    revised = [s.replace("UI-v1", "UI-v2") for s in (PLAN, TEST, BOARD)]
    revised[0] = revised[0].replace("5 秒", "8 秒")
    revised[1] = revised[1].replace("5 秒", "8 秒").replace("6 秒", "9 秒")
    with pytest.raises(ValueError, match="revision"):
        check_handoff(revised[0], TEST, BOARD)
    assert check_handoff(*revised) == "UI-v2"
    assert next(line for line in TEST.splitlines() if line.startswith("| UI-T4")) in revised[1]


def test_closed_card_in_current_plan_cannot_mask_dependency_cycle():
    closed = BOARD.replace("## Todo", "## Done").replace("depends: none", "depends: UI-03")
    with pytest.raises(ValueError, match="cycle"):
        check_handoff(PLAN, TEST, closed)


def test_hidden_criteria_and_duplicate_case_lists_do_not_count():
    with pytest.raises(ValueError, match="unknown AC"):
        check_handoff(
            PLAN.replace("- A1 ", "<!-- - A1 ").replace("- A2 ", "-->\n- A2 "), TEST, BOARD
        )
    with pytest.raises(ValueError, match="invalid case references"):
        check_handoff(
            PLAN, TEST, BOARD.replace("  - 只读复现", "  - 验收用例: UI-T2\n  - 只读复现")
        )


@pytest.mark.parametrize("resume", [False, True])
def test_changed_plan_blocks_previously_checked_batch(repo, approved, resume):
    folder = approved
    args = ["--cards", "UI-01"]
    if resume:
        move(folder / "BOARD.md", "UI-01", "In Progress")
        args.append("--resume")
    rail(repo, "workflow/check_plan")
    rail(repo, "workflow/check_tasks", *args)
    plan = folder / "PLAN.md"
    plan.write_text(plan.read_text().replace("UI-v1", "UI-v2"))
    assert "revision" in rail(repo, "workflow/check_tasks", *args, success=False)
    rail(repo, "workflow/check_tasks")
