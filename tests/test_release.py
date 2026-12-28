"""Keep the release manifest, installable plugins and project metadata in sync."""

import json
import re

import pytest
import tomllib

from conftest import ROOT


def release_version():
    version = json.loads((ROOT / ".release-please-manifest.json").read_text())["."]
    assert re.fullmatch(r"\d+\.\d+\.\d+", version)
    return version


@pytest.mark.parametrize("path", ["plugin.json", ".claude-plugin/plugin.json"])
def test_plugin_version(path):
    assert json.loads((ROOT / path).read_text())["version"] == release_version()


def test_python_version():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert project["version"] == release_version()


def test_locked_project_version():
    packages = tomllib.loads((ROOT / "uv.lock").read_text())["package"]
    versions = [p["version"] for p in packages if p["name"] == "ai-engineering-rail"]
    assert versions == [release_version()]


@pytest.mark.parametrize("path", ["README.md", "README.en.md"])
def test_readme_install_tag(path):
    readme = (ROOT / path).read_text()
    version = release_version()
    assert f"# ai-engineering-rail {version} <!-- x-release-please-version -->" in readme
    assert f"tag=v{version}  # x-release-please-version" in readme
    assert '[ "$tag" = v0.1.0 ] && tag=v0.1' in readme
    assert 'git clone --branch "$tag" --depth 1' in readme
