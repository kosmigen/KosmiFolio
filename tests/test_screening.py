from datetime import date, timedelta
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session

from kosmifolio.agent.screening import ScreeningEdit
from kosmifolio.config import Settings
from kosmifolio.db.models import FundHistoryCache
from kosmifolio.main import create_app


START, LOW, END = date(2025, 2, 5), date(2025, 7, 1), date(2026, 2, 5)
CONDITIONS = {"as_of": END.isoformat(), "period": "1y", "max_drawdown_limit_pct": 15}


def add(client, *codes):
    for code in codes:
        assert client.post("/api/watchlist", json={"code": code}).status_code == 201


def run(client, **overrides):
    response = client.post("/api/screenings", json=CONDITIONS | overrides)
    assert response.status_code == 201, response.text
    return response.json()


def test_independent_dates_threshold_and_stable_order(client, provider):
    provider.data = {
        "000004": {START: 1, LOW: .85, END: 1.1},
        "000003": {START: 1, LOW: .849999, END: 1.5},
        "000001": {START: 1, END: 1.1},
        "000002": {LOW: 1, END: 3},
    }
    add(client, "000004")
    single = run(client)["funds"][0]
    assert single["status"] == "selected" and single["max_drawdown_pct"] == -15
    add(client, "000003", "000001", "000002", "999999")
    results = run(client)["funds"]
    assert [fund["fund_code"] for fund in results] == ["000001", "000004", "000003", "000002", "999999"]
    assert results[1] == single | {"rank": 2}
    assert results[2]["status"] == "rejected" and results[2]["max_drawdown_pct"] == -15.0001
    assert "15.0001%" in results[2]["reasons"][0]
    assert all(f["status"] == "insufficient" and f["rank"] is None for f in results[3:])
    assert run(client)["funds"] == results
    limited = run(client, top_n=1)["funds"]
    assert [f["fund_code"] for f in limited if f["status"] == "selected"] == ["000001"]
    assert any("超出" in reason for f in limited for reason in f["reasons"])
    assert all(f["status"] != "selected" for f in run(client, min_nav_change_pct=11)["funds"])


@pytest.mark.parametrize("gap, status", [(7, "selected"), (8, "insufficient")])
@pytest.mark.parametrize("edge", ["start", "end"])
def test_coverage_boundaries(client, provider, gap, status, edge):
    offset = timedelta(days=gap)
    start = START + offset if edge == "start" else START
    end = END - offset if edge == "end" else END
    provider.data["000001"] = {start: 1, LOW: 0, end: 1.2, END + timedelta(days=1): .3}
    add(client, "000001")
    fund = run(client)["funds"][0]
    assert fund["status"] == status
    assert fund["dates"] == [start.isoformat(), end.isoformat()]
    assert fund["latest_available_date"] == "2026-02-06"


def test_chat_screen_compare_history_and_changed_cache(client, provider, repository, settings):
    provider.data = {
        "000001": {START: 1, LOW: .85, END: 1.2},
        "000002": {START: 1, END: 1.1},
    }
    add(client, "000001", "000002", "990901")
    form = run(client, top_n=5)
    assert len(form["funds"]) == 2
    assert run(client, sort_by="max_drawdown_pct")["funds"][0]["fund_code"] == "000002"
    ambiguous = client.post("/api/screenings/chat", json={"message": "回撤小一点", "previous_id": form["id"]})
    assert ambiguous.json()["screening"] is None and "上限" in ambiguous.json()["message"]
    assert len(client.get("/api/history").json()) == 2
    reply = client.post("/api/screenings/chat", json={
        "conditions": {"as_of": END.isoformat(), "period": "3m"},
        "message": "在我的自选基金里，找出近一年最大回撤幅度不超过 15% 的基金，按区间单位净值变化从高到低取前 5 只",
    }).json()["screening"]
    assert reply["conditions"] == form["conditions"] and reply["funds"] == form["funds"]
    next_result = client.post("/api/screenings/chat", json={
        "previous_id": reply["id"], "message": "区间变化不低于 15%，按最大回撤幅度从小到大排序",
    }).json()["screening"]
    assert next_result["parent_id"] == reply["id"]
    assert next_result["funds"][1]["status"] == "rejected"
    endpoint = "/api/screenings/" + next_result["id"]
    assert client.post(endpoint + "/compare", json={"fund_codes": ["990901"]}).status_code == 422
    comparison = client.post(endpoint + "/compare", json={"fund_codes": ["000001", "000002"]}).json()
    assert comparison["source_screening_id"] == comparison["parent_id"] == next_result["id"]
    assert comparison["conditions"]["as_of"] == END.isoformat()
    assert comparison["funds"][0]["max_drawdown_pct"] == 0
    assert next_result["funds"][0]["max_drawdown_pct"] == -15
    followup = client.post("/api/analyses/chat", json={
        "previous_id": comparison["id"], "message": "删掉第二只",
    }).json()["analysis"]
    assert followup["source_screening_id"] == next_result["id"]
    assert followup["parent_id"] == comparison["id"]
    history = client.get("/api/history").json()
    assert [item["kind"] for item in history[:3]] == ["comparison", "comparison", "screening"]
    assert history[2]["selected_count"] == 1 and history[2]["candidate_count"] == 2

    client.delete("/api/watchlist/000001")
    provider.data["000002"] = {START: 1, END: .3}
    with Session(repository.engine) as session:
        session.execute(delete(FundHistoryCache))
        session.commit()
    assert run(client)["funds"][0]["max_drawdown_pct"] == -70
    with TestClient(create_app(settings, provider)) as restarted:
        assert restarted.get(endpoint).json() == next_result
        assert restarted.get("/api/analyses/" + comparison["id"]).json() == comparison


