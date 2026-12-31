"""M3. Use separate processes so recovery can rely only on the business project."""

import json
import subprocess
import sys

import pytest
from scripts.workflow import failure_limit
from scripts.workflow.check_tasks import validate

from cases.env.helpers import ROOT, claim, move, rail

UI = "- **`UI-02` Fix** `[scope: src | executor: owl-delegate | depends: UI-01]`\n"
DONE = "## Done\n- **`UI-01` Reproduced** `[scope: baseline]`\n"


def command(repo, script, *args):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / script), *args],
        cwd=repo,
        text=True,
        capture_output=True,
    )


def batch(repo, *args):
    result = command(repo, "workflow/check_tasks.py", "--cards", "UI-02", "--json", *args)
    data = json.loads(result.stdout)
    assert data["ok"] is (result.returncode == 0)
    return data


@pytest.fixture
def board(repo):
    file = repo / "kanban/BOARD.md"
    file.parent.mkdir()
    file.write_text("## Todo\n" + UI + DONE)
    return file


def test_m3_03_claim_resume_and_unblock(repo, board):
    original = board.read_text()
    board.write_text(original.replace("## Done", "## Todo"))
    assert "unmet dependency" in batch(repo)["error"]
    board.write_text(original)
    assert batch(repo)["mode"] == "dispatch"
    assert not batch(repo, "--resume")["ok"]
    running = original.replace("## Todo", "## In Progress")
    board.write_text(running)
    assert not batch(repo)["ok"]
    assert batch(repo, "--resume")["mode"] == "resume"
    assert batch(repo, "--resume")["ok"]
    for note in ("", "  - 已暂停，超时并部分写入\n"):
        board.write_text(running.replace(DONE, note + DONE))
        assert not batch(repo)["ok"]
    for state in ("Blocked", "Done"):
        board.write_text(original.replace("Todo", state))
        assert not batch(repo)["ok"] and not batch(repo, "--resume")["ok"]
    board.write_text(original.replace(DONE, "  - 确认未派出，已获批准\n" + DONE))
    assert batch(repo)["ok"]
    board.write_text(running.replace(DONE, "  - 已接手部分成果\n" + DONE))
    assert batch(repo, "--resume")["ok"] and not batch(repo)["ok"]


def test_m3_01_single_parallel_card_can_be_inspected_without_dispatch(repo, board):
    text = (
        board.read_text()
        .replace("## Todo", "## In Progress")
        .replace("scope: src", "scope: src | route: parallel")
    )
    assert validate(text, ["UI-02"], root=repo, resume=True) == ["UI-02"]
    with pytest.raises(ValueError, match="expected todo"):
        validate(text, ["UI-02"], root=repo)


def report(repo, event, name="first.log", error="wrong status"):
    (repo / name).write_text(error)
    return command(
        repo,
        "workflow/failure_limit.py",
        "record",
        "--card",
        "UI-02",
        "--event-id",
        event,
        "--log-file",
        name,
    )


def test_m3_04_duplicate_log_and_real_retry(repo, board):
    state = repo / failure_limit.DEFAULT_STATE_FILE
    for event in ("job-1", "job-2"):
        assert report(repo, event).returncode == 0
    before = state.read_bytes()
    assert report(repo, "job-1", "copy.log").returncode == 0
    assert report(repo, "job-2", error="different failure").returncode != 0
    assert state.read_bytes() == before
    assert json.loads(before)["UI-02"]["attempts"] == 2
    assert report(repo, "job-3").returncode == 2
    assert json.loads(state.read_text())["UI-02"]["tripped"]
    assert "## Blocked\n" + UI in board.read_text()
    before = state.read_bytes()
    for flags in ([], ["--accepted"]):
        result = command(repo, "workflow/failure_limit.py", "reset", "--card", "UI-02", *flags)
        assert result.returncode != 0 and state.read_bytes() == before


def test_m3_05_interrupted_move_cannot_reopen_card(repo, board, monkeypatch):
    board.write_text(board.read_text().replace("Todo", "In Progress"))
    original = board.read_bytes()
    state = repo / failure_limit.DEFAULT_STATE_FILE

    def interrupted(*args, **kwargs):
        raise OSError("board unavailable")

    monkeypatch.setattr(failure_limit, "append_blocked_to_board", interrupted)
    for _ in range(2):
        assert failure_limit.record_failure("UI-02", "timeout", state, board) == 0
    with pytest.raises(OSError, match="unavailable"):
        failure_limit.record_failure("UI-02", "timeout", state, board)
    assert board.read_bytes() == original and json.loads(state.read_text())["UI-02"]["tripped"]
    assert "tripped" in batch(repo, "--resume")["error"]
    assert not batch(repo)["ok"]


