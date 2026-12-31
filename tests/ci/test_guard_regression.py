"""Exercise local and CI diffs in disposable Git repositories."""

import subprocess

import pytest
from scripts.checks import check_test_edits as guard_tests


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


@pytest.fixture
def baseline(repo, monkeypatch):
    monkeypatch.delenv("RAIL_GUARD_BASE", raising=False)
    path = repo / "tests/test_example.py"
    path.parent.mkdir()
    path.write_text("def test_example():\n    assert 2 + 2 == 4\n")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "existing test")
    return path, git(repo, "rev-parse", "HEAD")


@pytest.mark.parametrize("staged", [False, True])
def test_local_deletion(repo, baseline, staged):
    path, _ = baseline
    path.unlink()
    if staged:
        git(repo, "add", "-u")
    assert guard_tests.check_project(repo) == 1


@pytest.mark.parametrize("change", ["delete", "mark.skip", "mark.xfail", "skip"])
def test_push_checks_entire_range(repo, baseline, monkeypatch, change):
    path, base = baseline
    if change == "delete":
        path.unlink()
    else:
        marker = f"pytest.{change}"
        prefix = f"@{marker}\n" if change.startswith("mark.") else f"{marker}()\n"
        path.write_text(prefix + path.read_text())
    git(repo, "commit", "-am", "change test")
    git(repo, "commit", "--allow-empty", "-m", "unrelated follow-up")
    monkeypatch.setenv("RAIL_GUARD_BASE", base)
    assert guard_tests.check_project(repo) == 1


def test_pr_merge_against_target_parent(repo, baseline, monkeypatch):
    path, base = baseline
    git(repo, "switch", "-c", "feature")
    path.write_text("def test_example():\n    pass\n")
    git(repo, "commit", "-am", "change assertion")
    git(repo, "switch", "main")
    git(repo, "merge", "--no-ff", "feature", "-m", "test merge")
    monkeypatch.setenv("RAIL_GUARD_BASE", base)
    assert guard_tests.check_project(repo) == 1


def test_normal_additions_and_non_test_changes(repo, baseline, monkeypatch):
    path, base = baseline
    path.write_text(path.read_text() + "    assert True\n")
    (repo / "app.py").write_text("print('hello')\n")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "add coverage")
    monkeypatch.setenv("RAIL_GUARD_BASE", base)
    assert guard_tests.check_project(repo) == 0


@pytest.mark.parametrize("bad_base", ["", "0" * 40, "f" * 40, "--stat", "HEAD"])
def test_invalid_ci_base_fails_closed(repo, baseline, monkeypatch, capsys, bad_base):
    monkeypatch.setenv("RAIL_GUARD_BASE", bad_base)
    assert guard_tests.check_project(repo) == 1
    assert "RAIL_GUARD_BASE" in capsys.readouterr().err
