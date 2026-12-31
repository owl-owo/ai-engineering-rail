"""按需提供临时项目、已批准的看板和离线发布环境。"""

import pytest

from env.helpers import create_kanban, create_repo
from env.release_api import GitHub


@pytest.fixture
def repo(tmp_path, monkeypatch):
    return create_repo(tmp_path, monkeypatch)


@pytest.fixture
def approved(repo):
    return create_kanban(repo)


@pytest.fixture
def github(monkeypatch, tmp_path):
    return GitHub(monkeypatch, tmp_path)
