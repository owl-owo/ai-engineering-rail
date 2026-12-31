"""Verify mixed-language review against staged and unstaged changes."""

import subprocess

from scripts.tools import cli as rail_cli


def test_mixed_review(repo):
    for marker in ("package.json", "tsconfig.json", "pyproject.toml"):
        (repo / marker).touch()
    (repo / "work.ts").write_text("export const count = 0\n")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "base"], cwd=repo, check=True)
    (repo / "api.py").write_text("limit = 4\n")
    subprocess.run(["git", "add", "api.py"], cwd=repo, check=True)
    (repo / "work.ts").write_text("export const count = 1\n")
    packs = rail_cli.resolve_target_packs(repo, rail_cli.discover_language_packs())
    for staged in [True, False]:
        scope = rail_cli.collect_changes(repo, staged=staged)
        report = rail_cli.build_review_bundle(repo, packs, scope)
        assert "### py" in report and "limit = 4" in report
        assert ("### ts" in report) == (not staged)
        assert ("count = 1" in report) == (not staged)
