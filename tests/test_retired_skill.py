"""Retiring a managed skill must not remove another installation's entry."""

import os
import subprocess

import pytest

from conftest import ROOT


@pytest.mark.parametrize("target,host", [("codex", ".codex"), ("claude-code", ".claude")])
@pytest.mark.parametrize("uninstall", [False, True])
def test_retired_skill_cleanup_is_scoped(tmp_path, target, host, uninstall):
    entry = tmp_path / host / "skills/rail-explore"
    entry.parent.mkdir(parents=True)
    command = ["bash", str(ROOT / "scripts/install.sh"), "--target", target]
    if uninstall:
        command.append("--uninstall")

    def sync():
        subprocess.run(command, cwd=tmp_path, env={**os.environ, "HOME": str(tmp_path)}, check=True)

    entry.symlink_to(ROOT / "skills/explore")
    sync()
    assert not os.path.lexists(entry)

    foreign = tmp_path / "another-checkout/skills/explore"
    entry.symlink_to(foreign)
    sync()
    assert entry.is_symlink() and entry.readlink() == foreign

    entry.unlink()
    entry.write_text("personal")
    sync()
    assert entry.read_text() == "personal"
