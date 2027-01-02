"""为 CI 与发布保护测试提供隔离临时仓库与离线 GitHub 模拟夹具。"""

import pytest

from cases.env.helpers import create_repo
from ci.env.release_api import GitHub


@pytest.fixture
def repo(tmp_path, monkeypatch):
    return create_repo(tmp_path, monkeypatch)


@pytest.fixture
def github(repo):
    return GitHub(repo)
