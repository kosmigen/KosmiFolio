from datetime import date

import pytest
from fastapi.testclient import TestClient

from kosmifolio.config import Settings
from kosmifolio.db.models import Base
from kosmifolio.db.repositories import Repository
from kosmifolio.db.session import make_engine
from kosmifolio.funds.metrics import FundSeries
from kosmifolio.funds.provider import FundDataUnavailable
from kosmifolio.main import create_app


class FixedProvider:
    def __init__(self):
        self.calls = []
        self.data = {
            "000001": {date(2026, 2, day): nav for day, nav in [(2, 1), (3, .5), (4, 1.25), (5, 1)]},
            "000002": {date(2026, 2, day): nav for day, nav in [(2, 1), (4, 1.25)]},
        }

    def history(self, code):
        self.calls.append(code)
        if code not in self.data:
            raise FundDataUnavailable(f"基金 {code} 暂无净值。")
        return FundSeries(code, "样本" + code, self.data[code], "固定数据", "2026-02-06T00:00:00Z")


@pytest.fixture
def provider():
    return FixedProvider()


@pytest.fixture
def settings(tmp_path):
    return Settings(database_url=f"sqlite:///{tmp_path / 'test.db'}")


@pytest.fixture
def repository(settings):
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(engine)
    yield Repository(engine)
    engine.dispose()


@pytest.fixture
def client(settings, provider, repository):
    with TestClient(create_app(settings, provider)) as client:
        yield client
