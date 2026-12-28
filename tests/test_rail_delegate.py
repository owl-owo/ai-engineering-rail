"""Executor metadata must preserve the existing batch and CLI contracts."""

import json
import subprocess
import sys

import pytest
from scripts.route_check import parse_board, validate

from conftest import ROOT


@pytest.mark.parametrize(
    ("field", "expected"),
    [
        ("", "main"),
        (" | executor: main", "main"),
        (" | executor: native", "native"),
        (" | executor: owl-delegate", "owl-delegate"),
    ],
)
def test_executor_is_independent_of_tier_and_route(field, expected):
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


def test_mixed_batch_checks_all_paths_and_dependencies():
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


def test_external_card_preserves_dispatch_json_without_plugin(tmp_path):
    board = tmp_path / "BOARD.md"
    board.write_text("## Todo\n- **`A` Escape** `[scope: csv | executor: owl-delegate]`\n")
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/route_check.py"),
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