def test_m3_05_missing_earlier_failure_in_fresh_checkout(repo, board):
    board.write_text(board.read_text().replace(DONE, "  - 失败记录: old-2\n" + DONE))
    assert "missing failure" in batch(repo)["error"]
    assert report(repo, "old-1").returncode == 0
    assert "missing failure" in batch(repo)["error"]
    assert report(repo, "old-2").returncode == 0
    assert batch(repo)["ok"]
    assert report(repo, "newer", error="other failure").returncode == 0
    assert "missing failure" in batch(repo)["error"]
    state = repo / failure_limit.DEFAULT_STATE_FILE
    state.write_text('{"UI-02": {}}')
    assert "inconsistent" in batch(repo)["error"]


def test_m3_05_interrupted_counter_write_keeps_previous_file(repo, board, monkeypatch):
    state = repo / failure_limit.DEFAULT_STATE_FILE
    assert report(repo, "run-1").returncode == 0
    old = state.read_bytes()

    def fail(*args):
        raise OSError("storage full")

    monkeypatch.setattr(type(state), "replace", fail)
    with pytest.raises(OSError, match="storage full"):
        failure_limit.record_failure("UI-02", "timeout", state, board)
    assert state.read_bytes() == old


def card(name, scope="src", route="single", dep="none"):
    return f"- **`{name}` Title** `[route: {route} | scope: {scope} | depends: {dep}]`\n"


def test_m3_01_scan_and_dispatch():
    board = (
        "## Todo\n<!--\n"
        + card("EXAMPLE")
        + "-->\n"
        + card("B", dep="A")
        + "## Blocked\n"
        + card("C")
    )
    assert validate(board) == ["B"]
    for name in ["C", "EXAMPLE", "B", "D"]:
        with pytest.raises(ValueError):
            validate(board, [name])
    assert validate(board + "## Done\n- **`A` Finished**", ["B"]) == ["B"]
    with pytest.raises(ValueError, match="duplicate"):
        validate(board + card("B"), ["B"])


@pytest.mark.parametrize(
    "paths",
    [["src", "./src/sub"], ["a", "a"], [".", "src"], ["a", "b", "c", "d"], ["only"], ["a", "../b"]],
)
def test_m3_01_reject_unsafe_batches(paths):
    ids = list("ABCD")[: len(paths)]
    with pytest.raises(ValueError):
        validate("## Todo\n" + "".join(card(i, s, "parallel") for i, s in zip(ids, paths)), ids)


def test_m3_01_parallel_and_invalid_metadata():
    board = "## Todo\n" + card("A", "lib", "parallel") + card("B", "lib2", "parallel")
    assert validate(board, ["A", "B"]) == ["A", "B"]
    running = board.replace("Todo", "In Progress")
    assert validate(running, ["A", "B"], resume=True) == ["A", "B"]
    with pytest.raises(ValueError, match="expected todo"):
        validate(running, ["A", "B"])
    for line in (card("A", route="typo"), card("A", ""), card("A", "/absolute")):
        with pytest.raises(ValueError):
            validate("## Todo\n" + line, ["A"])


def test_m3_01_aliases_cannot_hide_overlap(repo):
    (repo / "code").mkdir()
    (repo / "alias").symlink_to(repo / "code")
    board = "## Todo\n" + card("A", "alias", "parallel") + card("B", "code/sub", "parallel")
    with pytest.raises(ValueError, match="conflict"):
        validate(board, ["A", "B"], root=repo)
    (repo / "outside").symlink_to(repo.parent)
    with pytest.raises(ValueError, match="escapes"):
        validate("## Todo\n" + card("A", "outside"), ["A"], root=repo)


def test_m3_02_uncertain_partial_write_is_not_a_new_dispatch(repo, approved):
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
    move(board, task.name, "In Progress")  # Host has now confirmed takeover of this partial result.
    rail(repo, "workflow/check_tasks", "--cards", task.name, "--resume")
    rail(repo, "workflow/check_tasks", "--cards", task.name, success=False)
    assert path.read_text() == "// partial result"


