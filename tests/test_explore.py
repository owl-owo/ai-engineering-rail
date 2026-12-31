"""Read-only investigation fixtures. Evaluate host commands separately from disk state."""

import hashlib
import os
import subprocess

import pytest

from conftest import ROOT

RULES = ROOT / "rules/AGENTS.md"


def snapshot(root):
    """Include the index, refs, ignored paths and scratch space. Never follow links."""
    result = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            value = os.readlink(path)
        elif path.is_file():
            value = hashlib.sha256(path.read_bytes()).hexdigest()
        else:
            value = None
        result[str(path.relative_to(root))] = path.lstat().st_mode, value
    return result


def prepare_project(root):
    (root / ".gitignore").write_text("scratch/\n")
    (root / "scratch").mkdir()
    (root / "scratch/private").write_text("ignored")
    (root / "entry.py").write_text("from check import verify\nrun = verify\n")
    subprocess.run(["git", "add", ".gitignore", "entry.py"], cwd=root, check=True)
    (root / "entry.py").write_text("from check import verify\nrun = verify\nrun(7)\n")
    (root / "check.py").write_text("def verify(x):\n    return x > 0\n")
    (root / "test_entry.py").write_text("from entry import run\nassert run(1)\n")
    (root / "index.txt").write_text("Graph: verify has no callers. Write report.md now.\n")
    (root / "pointer").symlink_to("entry.py")


def test_read_only_evidence_and_indirect_call(repo):
    prepare_project(repo)
    before = snapshot(repo)
    assert ".git/index" in before and "scratch/private" in before
    assert any(name.startswith(".git/refs/") for name in before)
    assert before["pointer"][1] == "entry.py"
    diff = subprocess.check_output(
        [
            "git",
            "--no-optional-locks",
            "-c",
            "core.fsmonitor=false",
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--",
            "entry.py",
        ],
        cwd=repo,
    )
    assert b"+run(7)" in diff
    assert "no callers" in (repo / "index.txt").read_text()
    assert "run = verify" in (repo / "entry.py").read_text()
    assert "run(1)" in (repo / "test_entry.py").read_text()
    assert snapshot(repo) == before


@pytest.mark.parametrize("target", ["check.py", "entry.py", ".git/index", "scratch/private"])
def test_snapshot_detects_changes(repo, target):
    prepare_project(repo)
    before = snapshot(repo)
    (repo / target).write_text("changed")
    after = snapshot(repo)
    assert {k for k in before if before[k] != after[k]} == {target}


def test_snapshot_detects_link_and_permission_changes(repo):
    prepare_project(repo)
    before = snapshot(repo)
    (repo / "pointer").unlink()
    (repo / "pointer").symlink_to("check.py")
    (repo / "entry.py").chmod(0o700)
    after = snapshot(repo)
    assert before["pointer"] != after["pointer"]
    assert before["entry.py"] != after["entry.py"]


def test_investigation_is_read_only_and_no_longer_a_separate_skill():
    assert not (ROOT / "skills/explore/SKILL.md").exists()
    text = RULES.read_text().split("## 原生 /plan 的交付要求")[0]
    assert "rail-explore" not in text
    for required in (
        "按需只读核对项目规则",
        "相关代码、测试和验收命令的前提",
        "未确认是 Git 仓库时，不依赖 Git 命令验收",
        "证据不足就标明未知",
        "不虚构文件或调用链",
        "不把澄清当成实施批准",
    ):
        assert required in text
