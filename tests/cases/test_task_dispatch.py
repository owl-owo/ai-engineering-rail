"""守护任务派发、并行路径/软链冲突、执行者校验与异常接手（check_tasks / read_board）。"""

import json
import subprocess
import sys

import pytest
from scripts.workflow.check_tasks import validate
from scripts.workflow.read_board import parse_board

from cases.env.helpers import ROOT, claim, move, rail

UI = "- **`UI-02` Fix** `[scope: src | executor: owl-delegate | depends: UI-01]`\n"
DONE = "## Done\n- **`UI-01` Reproduced** `[scope: baseline]`\n"


def _run_tasks_json(repo, *args):
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/workflow/check_tasks.py"),
            "--cards",
            "UI-02",
            "--json",
            *args,
        ],
        cwd=repo,
        text=True,
        capture_output=True,
    )
    data = json.loads(result.stdout)
    assert data["ok"] is (result.returncode == 0)
    return data


def _card(name, scope="src", route="single", dep="none"):
    return f"- **`{name}` Title** `[route: {route} | scope: {scope} | depends: {dep}]`\n"


@pytest.fixture
def board(repo):
    file = repo / "kanban/BOARD.md"
    file.parent.mkdir()
    file.write_text("## Todo\n" + UI + DONE)
    return file


def test_claim_resume_and_unblock_state_transitions(repo, board):
    original = board.read_text()
    board.write_text(original.replace("## Done", "## Todo"))
    assert "unmet dependency" in _run_tasks_json(repo)["error"]
    board.write_text(original)
    assert _run_tasks_json(repo)["mode"] == "dispatch"
    assert not _run_tasks_json(repo, "--resume")["ok"]
    running = original.replace("## Todo", "## In Progress")
    board.write_text(running)
    assert not _run_tasks_json(repo)["ok"]
    assert _run_tasks_json(repo, "--resume")["mode"] == "resume"
    assert _run_tasks_json(repo, "--resume")["ok"]
    for note in ("", "  - 已暂停，超时并部分写入\n"):
        board.write_text(running.replace(DONE, note + DONE))
        assert not _run_tasks_json(repo)["ok"]
    for state in ("Blocked", "Done"):
        board.write_text(original.replace("Todo", state))
        assert not _run_tasks_json(repo)["ok"] and not _run_tasks_json(repo, "--resume")["ok"]
    board.write_text(original.replace(DONE, "  - 确认未派出，已获批准\n" + DONE))
    assert _run_tasks_json(repo)["ok"]
    board.write_text(running.replace(DONE, "  - 已接手部分成果\n" + DONE))
    assert _run_tasks_json(repo, "--resume")["ok"] and not _run_tasks_json(repo)["ok"]


def test_single_parallel_card_can_be_resumed_without_new_dispatch(repo, board):
    text = (
        board.read_text()
        .replace("## Todo", "## In Progress")
        .replace("scope: src", "scope: src | route: parallel")
    )
    assert validate(text, ["UI-02"], root=repo, resume=True) == ["UI-02"]
    with pytest.raises(ValueError, match="expected todo"):
        validate(text, ["UI-02"], root=repo)


def test_scan_ignores_comments_and_dispatch_checks_dependencies():
    board = (
        "## Todo\n<!--\n"
        + _card("EXAMPLE")
        + "-->\n"
        + _card("B", dep="A")
        + "## Blocked\n"
        + _card("C")
    )
    assert validate(board) == ["B"]
    for name in ["C", "EXAMPLE", "B", "D"]:
        with pytest.raises(ValueError):
            validate(board, [name])
    assert validate(board + "## Done\n- **`A` Finished**", ["B"]) == ["B"]
    with pytest.raises(ValueError, match="duplicate"):
        validate(board + _card("B"), ["B"])


@pytest.mark.parametrize(
    "paths",
    [["src", "./src/sub"], ["a", "a"], [".", "src"], ["a", "b", "c", "d"], ["only"], ["a", "../b"]],
)
def test_unsafe_parallel_batches_are_rejected(paths):
    ids = list("ABCD")[: len(paths)]
    with pytest.raises(ValueError):
        validate("## Todo\n" + "".join(_card(i, s, "parallel") for i, s in zip(ids, paths)), ids)


