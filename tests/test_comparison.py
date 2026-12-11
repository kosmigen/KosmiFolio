from datetime import date

from fastapi.testclient import TestClient

from kosmifolio.config import Settings
from kosmifolio.db.models import Base
from kosmifolio.db.session import make_engine
from kosmifolio.funds.metrics import FundSeries, compare_series
from kosmifolio.funds.provider import FundDataUnavailable
from kosmifolio.main import create_app


class FixtureProvider:
    def __init__(self):
        self.calls = []

    def history(self, code: str) -> FundSeries:
        self.calls.append(code)
        if code == "999999":
            raise FundDataUnavailable("该基金暂无净值。")
        return FundSeries(code, code, {
            date(2026, 2, 2): 1.0,
            date(2026, 2, 3): 1.25,
            date(2026, 2, 4): 1.0,
        }, "测试固定数据", "2026-02-05T00:00:00+00:00")


def test_metrics_use_common_dates_and_peak_to_trough_drawdown():
    day_0, day_1, day_2, day_3 = (date(2026, 2, day) for day in (2, 3, 4, 5))
    first = FundSeries("000001", "A", {day_0: .9, day_1: 1, day_2: 1.25, day_3: 1}, "test", "2026-02-06")
    second = FundSeries("000002", "B", {day_1: 1, day_2: .8, day_3: 1.1}, "test", "2026-02-06")

    result = compare_series([first, second], "3m")

    assert result["dates"] == [day_1, day_2, day_3]
    assert result["funds"][0]["values"] == [0, 25, 0]
    assert result["funds"][0]["max_drawdown_pct"] == -20
    assert result["funds"][1]["nav_change_pct"] == 10
    assert result["warnings"]


def test_comparison_history_and_followup_use_the_same_calculation(tmp_path):
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'comparison.db'}")
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(engine)
    engine.dispose()
    provider = FixtureProvider()

    with TestClient(create_app(settings, provider)) as client:
        assert client.get("/api/examples/comparison").json()["id"] is None
        assert client.get("/api/analyses").json() == []

        first = client.post("/api/analyses", json={"fund_codes": ["005827", "110011"]})
        assert first.status_code == 201
        snapshot = first.json()
        assert snapshot["funds"][0]["max_drawdown_pct"] == -20
        assert client.get("/api/analyses/" + snapshot["id"]).json() == snapshot

        response = client.post("/api/analyses/chat", json={
            "previous_id": snapshot["id"], "message": "改成近三年，删掉第二只",
        })
        assert response.status_code == 200
        second = response.json()["analysis"]
        assert second["parent_id"] == snapshot["id"]
        assert second["conditions"]["fund_codes"] == ["005827"]
        assert second["conditions"]["period"] == "3y"
        assert second["funds"][0]["max_drawdown_pct"] == -20
        assert provider.calls == ["005827", "110011"]
        assert [item["id"] for item in client.get("/api/analyses").json()] == [second["id"], snapshot["id"]]

        bad = client.post("/api/analyses/chat", json={"previous_id": second["id"], "message": "删掉第一只"})
        assert bad.status_code == 422
        invalid = client.post("/api/analyses", json={"fund_codes": ["005827", "005827"]})
        assert invalid.status_code == 422
        no_data = client.post("/api/analyses", json={"fund_codes": ["999999"]})
        assert no_data.status_code == 502
        assert len(client.get("/api/analyses").json()) == 2
