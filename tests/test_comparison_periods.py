from datetime import date

import pytest


def test_all_uses_earliest_shared_valid_date_and_recomputes_after_removal(client, provider):
    provider.data = {
        "000001": {date(2016, 1, 1): 1, date(2020, 2, 3): 2, date(2025, 1, 3): 3, date(2025, 1, 6): 4},
        "000002": {date(2016, 1, 1): 0, date(2017, 1, 1): 5, date(2020, 2, 3): 4,
                   date(2025, 1, 3): 3, date(2025, 1, 6): 2},
    }
    body = {"fund_codes": list(provider.data), "period": "all", "as_of": "2025-01-04"}
    latest = client.post("/api/analyses", json=body | {"as_of": None}).json()
    assert latest["dates"] == ["2020-02-03", "2025-01-03", "2025-01-06"]
    result = client.post("/api/analyses", json=body).json()
    assert result["dates"] == ["2020-02-03", "2025-01-03"]
    assert result["requested_start"] == result["effective_start"] == "2020-02-03"
    assert result["requested_end"] == "2025-01-04"
    assert [fund["nav_change_pct"] for fund in result["funds"]] == [50, -25]
    assert client.get("/api/analyses/" + result["id"]).json() == result
    single = client.post("/api/analyses/chat", json={
        "previous_id": result["id"], "message": "去掉第二只",
    }).json()["analysis"]
    assert single["effective_start"] == "2016-01-01"
    assert single["conditions"]["as_of"] == body["as_of"]
    assert single["funds"][0]["nav_change_pct"] == 200
    assert client.post("/api/analyses", json=body | {"as_of": "2020-02-03"}).status_code == 422


@pytest.mark.parametrize("period, message, start", [
    ("1m", "改成近1个月", "2024-02-29"),
    ("18m", "近18个月", "2022-09-30"),
    ("all", "改为成立以来", "2020-01-01"),
])
def test_custom_period_round_trip_and_chat_equivalence(client, provider, period, message, start):
    provider.data["000001"] = {
        date(2020, 1, 1): 2, date(2022, 9, 30): 3, date(2024, 2, 29): 4, date(2024, 3, 31): 5,
    }
    conditions = {"fund_codes": ["000001"], "as_of": "2024-03-31"}
    result = client.post("/api/analyses", json=conditions | {"period": period}).json()
    assert result["requested_start"] == result["effective_start"] == start
    reply = client.post("/api/analyses/chat", json={"conditions": conditions, "message": message}).json()
    for key in ("conditions", "dates", "funds", "warnings"):
        assert reply["analysis"][key] == result[key]
    assert client.get("/api/history").json()[0]["conditions"]["period"] == period
    assert client.get("/api/analyses/" + result["id"]).json() == result


def test_invalid_intervals_do_not_create_snapshots(client):
    for period in ("0m", "-1m", "1.5m", "custom", "2y", "999999m"):
        response = client.post("/api/analyses", json={"fund_codes": ["000001"], "period": period})
        assert response.status_code == 422
    for period in ("all", "18m"):
        assert client.post("/api/screenings", json={"period": period}).status_code == 422
    assert client.get("/api/history").json() == []
