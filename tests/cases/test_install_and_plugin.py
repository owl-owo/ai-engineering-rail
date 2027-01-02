"""守护插件三端安装/卸载、结构校验（check_plugin.py）与独立 Skill 解耦红线。"""

import json
import os
import shutil
import subprocess

import pytest
from scripts.checks.check_plugin import validate_plugin

from cases.env.helpers import ROOT

INSTALL = ROOT / "scripts/tools/install.sh"
INITIAL_TOOLS = {"init", "review", "commit"}
TOOLS = INITIAL_TOOLS | {"fix-bug"}
ENTRIES = {"rail-plan": "plan", "rail-run": "run", **{f"rail-{n}": n for n in TOOLS}}
HOSTS = (".claude", ".codex")


def install(home, *args, ok=True):
    return subprocess.run(
        ["bash", str(INSTALL), *args],
        cwd=home.parent,
        env={**os.environ, "HOME": str(home)},
        capture_output=True,
        text=True,
        check=ok,
    )


@pytest.mark.parametrize("upgrade", [None, "five", "six"])
def test_install_and_uninstall_preserve_host_entries_and_user_settings(tmp_path, upgrade):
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
    rules.write_text(original)
    plugin = home / ".gemini/config/plugins/owl-rail"
    link = home / ".claude/rules/owl-rail.md"
    for _ in range(2):
        install(home)
        assert plugin.resolve() == ROOT
        assert {p.parent.name for p in plugin.glob("skills/*/SKILL.md")} == set(ENTRIES.values())
        for host in HOSTS:
            actual = {p.name: p.resolve() for p in (home / host / "skills").iterdir()}
            assert actual == {key: ROOT / "skills" / name for key, name in ENTRIES.items()}
        assert not link.exists() and not link.is_symlink()
        assert rules.read_text() == original
        hooks = json.loads(config.read_text())["hooks"]["PreToolUse"]
        assert len(hooks) == 2 and hooks[0] == hook
    install(home, "--uninstall")
    assert not plugin.is_symlink() and not link.exists()
    assert rules.read_text() == original
    assert json.loads(config.read_text()) == settings
    for host in HOSTS:
        assert not list((home / host / "skills").iterdir())


@pytest.mark.parametrize("host", HOSTS)
@pytest.mark.parametrize("name", sorted(ENTRIES))
def test_foreign_symlink_prevents_partial_upgrade(tmp_path, host, name):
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


def test_incomplete_workflow_leaves_existing_install_untouched(tmp_path):
    src = tmp_path / "rail"
    home = tmp_path / "home"
    (src / "scripts/tools").mkdir(parents=True)
    shutil.copy(INSTALL, src / "scripts/tools")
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
def test_retired_skill_cleanup_is_scoped_to_owned_links(tmp_path, target, host, uninstall, retired):
    entry_name = "owl-rail" if retired == "owl-rail" else f"rail-{retired}"
    entry = tmp_path / host / "skills" / entry_name
    entry.parent.mkdir(parents=True)
    command = ["bash", str(INSTALL), "--target", target]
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


def test_installed_entries_expose_plan_and_run_workflows(tmp_path):
    """Discovery only. Selecting a guide in a real conversation needs a host trial."""
    install(tmp_path, "--target", "codex")
    home = tmp_path / ".codex"
    assert not (home / "AGENTS.md").exists()
    for stage, ref in (
        ("plan", "references/handoff-artifacts.md"),
        ("run", "references/delegate.md"),
    ):
        skill_name = f"rail-{stage}"
        entry = home / "skills" / skill_name
        assert entry.is_symlink()
        assert ref in (entry / "SKILL.md").read_text()
        assert (entry / ref).read_text().strip()


def test_piped_installer_supports_local_checkout(tmp_path):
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

    install(home)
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


def test_independent_tools_do_not_require_dispatch_context():
    for name in ("fix-bug", "commit", "review"):
        guide = (ROOT / "skills" / name / "SKILL.md").read_text()
        for internal in (
            "kanban/",
            "BOARD.md",
            "owl-rail",
            "rail-plan",
            "rail-run",
            "任务卡",
            "看板",
            "原卡",
            "按卡",
            "卡号",
            "CARD_ID",
            "workflow/failure_limit",
        ):
            assert internal not in guide, (name, internal)


def _clone_plugin_tree(tmp_path):
    """Build a disposable copy of the plugin root for negative check_plugin tests."""
    dest = tmp_path / "plugin"
    dest.mkdir()
    for file_name in ("plugin.json", "hooks.json"):
        shutil.copy2(ROOT / file_name, dest / file_name)
    for folder in (".claude-plugin", "skills", "doc", "language-packs", "scripts"):
        shutil.copytree(ROOT / folder, dest / folder)
    linked_test = dest / "tests/cases/test_install_and_plugin.py"
    linked_test.parent.mkdir(parents=True)
    linked_test.write_text("# stub\n", encoding="utf-8")
    return dest


def test_plugin_validator_rejects_broken_links_doc_refs_and_invalid_names(tmp_path):
    plugin = _clone_plugin_tree(tmp_path)
    assert validate_plugin(plugin) == []

    # 1. Runtime SKILL.md linking into doc/skills/ must be rejected.
    plan_md = plugin / "skills/plan/SKILL.md"
    original_plan = plan_md.read_text(encoding="utf-8")
    plan_md.write_text(
        original_plan + "\nSee [zh](../../doc/skills/plan/guide-zh.md).\n", encoding="utf-8"
    )
    errors = validate_plugin(plugin)
    assert any("禁止链接到中文译本" in err for err in errors)
    plan_md.write_text(original_plan, encoding="utf-8")

    # 2. Broken relative ./ link in SKILL.md must be rejected.
    plan_md.write_text(original_plan + "\nSee [missing](./references/nope.md).\n", encoding="utf-8")
    assert any("相对路径链接不存在" in err for err in validate_plugin(plugin))
    plan_md.write_text(original_plan, encoding="utf-8")

    # 3. Naming a Chinese translation SKILL.md inside doc/skills/ must be rejected.
    bad_doc = plugin / "doc/skills/plan/SKILL.md"
    bad_doc.write_text("# forbidden name\n", encoding="utf-8")
    assert any("不能命名为 SKILL.md" in err for err in validate_plugin(plugin))
    bad_doc.unlink()

    # 4. Invalid uppercase skill name in frontmatter must be rejected.
    commit_md = plugin / "skills/commit/SKILL.md"
    original_commit = commit_md.read_text(encoding="utf-8")
    commit_md.write_text(original_commit.replace("name: rail-commit", "name: Rail_Commit", 1))
    assert any("非法" in err or "合法小写连字符" in err for err in validate_plugin(plugin))
    commit_md.write_text(original_commit, encoding="utf-8")

    # 5. Emptying a required workflow reference must be rejected.
    ref = plugin / "skills/run/references/milestone.md"
    ref.write_text("", encoding="utf-8")
    assert any("Missing workflow reference" in err for err in validate_plugin(plugin))
