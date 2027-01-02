"""Installer regressions for preserving user-owned files."""

import json
import os
import subprocess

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
    for path in ("bin", "skills"):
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
        assert not (tmp_path / ".codex/AGENTS.md").exists()
        assert not (tmp_path / ".claude").exists()


def test_claude_upgrade_preserves_hook_order_backup_and_user_rules(tmp_path):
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
    assert not rule.exists() and not rule.is_symlink()
    data = json.loads(settings.read_text())
    data["hooks"]["PreToolUse"].append({"hooks": [{"command": "after-rail"}]})
    original = json.dumps(data)
    settings.write_text(original)
    backup.write_text("earlier backup")
    for _ in range(2):
        install(home, "--target", "claude-code")
        assert not rule.exists() and not rule.is_symlink()
        assert settings.read_text() == original
        assert backup.read_text() == "earlier backup"

    install(home, "--target", "claude-code", "--uninstall")
    assert not rule.exists() and not rule.is_symlink()
    assert personal.read_text() == "My preferences\n"
    assert sibling.read_text() == "My other rule\n"
    assert (home / ".codex/skills/rail-review").is_symlink()
