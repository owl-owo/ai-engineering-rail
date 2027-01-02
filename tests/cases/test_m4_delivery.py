"""Exercise the documented UI project, including a misleading completed receipt."""

import hashlib
import json
import shutil
import subprocess
import sys

import pytest
from scripts.tools import cli
from scripts.workflow.check_tasks import validate
from scripts.workflow.failure_limit import DEFAULT_STATE_FILE
from scripts.workflow.read_board import parse_board

from cases.env.helpers import ROOT, claim, example_files, move, rail, run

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


@pytest.fixture
def project(repo):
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


def test_m4_01_reproduce_partial_recovery_and_frozen_regression(project, tmp_path):
    repo = project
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
    # Record a single dispatch with the approved AC and only the affected source file.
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
    # New process, same card. Do not dispatch again or unlock the downstream task.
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
    # A missing reset acknowledgement cannot advance the board.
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


def test_m4_04_staged_candidate_cannot_borrow_a_worktree_report(project, tmp_path):
    repo = project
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

    # Simulate an approved local commit only inside the disposable fixture.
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


@pytest.mark.parametrize(
    ("field", "expected"),
    [
        ("", "main"),
        (" | executor: main", "main"),
        (" | executor: native", "native"),
        (" | executor: owl-delegate", "owl-delegate"),
    ],
)
def test_m4_02_executor_is_independent_of_tier_and_route(field, expected):
    board = f"## Todo\n- **`A` Export** `[tier: high | route: single | scope: csv{field}]`"
    assert parse_board(board)["A"].executor == expected
    assert validate(board, ["A"]) == ["A"]


@pytest.mark.parametrize(
    "value",
    ["", "   ", "subagent", "nativ", "main | executor: native", "native | executor: native"],
)
def test_m4_02_invalid_executor_stops_dispatch(value):
    board = f"## In Progress\n- **`A` Export** `[scope: csv | executor: {value}]`"
    with pytest.raises(ValueError, match="A: .*executor"):
        validate(board, ["A"])


def test_m4_02_mixed_batch_checks_all_paths_and_dependencies():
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


def test_m4_02_external_card_preserves_dispatch_json_without_plugin(tmp_path):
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


def test_m4_03_done_cannot_prove_a_different_version(project, approved, tmp_path):
    board = approved / "BOARD.md"
    code = project / STATUS
    code.write_text(FIXED)
    (project / "src/start.test.ts").write_text(REGRESSION)
    version = hashlib.sha256(code.read_bytes()).hexdigest()
    report = tmp_path / "simulation.log"
    report.write_text(version + "\n" + run(project, "npm", "test"))
    assert "# pass 6" in report.read_text()
    for name in ("UI-01", "UI-02", "UI-03"):
        move(board, name, "Done")
    code.write_text(INCOMPLETE)
    assert hashlib.sha256(code.read_bytes()).hexdigest() != report.read_text().splitlines()[0]
    assert parse_board(board.read_text())["UI-02"].section == "done"
    assert " - UI-T3" in run(project, "npm", "test", success=False)


def test_m4_04_independent_tools_do_not_require_dispatch_context(repo):
    for name in ("fix-bug", "commit", "review", "prune"):
        guide = (ROOT / "skills" / name / "SKILL.md").read_text()
        for internal in (
            "kanban/",
            "BOARD.md",
            "owl-rail",
            "rail-plan",
            "rail-run",
            "任务卡",
            "看板",
            "原卡",
            "按卡",
            "卡号",
            "CARD_ID",
            "workflow/failure_limit",
        ):
            assert internal not in guide, (name, internal)
    # Incidental project files must not influence an independent prompt audit.
    board = repo / "kanban/BOARD.md"
    board.parent.mkdir()
    board.write_text("## Blocked\n- **`UI-02` confidential-content**\n")
    audit = ROOT / "skills/prune/scripts/prompt_audit.py"
    output = run(repo, sys.executable, audit, repo)
    assert "confidential-content" not in output and "BLOCKED_HOTSPOT" not in output
