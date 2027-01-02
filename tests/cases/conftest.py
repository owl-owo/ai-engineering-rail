"""按需提供临时项目和已批准的看板。"""

import pytest

from cases.env.helpers import create_kanban, create_repo


@pytest.fixture
def repo(tmp_path, monkeypatch):
    return create_repo(tmp_path, monkeypatch)


@pytest.fixture
def approved(repo):
    return create_kanban(repo)