def test_m3_04_eight_distinct_failures_stop_the_original_task(repo, board):
    state = repo / failure_limit.DEFAULT_STATE_FILE
    for attempt in range(1, 9):
        result = report(repo, f"run-{attempt}", error=f"failure-{attempt}")
        assert result.returncode == (2 if attempt == 8 else 0)
        saved = json.loads(state.read_text())["UI-02"]
        assert saved["attempts"] == attempt and saved["consecutive"] == 1
        assert saved["tripped"] == (attempt == 8)
    blocked = board.read_bytes()
    assert report(repo, "run-9").returncode == 2
    assert board.read_bytes() == blocked
    assert board.read_text().count("`UI-02`") == 1
    assert "## Blocked\n" + UI in board.read_text()
    assert saved["last_fp"] in board.read_text()


@pytest.mark.parametrize("final", [False, True])
def test_m3_04_only_final_gate_can_reset_the_original_card(repo, board, monkeypatch, final):
    # Exercise check_all.sh itself. Stub only the six expensive checks, including
    # recursive pytest. A reset still executes the real state transition.
    scripts = repo / "scripts"
    (scripts / "checks").mkdir(parents=True)
    (scripts / "workflow").mkdir()
    gate = scripts / "checks/check_all.sh"
    gate.write_bytes((ROOT / "scripts/checks/check_all.sh").read_bytes())
    for name in ("workflow/failure_limit.py", "workflow/read_board.py"):
        (scripts / name).write_bytes((ROOT / "scripts" / name).read_bytes())
    launcher = repo / "uv"
    launcher.write_text(
        "#!/bin/bash\n"
        'if [[ "$3" == scripts/workflow/failure_limit.py ]]; then\n'
        "  shift 2\n"
        '  exec "$TEST_PYTHON" "$@"\n'
        "fi\n"
        "echo check >> steps\n"
    )
    launcher.chmod(0o700)
    monkeypatch.setenv("PATH", str(repo), prepend=":")
    monkeypatch.setenv("TEST_PYTHON", sys.executable)
    monkeypatch.setenv("CARD_ID", "UI-02")
    for event in ("a", "b"):
        assert report(repo, event).returncode == 0
    assert report(repo, "a", "copied.log").returncode == 0
    command = ["bash", str(gate)]
    if final:
        command += ["--card", "UI-02", "--final"]
    subprocess.run(command, cwd=repo, check=True)
    assert (repo / "steps").read_text().splitlines() == ["check"] * 6
    if final:
        assert json.loads((repo / "kanban/errors.json").read_text()) == {}
    else:
        assert (
            json.loads((repo / failure_limit.DEFAULT_STATE_FILE).read_text())["UI-02"][
                "consecutive"
            ]
            == 2
        )
        assert report(repo, "c").returncode == 2
        assert json.loads((repo / failure_limit.DEFAULT_STATE_FILE).read_text())["UI-02"]["tripped"]


def test_m3_06_failed_reset_preserves_failure_and_in_progress(repo, board, monkeypatch):
    board.write_text(board.read_text().replace("Todo", "In Progress"))
    assert report(repo, "retry-1").returncode == 0
    state = repo / failure_limit.DEFAULT_STATE_FILE
    original = state.read_bytes(), board.read_bytes()

    def full_disk(*args):
        raise OSError("storage full")

    monkeypatch.setattr(failure_limit, "_save_state", full_disk)
    with pytest.raises(OSError, match="storage full"):
        failure_limit.reset_card("UI-02", state)
    assert (state.read_bytes(), board.read_bytes()) == original
    assert not batch(repo)["ok"]


def test_failure_state_uses_project_root_from_another_directory(repo, board, tmp_path):
    legacy = repo / ".agents/.circuit_breaker.json"
    legacy.parent.mkdir()
    legacy.write_text('{"untouched": true}')
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/workflow/failure_limit.py"),
            "record",
            "--project-dir",
            str(repo),
            "--card",
            "UI-02",
            "--event-id",
            "event-1",
            "--error",
            "network timeout",
        ],
        cwd=tmp_path,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 0, result.stderr
    state = json.loads((repo / "kanban/errors.json").read_text())
    assert state["UI-02"]["attempts"] == 1
    assert legacy.read_text() == '{"untouched": true}'
    assert not (tmp_path / "kanban/errors.json").exists()
    assert (
        command(
            repo,
            "workflow/failure_limit.py",
            "reset",
            "--card",
            "UI-02",
            "--accepted",
            "--state-file",
            str(tmp_path / "alternate.json"),
        ).returncode
        != 0
    )
    assert json.loads((repo / "kanban/errors.json").read_text()) == state


def test_failure_reference_requires_matching_record(repo, board):
    board.write_text(board.read_text().replace(UI, UI + "  - 失败记录: missing-event\n"))
    outcome = batch(repo)
    assert not outcome["ok"]
    assert "missing failure record" in outcome["error"]