def test_demo_and_input_errors(client, provider):
    assert client.post("/api/screenings", json={}).status_code == 422
    add(client, "990901", "990902")
    for bad in ({"max_drawdown_limit_pct": -1}, {"top_n": 0}, {"sort_by": "code"}, {"top_n": 1.5}):
        assert client.post("/api/screenings", json={"mode": "demo", **bad}).status_code == 422
    result = run(client, mode="demo", as_of=None)
    assert result["requested_end"] == "2026-11-30"
    assert len(result["funds"]) == 2 and provider.calls == []
    assert client.get("/api/screenings/missing").status_code == 404


def test_screening_model_fallback_and_form_availability(settings, provider, repository):
    configured = Settings(settings.database_url, "test", "test-model")
    model = Mock()
    with patch("langchain_openai.ChatOpenAI") as chat:
        chat.return_value.with_structured_output.return_value = model
        app = create_app(configured, provider)
    with TestClient(app) as client:
        add(client, "990901")

        def ask(text):
            return client.post("/api/screenings/chat", json={"conditions": {"mode": "demo"}, "message": text})

        assert ask("近半年，取前2只").json()["screening"]["conditions"]["period"] == "6m"
        assert ask("回撤小一点").json()["screening"] is None
        model.invoke.assert_not_called()
        model.invoke.return_value = ScreeningEdit(period="1y", as_of=None, max_drawdown_limit_pct=15,
            min_nav_change_pct=None, sort_by=None, top_n=None, clarification=None)
        interpreted = ask("把最大跌幅限制在百分之十五以内").json()["screening"]
        model.invoke.side_effect = RuntimeError()
        assert ask("按我喜欢的方式筛一下").status_code == 502
        assert run(client, mode="demo", as_of=None)["funds"] == interpreted["funds"]


def test_clarification_waits_for_a_threshold_before_saving(client, provider):
    add(client, "990901")
    question = client.post("/api/screenings/chat", json={
        "conditions": {"mode": "demo"}, "message": "近三年，回撤小一点，取前 2 只",
    }).json()
    assert question["pending_threshold"] == "max_drawdown_limit_pct"
    assert question["screening"] is None and not client.get("/api/history").json()
    response = client.post("/api/screenings/chat", json={
        "conditions": question["pending_conditions"], "pending_threshold": question["pending_threshold"],
        "message": "15%",
    }).json()
    assert response["pending_threshold"] is None
    assert response["screening"]["conditions"]["max_drawdown_limit_pct"] == 15
    assert response["screening"]["conditions"]["period"] == "3y"
    assert response["screening"]["conditions"]["top_n"] == 2
    assert len(client.get("/api/history").json()) == 1
    assert not provider.calls


def test_missing_observations_and_precise_change_reasons(client, provider):
    provider.data = {
        "000001": {END: 2},
        "000002": {START: 1, END: 2.000001},
    }
    add(client, "000001", "000002")
    result = run(client, min_nav_change_pct=100.0002)["funds"]
    assert result[1]["status"] == "insufficient" and result[1]["nav_change_pct"] is None
    assert result[0]["status"] == "rejected"
    assert "100.0001% < 100.0002%" in result[0]["reasons"][1]


def test_history_shares_twenty_slots_but_old_links_still_work(client):
    add(client, "990901")
    older = run(client, mode="demo", as_of=None)
    newest = []
    for _ in range(10):
        newest.append(client.post("/api/analyses", json={"fund_codes": ["990901"], "mode": "demo"}).json()["id"])
        newest.append(run(client, mode="demo", as_of=None)["id"])
    assert [row["id"] for row in client.get("/api/history").json()] == newest[::-1]
    assert len(client.get("/api/analyses").json()) == 10
    assert client.get("/api/screenings/" + older["id"]).json() == older
