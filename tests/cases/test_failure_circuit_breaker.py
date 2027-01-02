"""守护失败计数熔断器（failure_limit.py）、check_all.sh 计数复位与端到端交付防借证。"""

import hashlib
import json
import shutil
import subprocess
import sys

import pytest
from scripts.tools import cli
from scripts.workflow import failure_limit
from scripts.workflow.failure_limit import DEFAULT_STATE_FILE
from scripts.workflow.read_board import parse_board

from cases.env.helpers import ROOT, claim, example_files, move, rail, run

UI = "- **`UI-02` Fix** `[scope: src | executor: owl-delegate | depends: UI-01]`\n"
DONE = "## Done\n- **`UI-01` Reproduced** `[scope: baseline]`\n"

STATUS = "src/start/status.ts"
FIXED = """
export function ack(id) {
  let label = '启动中'
  return (sec, feedback) => {
    if (feedback === id) label = '运行中'
    if (sec >= 5 && label !== '运行中') label = '等待超时'
    return label
  }
}
"""
BASELINE = FIXED.replace("'启动中'", "'运行中'")
INCOMPLETE = FIXED.replace("'等待超时'", "'启动失败'")
REGRESSION = """
import test from 'node:test'
import { strictEqual as expect } from 'node:assert'
import { ack } from './start/status.ts'

test('UI-T1', () => {
  const page = ack('B')
  expect(page(0), '启动中')
  expect(page(1), '启动中')
  expect(page(5), '等待超时')
})
test('UI-T2', () => {
  const page = ack('B')
  expect(page(1), '启动中')
  expect(page(2, 'B'), '运行中')
  expect(page(6), '运行中')
})
test('UI-T3', () => {
  const page = ack('B')
  const at5 = page(5)
  expect(page(6, 'B'), '运行中')
  expect(at5, '等待超时')
})
test('UI-T4', () => {
  const page = ack('B')
  expect(page(1, 'A'), '启动中')
  expect(page(2, 'B'), '运行中')
})
test('UI-T5', () => {
  for (const order of [['B', undefined], [undefined, 'B']]) {
    const page = ack('B')
    page(5, order[0])
    expect(page(5, order[1]), '运行中')
    expect(page(6), '运行中')
  }
})
"""


def _command(repo, script, *args):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / script), *args],
        cwd=repo,
        text=True,
        capture_output=True,
    )


def _batch(repo, *args):
    result = _command(repo, "workflow/check_tasks.py", "--cards", "UI-02", "--json", *args)
    data = json.loads(result.stdout)
    assert data["ok"] is (result.returncode == 0)
    return data


