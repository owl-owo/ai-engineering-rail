"""M1-01 to M1-03. Installer, available stage guides and read-only review."""

import json
import os
import shutil
import subprocess

import pytest
from scripts.tools import cli

from cases.env.helpers import ROOT

INITIAL_TOOLS = {"init", "review", "commit", "prune"}
TOOLS = INITIAL_TOOLS | {"fix-bug"}
ENTRIES = {"rail-plan": "plan", "rail-run": "run", **{f"rail-{n}": n for n in TOOLS}}
HOSTS = (".claude", ".codex")


def install(home, *args, ok=True):
    return subprocess.run(
        ["bash", ROOT / "scripts/tools/install.sh", *args],
        cwd=home.parent,
        env={**os.environ, "HOME": str(home)},
        capture_output=True,
        text=True,
        check=ok,
    )


@pytest.mark.parametrize("upgrade", [None, "five", "six"])
def test_m1_01_host_entrypoints_and_user_settings(tmp_path, upgrade):
    home = tmp_path / "personal home"
    for host in HOSTS:
        skills = home / host / "skills"
        skills.mkdir(parents=True)
        if upgrade:
            previous = INITIAL_TOOLS if upgrade == "five" else TOOLS
            for name in previous | {"run"}:
                (skills / f"rail-{name}").symlink_to(ROOT / "skills" / name)
    config = home / ".claude/settings.json"
    hook = {"hooks": [{"command": "user-check"}]}
    settings = {"theme": "dark", "hooks": {"PreToolUse": [hook]}}
    config.write_text(json.dumps(settings))
    rules = home / ".codex/AGENTS.md"
    original = "personal rules\n"
    stale = "<!-- owl-rail:start -->\nold\n<!-- owl-rail:end -->\n"
    rules.write_text(original + (stale if upgrade else ""))
    plugin = home / ".gemini/config/plugins/owl-rail"
    link = home / ".claude/rules/owl-rail.md"
    for _ in range(2):
        install(home)
        assert plugin.resolve() == ROOT
        assert {p.parent.name for p in plugin.glob("skills/*/SKILL.md")} == set(ENTRIES.values())
        for host in HOSTS:
            actual = {p.name: p.resolve() for p in (home / host / "skills").iterdir()}
            assert actual == {key: ROOT / "skills" / name for key, name in ENTRIES.items()}
        assert link.is_symlink() and link.samefile(ROOT / "rules/AGENTS.md")
        assert rules.read_bytes().count(link.read_bytes()) == 1
        assert rules.read_text().count("<!-- owl-rail:start -->") == 1
        hooks = json.loads(config.read_text())["hooks"]["PreToolUse"]
        assert len(hooks) == 2 and hooks[0] == hook
    install(home, "--uninstall")
    assert not plugin.is_symlink() and not link.is_symlink()
    assert rules.read_text() == original
    assert json.loads(config.read_text()) == settings
    for host in HOSTS:
        assert not list((home / host / "skills").iterdir())


@pytest.mark.parametrize("host", HOSTS)
@pytest.mark.parametrize("name", sorted(ENTRIES))
def test_m1_01_foreign_link_prevents_partial_upgrade(tmp_path, host, name):
    home = tmp_path / "home"
    dst = home / host / "skills" / name
    dst.parent.mkdir(parents=True)
    foreign = tmp_path / "external"
    foreign.mkdir()
    dst.symlink_to(foreign)
    result = install(home, ok=False)
    assert result.returncode and str(dst) in result.stderr
    assert [p for p in home.rglob("*") if not p.is_dir() or p.is_symlink()] == [dst]
    install(home, "--uninstall")
    assert dst.is_symlink() and dst.samefile(foreign)


def test_m1_01_incomplete_workflow_leaves_existing_install_untouched(tmp_path):
    src = tmp_path / "rail"
    home = tmp_path / "home"
    (src / "scripts/tools").mkdir(parents=True)
    shutil.copy(ROOT / "scripts/tools/install.sh", src / "scripts/tools")
    shutil.copy(ROOT / "plugin.json", src)
    shutil.copytree(ROOT / "skills", src / "skills")
    (src / "skills/run/references/delegate.md").write_text("")
    managed = home / ".codex/skills/rail-run"
    managed.parent.mkdir(parents=True)
    managed.symlink_to(src / "skills/run")
    check = subprocess.run(
        ["bash", src / "scripts/tools/install.sh", "--target", "codex"],
        env={**os.environ, "HOME": str(home)},
        capture_output=True,
        text=True,
    )
    assert check.returncode != 0 and "delegate.md" in check.stderr
    assert managed.is_symlink() and list(managed.parent.iterdir()) == [managed]
    assert not (home / ".codex/AGENTS.md").exists()


