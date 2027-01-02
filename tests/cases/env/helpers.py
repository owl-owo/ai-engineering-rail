"""在隔离的临时 Git 仓库准备工作流示例、调用实际命令并操作任务卡。"""

import os
import re
import subprocess
import sys
from pathlib import Path

from cases.env.fixtures import UI_BOARD, UI_PLAN, UI_TEST

ROOT = Path(__file__).resolve().parents[3]


def create_repo(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / ".codex"))
    if sys.platform == "darwin" and os.environ.get("CODEX_SANDBOX") == "seatbelt":
        # npm 默认搜索 shell 时可能先命中沙箱不可访问的 PATH 目录。
        monkeypatch.setenv("npm_config_script_shell", "/bin/sh")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "ALLOW_TEST_MODIFY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    path = tmp_path / "project"
    path.mkdir()
    for cmd in (
        ["init", "-b", "main"],
        ["config", "user.email", "test@example.com"],
        ["config", "user.name", "Test"],
        ["commit", "--allow-empty", "-m", "base"],
    ):
        subprocess.run(["git", *cmd], cwd=path, check=True, capture_output=True)
    return path


def example_files():
    """Return standalone UI-v1 PLAN, TEST, and BOARD fixtures decoupled from doc/plan.md."""
    return [UI_PLAN, UI_TEST, UI_BOARD]


def run(repo, *args, success=True):
    result = subprocess.run(args, cwd=repo, capture_output=True, text=True)
    log = result.stdout + result.stderr
    assert (result.returncode == 0) == success, log
    return log


def rail(repo, script, *args, **kwargs):
    return run(repo, sys.executable, ROOT / "scripts" / (script + ".py"), *args, **kwargs)


def move(board, name, column):
    from scripts.workflow.read_board import parse_board

    text = board.read_text().rstrip() + "\n"
    block = re.search(rf"^- \*\*`{name}`.*\n(?:  .*\n)*", text, re.M)[0]
    header = f"## {column}\n"
    board.write_text(text.replace(block, "").replace(header, header + block))
    assert parse_board(board.read_text())[name].section == column.lower()


def claim(repo, board, name):
    from scripts.workflow.read_board import parse_board

    rail(repo, "workflow/check_tasks", "--cards", name)
    move(board, name, "In Progress")
    rail(repo, "workflow/check_tasks", "--cards", name, "--resume")
    return parse_board(board.read_text())[name]


def create_kanban(repo):
    folder = repo / "kanban"
    folder.mkdir()
    for name, value in zip(("PLAN", "TEST", "BOARD"), example_files(), strict=True):
        (folder / f"{name}.md").write_text(value)
    return folder
