"""Version and distribution invariants for the current release model."""

import json
import re

import tomllib

from cases.env.helpers import ROOT


def test_single_release_version_source():
    for name in ("plugin.json", ".claude-plugin/plugin.json"):
        assert "version" not in json.loads((ROOT / name).read_text())
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert project["project"]["version"] == "0.0.0.dev0"
    packages = tomllib.loads((ROOT / "uv.lock").read_text())["package"]
    versions = [p["version"] for p in packages if p["name"] == "owl-rail"]
    assert versions == ["0.0.0.dev0"]


def test_readmes_keep_installing_the_same_release_tag():
    for name in ("README.md", "README.en.md"):
        text = (ROOT / name).read_text()
        assert re.search(r'git clone --branch "\$tag" --depth 1', text)
        assert "tag=${url##*/}" in text
