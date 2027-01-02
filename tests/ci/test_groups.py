"""Exercise the real Makefile with a recording launcher, without starting Codex."""

import subprocess
import sys
from pathlib import Path

import pytest

from cases.env.helpers import ROOT

CASES = "run python -m pytest tests/cases"
CI = "run python -m pytest tests/ci"
AGENT = "run python evals/runner.py"


@pytest.mark.parametrize(
    "group, expected",
    [
        (None, [CASES]),
        ("cases", [CASES]),
        ("ci", [CI]),
        ("agent", [AGENT]),
        ("all", [CASES, CI, AGENT]),
        ("", []),
        ("cases ci", []),
        ("unknown", []),
    ],
)
def test_make_selects_exact_groups(tmp_path, monkeypatch, group, expected):
    result, calls = invoke(tmp_path, monkeypatch, group)
    assert calls == expected
    assert (result.returncode == 0) == bool(expected)


@pytest.mark.parametrize("failed", [CASES, CI, AGENT])
def test_all_reports_other_groups_after_a_failure(tmp_path, monkeypatch, failed):
    monkeypatch.setenv("FAIL_GROUP", failed)
    result, calls = invoke(tmp_path, monkeypatch, "all")
    assert result.returncode != 0
    assert calls == [CASES, CI, AGENT]


def invoke(tmp_path: Path, monkeypatch, group):
    (tmp_path / "Makefile").write_bytes((ROOT / "Makefile").read_bytes())
    launcher = tmp_path / "uv"
    launcher.write_text('#!/bin/sh\necho "$*" >> calls\ntest "$*" != "$FAIL_GROUP"\n')
    launcher.chmod(0o700)
    monkeypatch.setenv("PATH", str(tmp_path), prepend=":")
    for key in ("TEST", "MAKEFLAGS", "MAKELEVEL", "MFLAGS"):
        monkeypatch.delenv(key, raising=False)
    args = [] if group is None else [f"TEST={group}"]
    result = subprocess.run(["make", "test", *args], cwd=tmp_path, capture_output=True)
    log = tmp_path / "calls"
    return result, log.read_text().splitlines() if log.exists() else []


def test_workflow_keeps_guard_and_limits_execution_to_cases():
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    gate = (ROOT / "scripts/checks/check_all.sh").read_text()
    assert "run: bash scripts/checks/check_all.sh" in workflow
    assert "RAIL_GUARD_BASE:" in workflow and "RAIL_TEST_MIGRATION:" in workflow
    assert "tests/agent" not in workflow and "tests/ci" not in workflow
    assert "evals/" not in workflow
    assert "uv run python scripts/checks/check_test_edits.py" in gate
    assert [line for line in gate.splitlines() if line.startswith("run_step ")][-1] == (
        'run_step "[6/6] pytest" uv run python -m pytest tests/cases'
    )


@pytest.mark.parametrize("problem", ["missing", "permission", "quota", "no-evidence"])
def test_unavailable_agent_cannot_pass(tmp_path, problem):
    # Never invoke a real client or use the developer's login for this negative test.
    if problem != "missing":
        cli = tmp_path / "codex"
        cli.write_text(
            "#!/bin/sh\n"
            'if [ "$1" = sandbox ]; then exit 0; fi\n'
            'if [ "$PROBLEM" = quota ]; then echo usageLimitExceeded >&2; exit 1; fi\n'
            """echo '{"type":"turn.completed"}'\n"""
        )
        cli.chmod(0o700)
    env = {"PATH": str(tmp_path), "HOME": str(tmp_path), "PROBLEM": problem}
    if problem != "permission":
        env["CODEX_API_KEY"] = "placeholder"
    result = subprocess.run(
        [sys.executable, ROOT / "evals/runner.py"],
        env={**env, "TMPDIR": str(tmp_path)},
        cwd=tmp_path,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 2, result.stderr
    assert "未完成" in result.stdout
    assert "rail-run 通过" not in result.stdout