def test_parallel_batch_and_invalid_card_metadata():
    board = "## Todo\n" + _card("A", "lib", "parallel") + _card("B", "lib2", "parallel")
    assert validate(board, ["A", "B"]) == ["A", "B"]
    running = board.replace("Todo", "In Progress")
    assert validate(running, ["A", "B"], resume=True) == ["A", "B"]
    with pytest.raises(ValueError, match="expected todo"):
        validate(running, ["A", "B"])
    for line in (_card("A", route="typo"), _card("A", ""), _card("A", "/absolute")):
        with pytest.raises(ValueError):
            validate("## Todo\n" + line, ["A"])


def test_symlink_aliases_and_escapes_cannot_hide_scope_overlap(repo):
    (repo / "code").mkdir()
    (repo / "alias").symlink_to(repo / "code")
    board = "## Todo\n" + _card("A", "alias", "parallel") + _card("B", "code/sub", "parallel")
    with pytest.raises(ValueError, match="conflict"):
        validate(board, ["A", "B"], root=repo)
    (repo / "outside").symlink_to(repo.parent)
    with pytest.raises(ValueError, match="escapes"):
        validate("## Todo\n" + _card("A", "outside"), ["A"], root=repo)


def test_uncertain_partial_write_blocks_re_dispatch_until_explicit_takeover(repo, approved):
    folder = approved
    board = folder / "BOARD.md"
    move(board, "UI-01", "Done")
    task = claim(repo, board, "UI-02")
    status = "src/start/status.ts"
    path = repo / status
    path.parent.mkdir(parents=True)
    path.write_text("// partial result")
    request = repo / "requests.log"
    request.write_text(f"req-01 {task.name} {task.executor} {status}\n")
    board.write_text(
        board.read_text().replace(
            "  - 仅向项目", "  - req-01 暂停，部分写入，回执不明\n  - 仅向项目"
        )
    )
    rail(repo, "workflow/check_tasks", "--cards", task.name, success=False)
    move(board, task.name, "Blocked")
    for flags in ([], ["--resume"]):
        assert "expected" in rail(
            repo, "workflow/check_tasks", "--cards", task.name, *flags, success=False
        )
    assert path.read_text() == "// partial result"
    assert request.read_text().splitlines() == ["req-01 UI-02 owl-delegate src/start/status.ts"]
    move(board, task.name, "In Progress")
    rail(repo, "workflow/check_tasks", "--cards", task.name, "--resume")
    rail(repo, "workflow/check_tasks", "--cards", task.name, success=False)
    assert path.read_text() == "// partial result"


@pytest.mark.parametrize(
    ("field", "expected"),
    [
        ("", "main"),
        (" | executor: main", "main"),
        (" | executor: native", "native"),
        (" | executor: owl-delegate", "owl-delegate"),
    ],
)
def test_executor_parsing_is_independent_of_tier_and_route(field, expected):
    board = f"## Todo\n- **`A` Export** `[tier: high | route: single | scope: csv{field}]`"
    assert parse_board(board)["A"].executor == expected
    assert validate(board, ["A"]) == ["A"]


@pytest.mark.parametrize(
    "value",
    ["", "   ", "subagent", "nativ", "main | executor: native", "native | executor: native"],
)
def test_invalid_executor_stops_dispatch(value):
    board = f"## In Progress\n- **`A` Export** `[scope: csv | executor: {value}]`"
    with pytest.raises(ValueError, match="A: .*executor"):
        validate(board, ["A"])


def test_mixed_executor_batch_checks_all_paths_and_dependencies():
    board = """## Todo
- **`A` Export** `[scope: src | route: parallel]`
- **`B` Inspect** `[scope: docs | route: parallel | executor: native]`
- **`C` Escape** `[scope: csv | route: parallel | executor: owl-delegate | depends: BASE]`
## Done
- **`BASE` Interface**
"""
    batch = ["A", "B", "C"]
    assert validate(board, batch) == batch
    with pytest.raises(ValueError, match="scope conflict: A, C"):
        validate(board.replace("scope: csv", "scope: src/escape.py"), batch)
    with pytest.raises(ValueError, match="C: unmet dependency BASE"):
        validate(board.replace("## Done", "## Blocked"), batch)


def test_external_executor_card_preserves_dispatch_json_without_plugin(tmp_path):
    board = tmp_path / "BOARD.md"
    board.write_text("## Todo\n- **`A` Escape** `[scope: csv | executor: owl-delegate]`\n")
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/workflow/check_tasks.py"),
            "--board",
            str(board),
            "--cards",
            "A",
            "--json",
        ],
        cwd=tmp_path,
        env={"HOME": str(tmp_path), "PATH": ""},
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(proc.stdout) == {
        "ok": True,
        "mode": "dispatch",
        "checked_cards": ["A"],
        "error": "",
    }
