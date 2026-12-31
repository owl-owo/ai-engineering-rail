"""Exercise the installer from outside the plugin, including a five-entry upgrade."""

import json
import os
import subprocess

import pytest

from conftest import ROOT

BASE = {"init", "run", "review", "commit", "prune"}
NEW = {"fix-bug"}
HOSTS = (".claude", ".codex")


def install(home, *args, ok=True):
    return subprocess.run(
        ["bash", ROOT / "scripts/install.sh", *args],
        cwd=home.parent,
        env={**os.environ, "HOME": str(home)},
        capture_output=True,
        text=True,
        check=ok,
    )


@pytest.mark.parametrize("upgrade", [False, True])
def test_host_entrypoints_and_user_settings(tmp_path, upgrade):
    home = tmp_path / "personal home"
    for host in HOSTS:
        skills = home / host / "skills"
        skills.mkdir(parents=True)
        if upgrade:
            for name in BASE:
                (skills / f"rail-{name}").symlink_to(ROOT / "skills" / name)
    config = home / ".claude/settings.json"
    hook = {"hooks": [{"command": "user-check"}]}
    settings = {"theme": "dark", "hooks": {"PreToolUse": [hook]}}
    config.write_text(json.dumps(settings))
    rules = home / ".codex/AGENTS.md"
    original = "personal rules\n"
    stale = "<!-- ai-engineering-rail:start -->\nold\n<!-- ai-engineering-rail:end -->\n"
    rules.write_text(original + (stale if upgrade else ""))
    plugin = home / ".gemini/config/plugins/ai-engineering-rail"
    link = home / ".claude/rules/ai-engineering-rail.md"
    for _ in range(2):
        install(home)
        assert plugin.resolve() == ROOT
        assert {p.parent.name for p in plugin.glob("skills/*/SKILL.md")} == BASE | NEW
        for host in HOSTS:
            actual = {p.name: p.resolve() for p in (home / host / "skills").iterdir()}
            assert actual == {f"rail-{n}": ROOT / "skills" / n for n in BASE | NEW}
        assert link.is_symlink() and link.samefile(ROOT / "rules/AGENTS.md")
        assert rules.read_bytes().count(link.read_bytes()) == 1
        hooks = json.loads(config.read_text())["hooks"]["PreToolUse"]
        assert len(hooks) == 2 and hooks[0] == hook
    install(home, "--uninstall")
    assert not plugin.is_symlink() and not link.is_symlink()
    assert rules.read_text() == original
    assert json.loads(config.read_text()) == settings
    for host in HOSTS:
        assert not list((home / host / "skills").iterdir())


@pytest.mark.parametrize("host", HOSTS)
@pytest.mark.parametrize("name", sorted(BASE | NEW))
def test_foreign_link_prevents_partial_upgrade(tmp_path, host, name):
    home = tmp_path / "home"
    dst = home / host / "skills" / f"rail-{name}"
    dst.parent.mkdir(parents=True)
    foreign = tmp_path / "external"
    foreign.mkdir()
    dst.symlink_to(foreign)
    result = install(home, ok=False)
    assert result.returncode and str(dst) in result.stderr
    assert [p for p in home.rglob("*") if not p.is_dir() or p.is_symlink()] == [dst]
    install(home, "--uninstall")
    assert dst.is_symlink() and dst.samefile(foreign)
