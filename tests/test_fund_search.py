import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from kosmifolio.funds import catalog
from kosmifolio.funds.service import FundService
from kosmifolio.main import create_app


def test_search_matches_name_code_and_initials_without_sending_query(client, provider, monkeypatch):
    rows = [
        ["000021", "YXZS", "优选指数", "指数型"],
        ["000022", "YXZSA", "优选指数A", "指数型"],
        ["000023", "YXYX", "优选优选", "混合型"],
        ["990901", "YX", "优选", ""],
        ["00123", "YX", "优选", ""],
        None,
    ]
    get = Mock()
    get.return_value.content = ("\ufeffvar r = " + json.dumps(rows) + ";").encode()
    monkeypatch.setattr(catalog.FundSession, "get", get)

    def search(query):
        response = client.get("/api/funds/search", params={"q": query})
        assert response.status_code == 200
        return [item["code"] for item in response.json()]

    assert search("优选 指数") == ["000021", "000022"]
    assert search("yxzS") == ["000021", "000022"]
    assert search("00002") == ["000021", "000022", "000023"]
    assert search("000021") == ["000021"]
    assert search("990901") == []
    assert search("未知") == []
    get.assert_called_once_with(catalog.CATALOG_URL)
    assert not provider.calls
    assert client.get("/api/history").json() == []
    assert client.get("/api/watchlist").json() == []


def test_directory_refresh_cooldown_and_fallback(client, monkeypatch):
    clock = Mock(return_value=100)
    load = Mock(side_effect=[OSError(), {"000101": ("指数A", "zsa")}, ValueError()])
    monkeypatch.setattr(catalog, "monotonic", clock)
    monkeypatch.setattr(catalog, "load_directory", load)
    path = "/api/funds/search?q=zs"
    assert client.get(path).status_code == 502
    assert client.get(path).status_code == 502
    assert load.call_count == 1
    clock.return_value += 61
    assert client.get(path).json() == [{"code": "000101", "name": "指数A"}]
    clock.return_value += 86401
    assert client.get(path).json() == [{"code": "000101", "name": "指数A"}]
    assert load.call_count == 3


def test_directory_can_supply_missing_names_without_changing_prices_or_refreshing_cache(repository, provider, monkeypatch):
    monkeypatch.setattr(catalog, "load_directory", lambda: {"000001": ("样本 A", "yba")})
    code_only = replace(provider.history("000001"), name="000001")
    provider.history = Mock(return_value=code_only)
    service = FundService(repository, provider, catalog.FundCatalog())
    assert service.get_history("000001") == replace(code_only, name="样本 A")
    assert repository.cached_history("000001")[0].name == "样本 A"
    repository.cache_history(code_only)
    previous = repository.cached_history("000001")
    assert service.get_history("000001").name == "样本 A"
    assert repository.cached_history("000001") == previous
    provider.history.assert_called_once()


def test_missing_directory_does_not_block_available_prices(repository, provider, monkeypatch):
    monkeypatch.setattr(catalog, "load_directory", Mock(side_effect=OSError()))
    code_only = replace(provider.history("000001"), name="000001")
    provider.history = Mock(return_value=code_only)
    service = FundService(repository, provider, catalog.FundCatalog())
    assert service.get_history("000001") == code_only


@pytest.mark.parametrize("content", [b"var r = [];", b"var r = [];alert(1);", b"<html></html>"])
def test_directory_rejects_invalid_responses(monkeypatch, content):
    get = Mock()
    get.return_value.content = content
    monkeypatch.setattr(catalog.FundSession, "get", get)
    with pytest.raises(ValueError):
        catalog.load_directory()


def test_recent_funds_preserve_order_exclude_demo_and_do_not_fetch(client, provider):
    assert client.get("/api/funds/recent").json() == []
    for codes, mode in [(["000001"], "live"), (["000002", "000001"], "live"), (["990903"], "demo")]:
        assert client.post("/api/analyses", json={"fund_codes": codes, "mode": mode}).status_code == 201
    provider.calls.clear()
    assert client.get("/api/funds/recent").json() == [
        {"code": "000002", "name": "样本000002"}, {"code": "000001", "name": "样本000001"},
    ]
    assert not provider.calls


def test_recent_can_display_directory_names_without_rewriting_old_results(settings, repository, monkeypatch):
    snapshot = json.loads((Path(__file__).parent / "fixtures/analysis_unversioned.json").read_text())
    repository.save_analysis(snapshot)
    monkeypatch.setattr(catalog, "load_directory", lambda: {"000001": ("样本 A", "yba")})
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/funds/recent").json()[0] == {"code": "000001", "name": "样本 A"}
    assert repository.get_analysis(snapshot["id"]) == snapshot


@pytest.mark.parametrize("message, period", [
    ("对比已选基金", "6m"), ("帮我对比近三年", "3y"), ("改成近三年", "3y"),
])
def test_agent_starts_from_selection_without_intermediate_snapshot(client, message, period):
    response = client.post("/api/analyses/chat", json={
        "message": message,
        "conditions": {"fund_codes": ["000002", "000001"], "period": "6m", "as_of": "2026-02-05"},
    })
    assert response.status_code == 200
    snapshot = response.json()["analysis"]
    assert snapshot["parent_id"] is None
    assert snapshot["conditions"] == {
        "mode": "live", "fund_codes": ["000002", "000001"], "period": period, "as_of": "2026-02-05",
    }
    assert [item["id"] for item in client.get("/api/history").json()] == [snapshot["id"]]
