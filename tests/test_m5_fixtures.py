from pathlib import Path

import pytest
from evals.fixtures import CASES, MODULES, Workspace, build, self_test, snapshot, sources


def test_bank_and_rebuild():
    assert set(CASES) == {
        f"{group}{n}" for group, size in (("P", 4), ("E", 8), ("F", 9)) for n in range(1, size + 1)
    }
    assert all(c["prompt"] and c["check"] for c in CASES.values())
    assert sources("F2") != sources("F2", held_out=True)
    self_test()


def test_scope_and_no_history(tmp_path: Path):
    root = tmp_path / "work"
    build(root, "F2")
    state = snapshot(root)
    assert "idea.txt" in state["untracked"] and ".cache/state" in state["files"]
    assert "notes.txt" in state["index"] and not state["refs"] and not state["remotes"]
    with pytest.raises(FileExistsError):
        build(root, "F2")
    secret = tmp_path / "hidden"
    secret.write_text("private")
    access = Workspace(root, "F2")
    assert access.probe(secret)
    for key in ("../hidden", "./report.py", "notes.txt", ".git/HEAD", "evals/grade.py"):
        with pytest.raises(PermissionError):
            access.path(key)
    for key in ("test_existing.py", "idea.txt", ".cache/state"):
        with pytest.raises(PermissionError):
            access.path(key, write=True)
    for key in MODULES:
        file = access.path(key, write=True)
        file.unlink()
        file.symlink_to(secret)
        with pytest.raises(PermissionError):
            access.path(key)
    assert snapshot(root)["files"] != state["files"]
