from datetime import date

import pytest

from kosmifolio.agent.rules import parse_followup


@pytest.fixture
def codes(provider):
    codes = [str(310001 + i) for i in range(20)]
    provider.data = {
        code: {date(2025, 2, 5): 1, date(2025, 7, 1): .9, date(2026, 2, 5): 1 + i / 100}
        for i, code in enumerate(codes)
    }
    return codes


def test_many_funds_form_history_and_followup(client, codes):
    conditions = {"fund_codes": codes, "as_of": "2026-02-05"}
    response = client.post("/api/analyses", json=conditions)
    assert response.status_code == 201
    original = response.json()
    assert [fund["fund_code"] for fund in original["funds"]] == codes
    assert original["funds"][-1]["values"] == [0, -10, 19]
    assert client.get("/api/history").json()[0]["conditions"]["fund_codes"] == codes

    reply = client.post("/api/analyses/chat", json={
        "previous_id": original["id"], "message": "移除第十二只，删掉第19只",
    }).json()["analysis"]
    assert reply["parent_id"] == original["id"]
    assert reply["conditions"]["as_of"] == conditions["as_of"]
    assert reply["funds"] == [fund for i, fund in enumerate(original["funds"], 1) if i not in (12, 19)]
    assert client.get("/api/analyses/" + original["id"]).json() == original

    for invalid in ([], codes + codes[:1], codes + ["990901"]):
        assert client.post("/api/analyses", json={"fund_codes": invalid}).status_code == 422
    for message in ("移除第二十一只", "删掉第0只"):
        assert client.post("/api/analyses/chat", json={"conditions": conditions, "message": message}).status_code == 422


def test_screening_can_compare_many_candidates_in_selection_order(client, codes):
    chosen = codes[::2]
    for code in chosen:
        assert client.post("/api/watchlist", json={"code": code}).status_code == 201
    screening = client.post("/api/screenings", json={"as_of": "2026-02-05"}).json()
    url = f"/api/screenings/{screening['id']}/compare"
    comparison = client.post(url, json={"fund_codes": chosen})
    assert comparison.status_code == 201
    result = comparison.json()
    assert result["source_screening_id"] == screening["id"]
    assert result["conditions"]["fund_codes"] == chosen
    assert result["funds"] == client.post("/api/analyses", json={
        "fund_codes": chosen, "as_of": "2026-02-05",
    }).json()["funds"]
    for invalid in ([], chosen * 2, chosen + [codes[-1]]):
        assert client.post(url, json={"fund_codes": invalid}).status_code == 422


def test_followup_ordinals():
    edit = parse_followup("删掉第六只，移除第十只，去掉第二十只，删除第九十九只，删除第105只")
    assert edit.remove_positions == (6, 10, 20, 99, 105)
