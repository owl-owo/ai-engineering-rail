"""Installer regressions for preserving user-owned files."""

import json
import os
import subprocess

import pytest

from cases.env.helpers import ROOT

INSTALL = ROOT / "scripts/tools/install.sh"


def install(home, *args):
    return subprocess.run(
        ["bash", str(INSTALL), *args],
        env={**os.environ, "HOME": str(home)},
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def test_piped_installer_local_checkout(tmp_path):
    env = {**os.environ, "HOME": str(tmp_path), "RAIL_HOME": str(tmp_path / "local")}
    (tmp_path / "local").mkdir()
    for path in ("bin", "rules", "skills"):
        (tmp_path / "local" / path).symlink_to(ROOT / path)
    for args in [[], ["--uninstall"]]:
        subprocess.run(
            ["bash", "-s", "--", "--target", "codex", *args],
            input=INSTALL.read_text(),
            env=env,
            text=True,
            check=True,
        )
        assert (tmp_path / ".codex/skills/rail-review").is_symlink() == (not args)
        assert not (tmp_path / ".claude").exists()


def test_claude_rule_upgrade_preserves_hook_order_and_backup(tmp_path):
    home = tmp_path / "home with space"
    claude = home / ".claude"
    rule = claude / "rules/owl-rail.md"
    settings = claude / "settings.json"
    backup = claude / "settings.json.bak"
    personal = claude / "CLAUDE.md"
    sibling = rule.with_name("personal.md")
    sibling.parent.mkdir(parents=True)
    personal.write_text("My preferences\n")
    sibling.write_text("My other rule\n")

    install(home)  # Default multi-host install.
    assert rule.is_symlink() and rule.samefile(ROOT / "rules/AGENTS.md")
    rule.unlink()  # Earlier installs registered skills and hooks only.
    data = json.loads(settings.read_text())
    data["hooks"]["PreToolUse"].append({"hooks": [{"command": "after-rail"}]})
    original = json.dumps(data)
    settings.write_text(original)
    backup.write_text("earlier backup")
    for _ in range(2):
        install(home, "--target", "claude-code")
        assert rule.is_symlink() and rule.samefile(ROOT / "rules/AGENTS.md")
        assert settings.read_text() == original
        assert backup.read_text() == "earlier backup"

    install(home, "--target", "claude-code", "--uninstall")
    assert not rule.is_symlink() and not rule.exists()
    assert personal.read_text() == "My preferences\n"
    assert sibling.read_text() == "My other rule\n"
    assert (home / ".codex/skills/rail-review").is_symlink()


@pytest.mark.parametrize("kind", ["file", "foreign-link", "broken-link"])
def test_claude_rule_conflicts_keep_user_files(tmp_path, kind):
    rule = tmp_path / ".claude/rules/owl-rail.md"
    rule.parent.mkdir(parents=True)
    other = tmp_path / "another-rule.md"
    if kind == "file":
        rule.write_text("User rule")
    else:
        if kind == "foreign-link":
            other.write_text("User rule")
        rule.symlink_to(other)
    with pytest.raises(subprocess.CalledProcessError) as error:
        install(tmp_path, "--target", "claude-code")
    assert str(rule) in error.value.stderr
    assert not (tmp_path / ".claude/settings.json").exists()
    assert not (tmp_path / ".claude/skills").exists()
    install(tmp_path, "--target", "claude-code", "--uninstall")
    if kind == "file":
        assert not rule.is_symlink() and rule.read_text() == "User rule"
    else:
        assert rule.is_symlink() and rule.readlink() == other
        if kind == "foreign-link":
            assert other.read_text() == "User rule"


def test_claude_rule_follows_source_changes_and_unlinks_after_source_loss(tmp_path):
    checkout = tmp_path / "local checkout"
    home = tmp_path / "home"
    source = checkout / "rules/AGENTS.md"
    rule = home / ".claude/rules/owl-rail.md"
    source.parent.mkdir(parents=True)
    (checkout / "plugin.json").write_text("{}")
    (checkout / "skills").symlink_to(ROOT / "skills")
    (checkout / "scripts/tools").mkdir(parents=True)
    script = checkout / "scripts/tools/install.sh"
    script.write_bytes(INSTALL.read_bytes())

    def run(*args):
        subprocess.run(
            ["bash", str(script), "--target", "claude-code", *args],
            env={**os.environ, "HOME": str(home)},
            check=True,
        )

    with pytest.raises(subprocess.CalledProcessError):
        run()
    assert not rule.is_symlink()
    source.write_text("original")
    run()
    source.write_text("updated")
    assert rule.read_text() == "updated"
    source.unlink()
    run("--uninstall")
    assert not rule.is_symlink()
    assert not (home / ".codex").exists()
