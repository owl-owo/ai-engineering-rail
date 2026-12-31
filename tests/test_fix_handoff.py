"""Drive the real state file and board from separate processes, like a resumed card."""

import json
import subprocess
import sys

import pytest

from conftest import ROOT

BREAKER = [sys.executable, str(ROOT / "scripts/circuit_breaker.py")]
RUN = (ROOT / "skills/run/SKILL.md").read_text()
CARD = "FIX-101"


def record(root, error, *, board=True):
    args = [*BREAKER, "record", "--card", CARD, "--error", error]
    if not board:
        args.append("--no-board")
    return subprocess.run(args, cwd=root, capture_output=True, text=True)


def state(root):
    return json.loads((root / ".agents/.circuit_breaker.json").read_text())[CARD]


@pytest.mark.parametrize("board", [True, False])
@pytest.mark.parametrize("limit", [3, 8])
def test_resume_and_stop_at_the_exact_threshold(tmp_path, board, limit):
    path = tmp_path / "kanban/BOARD.md"
    if board:
        path.parent.mkdir()
        path.write_text(
            f"## In Progress\n- **`{CARD}` Fix** `[scope: src | depends: none]`\n"
            "  - AC original\n\n## Blocked\n"
        )
    for attempt in range(1, limit + 1):
        error = "wrong date" if limit == 3 or attempt % 2 else "wrong month"
        result = record(tmp_path, error, board=board)
        assert result.returncode == (2 if attempt == limit else 0)
        current = state(tmp_path)
        assert current["attempts"] == attempt
        assert current["consecutive"] == (attempt if limit == 3 else 1)
        assert current["tripped"] == (attempt == limit)
    before = path.read_bytes() if board else None
    assert record(tmp_path, "different failure", board=board).returncode == 2
    assert state(tmp_path) == current
    if board:
        assert path.read_bytes() == before
        active, blocked = path.read_text().split("## Blocked")
        assert CARD not in active and blocked.count(CARD) == 1
        assert "AC original" in blocked and current["last_fp"] in blocked
        check = [sys.executable, str(ROOT / "scripts/route_check.py"), "--cards", CARD]
        assert subprocess.run(check, cwd=tmp_path).returncode != 0
    else:
        assert not path.parent.exists()


@pytest.mark.parametrize("final", [False, True])
def test_only_final_gate_can_reset_the_original_card(tmp_path, monkeypatch, final):
    # Exercise gate_check.sh itself. Stub only the six expensive checks, including
    # recursive pytest. A reset still executes the real state transition.
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    gate = scripts / "gate_check.sh"
    gate.write_bytes((ROOT / "scripts/gate_check.sh").read_bytes())
    for name in ("circuit_breaker.py", "route_check.py"):
        (scripts / name).write_bytes((ROOT / "scripts" / name).read_bytes())
    launcher = tmp_path / "uv"
    launcher.write_text(
        "#!/bin/bash\n"
        'if [[ "$3" == scripts/circuit_breaker.py ]]; then\n'
        "  shift 2\n"
        '  exec "$TEST_PYTHON" "$@"\n'
        "fi\n"
        "echo check >> steps\n"
    )
    launcher.chmod(0o700)
    monkeypatch.setenv("PATH", str(tmp_path), prepend=":")
    monkeypatch.setenv("TEST_PYTHON", sys.executable)
    monkeypatch.setenv("CARD_ID", CARD)
    for _ in range(2):
        assert record(tmp_path, "wrong date", board=False).returncode == 0
    command = ["bash", str(gate)]
    if not final:
        command = ["env", "-u", "CARD_ID", *command]
    subprocess.run(command, cwd=tmp_path, check=True)
    assert (tmp_path / "steps").read_text().splitlines() == ["check"] * 6
    if final:
        assert json.loads((tmp_path / ".agents/.circuit_breaker.json").read_text()) == {}
    else:
        assert state(tmp_path)["consecutive"] == 2
        assert record(tmp_path, "wrong date", board=False).returncode == 2
        assert state(tmp_path)["tripped"]


def test_accounting_error_cannot_indicate_success(tmp_path):
    path = tmp_path / ".agents"
    path.write_text("user file")
    assert record(tmp_path, "wrong date", board=False).returncode != 0
    assert path.read_text() == "user file"
    assert not (tmp_path / "kanban").exists()


def test_handoff_uses_original_card_without_recursive_dispatch():
    handoff = RUN.split("## 失败交接")[1].split("## 验收与故障处理")[0]
    assert handoff.count("rail-fix-bug") == 1
    assert "rail-explore" not in handoff
    for phrase in (
        "外部委派异常",
        "预期红灯",
        "已证实且原卡授权",
        "原卡 ID",
        "重复上报",
        "禁止递归派单",
        "env -u CARD_ID",
        "门禁通过但业务 AC 失败",
        "全部 AC",
    ):
        assert phrase in handoff