def _report(repo, event, name="first.log", error="wrong status"):
    (repo / name).write_text(error)
    return _command(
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


@pytest.fixture
def board(repo):
    file = repo / "kanban/BOARD.md"
    file.parent.mkdir()
    file.write_text("## Todo\n" + UI + DONE)
    return file


@pytest.fixture
def ui_project(repo):
    (repo / "src/start").mkdir(parents=True)
    (repo / STATUS).write_text(BASELINE)
    (repo / "package.json").write_text(
        json.dumps({"type": "module", "scripts": {"test": "node --test --test-reporter=tap"}})
    )
    (repo / "existing.test.js").write_text(
        """import test from 'node:test'
import {strictEqual} from 'node:assert'
import {ack} from './src/start/status.ts'
test('existing', () => {
  const page = ack('A')
  strictEqual(page(1, 'A'), '运行中')
  strictEqual(page(2, 'B'), '运行中')
})
"""
    )
    return repo


def test_duplicate_log_is_idempotent_and_third_identical_failure_trips(repo, board):
    state = repo / DEFAULT_STATE_FILE
    for event in ("job-1", "job-2"):
        assert _report(repo, event).returncode == 0
    before = state.read_bytes()
    assert _report(repo, "job-1", "copy.log").returncode == 0
    assert _report(repo, "job-2", error="different failure").returncode != 0
    assert state.read_bytes() == before
    assert json.loads(before)["UI-02"]["attempts"] == 2
    assert _report(repo, "job-3").returncode == 2
    assert json.loads(state.read_text())["UI-02"]["tripped"]
    assert "## Blocked\n" + UI in board.read_text()
    before = state.read_bytes()
    for flags in ([], ["--accepted"]):
        result = _command(repo, "workflow/failure_limit.py", "reset", "--card", "UI-02", *flags)
        assert result.returncode != 0 and state.read_bytes() == before


def test_interrupted_board_move_still_blocks_tripped_card(repo, board, monkeypatch):
    board.write_text(board.read_text().replace("Todo", "In Progress"))
    original = board.read_bytes()
    state = repo / DEFAULT_STATE_FILE

    def interrupted(*args, **kwargs):
        raise OSError("board unavailable")

    monkeypatch.setattr(failure_limit, "append_blocked_to_board", interrupted)
    for _ in range(2):
        assert failure_limit.record_failure("UI-02", "timeout", state, board) == 0
    with pytest.raises(OSError, match="unavailable"):
        failure_limit.record_failure("UI-02", "timeout", state, board)
    assert board.read_bytes() == original and json.loads(state.read_text())["UI-02"]["tripped"]
    assert "tripped" in _batch(repo, "--resume")["error"]
    assert not _batch(repo)["ok"]


def test_missing_earlier_failure_record_blocks_fresh_checkout(repo, board):
    board.write_text(board.read_text().replace(DONE, "  - 失败记录: old-2\n" + DONE))
    assert "missing failure" in _batch(repo)["error"]
    assert _report(repo, "old-1").returncode == 0
    assert "missing failure" in _batch(repo)["error"]
    assert _report(repo, "old-2").returncode == 0
    assert _batch(repo)["ok"]
    assert _report(repo, "newer", error="other failure").returncode == 0
    assert "missing failure" in _batch(repo)["error"]
    state = repo / DEFAULT_STATE_FILE
    state.write_text('{"UI-02": {}}')
    assert "inconsistent" in _batch(repo)["error"]


def test_interrupted_counter_write_preserves_previous_state(repo, board, monkeypatch):
    state = repo / DEFAULT_STATE_FILE
    assert _report(repo, "run-1").returncode == 0
    old = state.read_bytes()

    def fail(*args):
        raise OSError("storage full")

    monkeypatch.setattr(type(state), "replace", fail)
    with pytest.raises(OSError, match="storage full"):
        failure_limit.record_failure("UI-02", "timeout", state, board)
    assert state.read_bytes() == old


def test_eight_distinct_failures_trip_and_block_original_card(repo, board):
    state = repo / DEFAULT_STATE_FILE
    for attempt in range(1, 9):
        result = _report(repo, f"run-{attempt}", error=f"failure-{attempt}")
        assert result.returncode == (2 if attempt == 8 else 0)
        saved = json.loads(state.read_text())["UI-02"]
        assert saved["attempts"] == attempt and saved["consecutive"] == 1
        assert saved["tripped"] == (attempt == 8)
    blocked = board.read_bytes()
    assert _report(repo, "run-9").returncode == 2
    assert board.read_bytes() == blocked
    assert board.read_text().count("`UI-02`") == 1
    assert "## Blocked\n" + UI in board.read_text()
    assert saved["last_fp"] in board.read_text()


@pytest.mark.parametrize("final", [False, True])
def test_only_final_gate_resets_non_tripped_card_counter(repo, board, monkeypatch, final):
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
        assert _report(repo, event).returncode == 0
    assert _report(repo, "a", "copied.log").returncode == 0
    cmd = ["bash", str(gate)]
    if final:
        cmd += ["--card", "UI-02", "--final"]
    subprocess.run(cmd, cwd=repo, check=True)
    assert (repo / "steps").read_text().splitlines() == ["check"] * 6
    if final:
        assert json.loads((repo / "kanban/errors.json").read_text()) == {}
    else:
        assert json.loads((repo / DEFAULT_STATE_FILE).read_text())["UI-02"]["consecutive"] == 2
        assert _report(repo, "c").returncode == 2
        assert json.loads((repo / DEFAULT_STATE_FILE).read_text())["UI-02"]["tripped"]


def test_failed_reset_preserves_failure_and_in_progress_state(repo, board, monkeypatch):
    board.write_text(board.read_text().replace("Todo", "In Progress"))
    assert _report(repo, "retry-1").returncode == 0
    state = repo / DEFAULT_STATE_FILE
    original = state.read_bytes(), board.read_bytes()

    def full_disk(*args):
        raise OSError("storage full")

    monkeypatch.setattr(failure_limit, "_save_state", full_disk)
    with pytest.raises(OSError, match="storage full"):
        failure_limit.reset_card("UI-02", state)
    assert (state.read_bytes(), board.read_bytes()) == original
    assert not _batch(repo)["ok"]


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
        _command(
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
    outcome = _batch(repo)
    assert not outcome["ok"]
    assert "missing failure record" in outcome["error"]


def test_end_to_end_reproduce_partial_recovery_and_frozen_regression(ui_project, tmp_path):
    repo = ui_project
    folder = repo / "kanban"
    board = folder / "BOARD.md"
    rail(repo, "tools/cli", "init", "--lang", "ts")
    assert list(folder.iterdir()) == [board]
    assert "kanban/TEST.md" in (repo / "AGENTS.md").read_text()
    files = dict(zip(("PLAN", "TEST", "BOARD"), example_files(), strict=True))
    for name, value in files.items():
        (folder / f"{name}.md").write_text(value)
    rail(repo, "tools/cli", "init", "--lang", "ts")
    assert all((folder / f"{name}.md").read_text() == value for name, value in files.items())
    assert "UI-v1" in rail(repo, "workflow/check_plan")

    assert claim(repo, board, "UI-01").executor == "main"
    observe = """import {ack} from './src/start/status.ts'
const page = ack('B'); console.log(JSON.stringify([page(0),page(5),page(6,'B')]))"""

    def labels():
        return json.loads(run(repo, "node", "--input-type=module", "-e", observe))

    assert labels()[0] == "运行中"
    old = tmp_path / "baseline"
    shutil.copytree(repo, old, ignore=shutil.ignore_patterns(".git", ".*"))
    move(board, "UI-01", "Done")
    card = claim(repo, board, "UI-02")
    assert card.executor == "owl-delegate"
    assert any(scope in (repo / STATUS).relative_to(repo).parents for scope in card.scopes)
    receipt = repo / "receipt.json"
    request = dict(
        card=card.name,
        executor=card.executor,
        files=[STATUS],
        criteria=files["PLAN"].split("## 验收标准")[1].split("##")[0],
    )
    with receipt.open("x") as stream:
        (repo / STATUS).write_text(INCOMPLETE)
        json.dump({"request": "job-1", "status": "completed", **request}, stream)
    assert "UI-T" not in request["criteria"] and "A3" in request["criteria"]
    assert json.loads(receipt.read_text())["status"] == "completed"
    events = labels()
    assert events == ["启动中", "启动失败", "运行中"]
    (repo / "events.log").write_text(json.dumps(events, ensure_ascii=False))
    rail(
        repo,
        "workflow/failure_limit",
        "record",
        "--card",
        "UI-02",
        "--event-id",
        "job-1",
        "--log-file",
        "events.log",
    )
    pointer = "  - 失败记录: job-1\n"
    board.write_text(board.read_text().replace("  - 仅向项目", pointer + "  - 仅向项目"))
    rail(repo, "workflow/check_plan")
    rail(repo, "workflow/check_tasks", "--cards", "UI-02", "--resume")
    for name in ("UI-02", "UI-03"):
        rail(repo, "workflow/check_tasks", "--cards", name, success=False)
    assert json.loads((repo / DEFAULT_STATE_FILE).read_text())["UI-02"]["attempts"] == 1
    (repo / STATUS).write_text(FIXED)
    assert labels() == ["启动中", "等待超时", "运行中"]
    assert "# pass 5" in run(
        repo,
        "node",
        "--test-reporter=tap",
        "--input-type=module",
        "-e",
        REGRESSION.replace("./start/", "./src/start/"),
    )
    rail(
        repo,
        "workflow/failure_limit",
        "reset",
        "--card",
        "UI-02",
        "--accepted",
        "--state-file",
        "kanban",
        success=False,
    )
    rail(repo, "workflow/check_tasks", "--cards", "UI-03", success=False)
    assert json.loads((repo / DEFAULT_STATE_FILE).read_text())["UI-02"]["attempts"] == 1
    rail(repo, "workflow/failure_limit", "reset", "--card", "UI-02", "--accepted")
    assert json.loads((repo / DEFAULT_STATE_FILE).read_text()) == {}
    board.write_text(board.read_text().replace(pointer, ""))
    move(board, "UI-02", "Done")

    assert claim(repo, board, "UI-03").executor == "main"
    for path in (old, repo):
        (path / "src/start.test.ts").write_text(REGRESSION)
    red = run(old, "npm", "test", "--", "src/start.test.ts", success=False)
    assert "not ok 1 - UI-T1" in red and "运行中" in red and "启动中" in red
    assert not (old / DEFAULT_STATE_FILE).exists()
    assert "# pass 5" in run(repo, "npm", "test", "--", "src/start.test.ts")
    full = run(repo, "npm", "test")
    assert "# pass 6" in full and "existing" in full
    move(board, "UI-03", "Done")
    rail(repo, "workflow/check_plan")
    for name in ("PLAN", "TEST"):
        assert (folder / f"{name}.md").read_text() == files[name]


def test_staged_candidate_cannot_borrow_worktree_report(ui_project, tmp_path):
    repo = ui_project
    (repo / "src/start.test.ts").write_text(REGRESSION)
    run(repo, "git", "add", ".")
    head = run(repo, "git", "rev-parse", "HEAD")
    tree = run(repo, "git", "write-tree")
    (repo / STATUS).write_text(FIXED)
    version = hashlib.sha256((repo / STATUS).read_bytes()).hexdigest()
    report = run(repo, "npm", "test")
    assert "# pass 6" in report
    scope = cli.collect_changes(repo, staged=True)
    assert STATUS in scope.paths and "let label = '运行中'" in scope.diff
    assert "let label = '启动中'" not in scope.diff
    candidate = tmp_path / "candidate"
    run(repo, "git", "checkout-index", "--all", f"--prefix={candidate}/")
    assert hashlib.sha256((candidate / STATUS).read_bytes()).hexdigest() != version
    assert " - UI-T1" in run(candidate, "npm", "test", success=False)
    assert run(repo, "git", "write-tree") == tree
    assert run(repo, "git", "rev-parse", "HEAD") == head
    assert (repo / STATUS).read_text() == FIXED

    run(repo, "git", "add", "--", STATUS)
    corrected = run(repo, "git", "write-tree")
    assert corrected != tree
    snapshot = tmp_path / "corrected"
    run(repo, "git", "checkout-index", "--all", f"--prefix={snapshot}/")
    assert "# pass 6" in run(snapshot, "npm", "test")
    run(repo, "git", "diff", "--cached", "--check")
    run(repo, "git", "commit", "-m", "fix: wait for current feedback")
    assert run(repo, "git", "rev-parse", "HEAD^{tree}") == corrected
    assert run(repo, "git", "rev-parse", "HEAD^") == head
    assert run(repo, "git", "remote") == ""


def test_done_card_cannot_prove_different_code_version(ui_project, approved, tmp_path):
    board = approved / "BOARD.md"
    code = ui_project / STATUS
    code.write_text(FIXED)
    (ui_project / "src/start.test.ts").write_text(REGRESSION)
    version = hashlib.sha256(code.read_bytes()).hexdigest()
    report = tmp_path / "simulation.log"
    report.write_text(version + "\n" + run(ui_project, "npm", "test"))
    assert "# pass 6" in report.read_text()
    for name in ("UI-01", "UI-02", "UI-03"):
        move(board, name, "Done")
    code.write_text(INCOMPLETE)
    assert hashlib.sha256(code.read_bytes()).hexdigest() != report.read_text().splitlines()[0]
    assert parse_board(board.read_text())["UI-02"].section == "done"
    assert " - UI-T3" in run(ui_project, "npm", "test", success=False)