@pytest.mark.parametrize("target,host", [("codex", ".codex"), ("claude-code", ".claude")])
@pytest.mark.parametrize("uninstall", [False, True])
@pytest.mark.parametrize("retired", ["owl-rail", "explore"])
def test_m1_01_retired_skill_cleanup_is_scoped(tmp_path, target, host, uninstall, retired):
    entry_name = "owl-rail" if retired == "owl-rail" else f"rail-{retired}"
    entry = tmp_path / host / "skills" / entry_name
    entry.parent.mkdir(parents=True)
    command = ["bash", str(ROOT / "scripts/tools/install.sh"), "--target", target]
    if uninstall:
        command.append("--uninstall")

    def sync():
        subprocess.run(command, cwd=tmp_path, env={**os.environ, "HOME": str(tmp_path)}, check=True)

    entry.symlink_to(ROOT / f"skills/{retired}")
    sync()
    assert not os.path.lexists(entry)

    foreign = tmp_path / f"another-checkout/skills/{retired}"
    entry.symlink_to(foreign)
    sync()
    assert entry.is_symlink() and entry.readlink() == foreign

    entry.unlink()
    entry.write_text("personal")
    sync()
    assert entry.read_text() == "personal"


def test_m1_02_installed_entries_expose_plan_and_run_workflows(tmp_path):
    """Discovery only. Selecting a guide in a real conversation needs a host trial."""
    install(tmp_path, "--target", "codex")
    home = tmp_path / ".codex"
    rules_text = (home / "AGENTS.md").read_text()
    for stage, ref in (
        ("plan", "references/handoff-artifacts.md"),
        ("run", "references/delegate.md"),
    ):
        skill_name = f"rail-{stage}"
        entry = home / "skills" / skill_name
        assert skill_name in rules_text
        assert entry.is_symlink()
        assert ref in (entry / "SKILL.md").read_text()
        assert (entry / ref).read_text().strip()


def test_m1_03_review_does_not_claim_a_todo_or_start_an_executor(
    repo, approved, monkeypatch, capsys
):
    board = approved / "BOARD.md"
    before = board.read_bytes()
    code = repo / "page.py"
    code.write_text("status = 'running'\n")
    subprocess.run(["git", "add", "page.py"], cwd=repo, check=True)
    sentinel = repo.parent / "unexpected"
    for exe in ("claude", "codex", "gemini-app-run", "owl-delegate"):
        fake = repo.parent / exe
        fake.write_text(f'#!/bin/sh\ntouch "{sentinel}"\n')
        fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(repo.parent) + ":/usr/bin:/bin")
    monkeypatch.setattr(cli, "cmd_check", lambda *args: 0)
    assert cli.cmd_review(repo, [], staged=True) == 0
    bundle = capsys.readouterr().out
    assert "page.py" in bundle and "Semantic review pending" in bundle
    assert all(s not in bundle for s in ("按卡", "kanban/", "PLAN.md", "TEST.md", "BOARD.md"))
    assert not sentinel.exists()
    assert board.read_bytes() == before and code.read_text() == "status = 'running'\n"


def test_language_detection_uses_configuration_before_sources(tmp_path):
    packs = cli.discover_language_packs()

    def selected():
        return [pack.lang for pack in cli.resolve_target_packs(tmp_path, packs)]

    (tmp_path / "hello.py").write_text("print('ok')\n")
    assert selected() == ["py"]
    (tmp_path / "CMakeLists.txt").write_text("project(example)\n")
    assert selected() == ["cpp"]
    (tmp_path / "pyproject.toml").write_text("[project]\nname='example'\n")
    assert selected() == ["cpp", "py"]
    assert [p.lang for p in cli.resolve_target_packs(tmp_path, packs, "cpp")] == ["cpp"]


@pytest.mark.parametrize(("filename", "lang"), [("src/main.cpp", "cpp"), ("tests/x.tsx", "ts")])
def test_language_detection_without_configuration(tmp_path, filename, lang):
    source = tmp_path / filename
    source.parent.mkdir(parents=True)
    source.write_text("")
    packs = cli.discover_language_packs()
    assert [p.lang for p in cli.resolve_target_packs(tmp_path, packs)] == [lang]


@pytest.mark.parametrize("name", ["main.cpp", "hello.py", "task.ts"])
def test_nested_demo_does_not_select_a_language(tmp_path, name):
    demo = tmp_path / "tests/agent/projects/sample"
    demo.mkdir(parents=True)
    (demo / name).write_text("")
    packs = cli.discover_language_packs()
    assert not cli.resolve_target_packs(tmp_path, packs)
    assert cli.resolve_target_packs(demo, packs)
    source = tmp_path / "src/projects"
    source.mkdir(parents=True)
    (source / name).write_text("")
    assert cli.resolve_target_packs(tmp_path, packs)
