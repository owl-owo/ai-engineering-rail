"""Use disposable local Git histories to check the same ranges as CI."""

import subprocess

import pytest
from scripts.checks import check_test_edits

# 独立列出必须保护的路径，避免生产清单遗漏时测试也跟着漏检。
PROTECTED = (
    "tests/ci/test_migration.py",
    "tests/ci/test_release.py",
    "tests/ci/env/release_api.py",
    "tests/ci/env/future.py",
)


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def save(repo, message):
    git(repo, "add", "--all")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture
def history(repo, monkeypatch):
    monkeypatch.delenv("RAIL_TEST_MIGRATION", raising=False)
    for path in ("tests/old.py", *PROTECTED):
        old = repo / path
        old.parent.mkdir(parents=True, exist_ok=True)
        old.write_text("def test_old():\n    assert 1 == 1\n")
    base = save(repo, "before")
    monkeypatch.setenv("RAIL_GUARD_BASE", base)
    (repo / "tests/old.py").unlink()
    (repo / "tests/new.py").write_text("def test_new():\n    assert 2 == 2\n")
    save(repo, "migration")
    return base + ":" + git(repo, "rev-parse", "HEAD:tests")


def test_approval_tracks_tests_only_and_expires_when_main_advances(repo, history, monkeypatch):
    assert check_test_edits.check_project(repo) == 1
    monkeypatch.setenv("RAIL_TEST_MIGRATION", history)
    assert check_test_edits.check_project(repo) == 0
    (repo / "README.md").write_text("unrelated")
    new_head = save(repo, "different commit, same tests tree")
    assert check_test_edits.check_project(repo) == 0
    monkeypatch.setenv("RAIL_TEST_MIGRATION", new_head + ":" + history.split(":")[1])
    assert check_test_edits.check_project(repo) == 1
    monkeypatch.setenv("RAIL_TEST_MIGRATION", history)
    (repo / "tests/new.py").write_text("def test_new():\n    assert 3 == 3\n")
    save(repo, "tests changed after review")
    assert check_test_edits.check_project(repo) == 1


@pytest.mark.parametrize("base", ["HEAD", "", "0" * 40, "a" * 40])
def test_invalid_base_fails_closed(repo, history, monkeypatch, base):
    monkeypatch.setenv("RAIL_GUARD_BASE", base)
    monkeypatch.setenv("RAIL_TEST_MIGRATION", history)
    assert check_test_edits.check_project(repo) == 1


@pytest.mark.parametrize("layer", ["working", "staged", "protected"])
def test_approval_never_covers_local_or_other_edits(repo, history, monkeypatch, layer):
    monkeypatch.setenv("RAIL_TEST_MIGRATION", history)
    monkeypatch.setenv("ALLOW_TEST_MODIFY", "1")
    (repo / ".rail-unlock").touch()
    if layer == "protected":
        (repo / PROTECTED[0]).unlink()
        save(repo, "unrelated removal")
    else:
        (repo / "tests/new.py").unlink()
        if layer == "staged":
            git(repo, "add", "-u")
    assert check_test_edits.check_project(repo) == 1


@pytest.mark.parametrize("marker", ["mark.skip", "mark.skipif", "mark.xfail", "xfail", "skip"])
def test_even_exact_approval_never_covers_skips(repo, history, monkeypatch, marker):
    (repo / "tests/new.py").write_text(f"@pytest.{marker}()\ndef test_new():\n    pass\n")
    save(repo, "forbidden marker")
    token = history.split(":")[0] + ":" + git(repo, "rev-parse", "HEAD:tests")
    monkeypatch.setenv("RAIL_TEST_MIGRATION", token)
    assert check_test_edits.check_project(repo) == 1


def test_local_authorization_does_not_hide_skips(repo, history, monkeypatch):
    monkeypatch.delenv("RAIL_GUARD_BASE")
    (repo / "tests/new.py").write_text("def test_new():\n    pass\n")
    assert check_test_edits.check_project(repo) == 1
    monkeypatch.setenv("ALLOW_TEST_MODIFY", "1")
    assert check_test_edits.check_project(repo) == 0
    (repo / "tests/new.py").write_text("def test_new():\n    pytest." + "skip()\n")
    assert check_test_edits.check_project(repo) == 1


@pytest.mark.parametrize("path", PROTECTED)
def test_matching_snapshot_still_protects_maintenance(repo, history, monkeypatch, capsys, path):
    # 删除后重新匹配快照，排除仅因授权过期而被拦截的情况。
    (repo / path).unlink()
    save(repo, "remove protected assertion")
    token = history.split(":")[0] + ":" + git(repo, "rev-parse", "HEAD:tests")
    monkeypatch.setenv("RAIL_TEST_MIGRATION", token)
    assert check_test_edits.check_project(repo) == 1
    errors = capsys.readouterr().err
    assert path in errors
    assert "tests/old.py" not in errors
