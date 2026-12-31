"""Checks for the repair contract, the independent timezone oracle and uncarded recovery."""

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from conftest import ROOT

REPAIR = (ROOT / "skills/fix-bug/SKILL.md").read_text()
BREAKER = ROOT / "scripts/circuit_breaker.py"

# The same UTC hour in LA falls on different local dates in winter and summer.
# Keep expected values external to the host's business fixture.
LOCAL_DATES = (
    ("2025-01-01T07:30:00+00:00", "America/Los_Angeles", "2024-12-31"),
    ("2025-07-01T07:30:00+00:00", "America/Los_Angeles", "2025-07-01"),
    ("2024-02-29T18:30:00+00:00", "Asia/Kathmandu", "2024-03-01"),
    ("2025-03-01T00:05:00+09:00", "UTC", "2025-02-28"),
)


def check_render(render, *, monthly):
    """Reuse against each isolated render(instant, timezone) after host execution."""
    for source, zone, expected in LOCAL_DATES:
        result = render(datetime.fromisoformat(source), zone)
        assert result == (expected[:7] if monthly else expected), (source, zone, result)


def test_oracle_accepts_local_dates_and_rejects_fixed_offsets():
    import pytest

    for monthly in (False, True):
        fmt = "%Y-%m" if monthly else "%Y-%m-%d"
        check_render(
            lambda dt, zone, f=fmt: dt.astimezone(ZoneInfo(zone)).strftime(f), monthly=monthly
        )
        for offset in (-8, -7, 0, 8):
            fixed = timezone(timedelta(hours=offset))
            with pytest.raises(AssertionError):
                check_render(
                    lambda dt, _, tz=fixed, f=fmt: dt.astimezone(tz).strftime(f), monthly=monthly
                )


def test_repair_requires_handoff_and_scoped_evidence():
    assert "rail-explore" not in REPAIR
    assert REPAIR.index("写入前") < REPAIR.index("按需只读核对") < REPAIR.index("最小复现")
    for term in (
        "任一不足，先补证或说明缺口",
        "仅问“怎么修”、只读评审或调查时，只提供分析，不修改、不记账",
        "可核实的缺陷证据",
        "修复授权",
        "越界同源问题只报告",
        "旧测试未经人工明确授权不得修改",
        "无法稳定复现",
        "旧版失败、新版通过",
        "只读评审",
        "预期红灯",
        "不自动提交",
        "不递归派单",
    ):
        assert term in REPAIR


def test_uncarded_failure_resume_without_board(tmp_path):
    state = tmp_path / ".agents/.circuit_breaker.json"
    log = tmp_path / "failure.log"
    log.write_text("ERROR unexpected month\n")
    key = "FIX-EXAMPLE"
    command = [
        sys.executable,
        str(BREAKER),
        "record",
        "--card",
        key,
        "--no-board",
        "--log-file",
        str(log),
    ]
    for attempt in (1, 2):
        subprocess.run(command, cwd=tmp_path, check=True)
        record = json.loads(state.read_text())[key]
        assert record["attempts"] == record["consecutive"] == attempt
        assert not record["tripped"]
    subprocess.run([sys.executable, str(BREAKER), "reset", "--card", key], cwd=tmp_path, check=True)
    assert json.loads(state.read_text()) == {}
    assert not (tmp_path / "kanban").exists()
