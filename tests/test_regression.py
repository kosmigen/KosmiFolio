import json
from datetime import date
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient

from kosmifolio.agent.graph import ModelEdit
from kosmifolio.analyses.schemas import AnalysisResult
from kosmifolio.config import Settings
from kosmifolio.funds.metrics import compare_series
from kosmifolio.main import create_app


def test_unversioned_snapshot(client, repository, provider):
    payload = json.loads((Path(__file__).parent / "fixtures/analysis_unversioned.json").read_text())
    assert "schema_version" not in payload
    snapshot = AnalysisResult.model_validate(payload)
    assert snapshot.schema_version == 1
    assert snapshot.conditions.as_of == date(2026, 2, 5)
    assert snapshot.funds[0].values == [0, 25, 0]
    assert snapshot.funds[0].max_drawdown_pct == -20
    assert snapshot.funds[1].nav_change_pct == 10
    repository.save_analysis(payload)
    assert client.get("/api/analyses/" + payload["id"]).json() == snapshot.model_dump(mode="json")
    assert client.get("/api/analyses").json()[0]["id"] == payload["id"]
    assert provider.calls == []


def test_missing_low_changes_drawdown(provider):
    a, b = (provider.history(code) for code in provider.data)
    single = compare_series([a], "3m")
    b.points[date(2026, 2, 5)] = 1
    together = compare_series([a, b], "3m")
    assert single["funds"][0]["max_drawdown_pct"] == -50
    assert together["funds"][0]["max_drawdown_pct"] == -20
    assert date(2026, 2, 3) not in together["dates"]


@pytest.mark.parametrize("cutoff, expected", [("2026-02-04", "2026-02-04"), (None, "2026-02-05")])
def test_followup_cutoff_and_form_equivalence(client, cutoff, expected):
    first = client.post("/api/analyses", json={"fund_codes": ["000001", "000002"], "as_of": cutoff}).json()
    assert first["schema_version"] == 1
    assert first["effective_end"] == "2026-02-04"
    followup = client.post("/api/analyses/chat", json={
        "previous_id": first["id"], "message": "改成近三年，删掉第二只",
    }).json()["analysis"]
    assert followup["conditions"]["as_of"] == cutoff
    assert followup["effective_end"] == followup["requested_end"] == expected
    form = client.post("/api/analyses", json={
        "fund_codes": ["000001"], "period": "3y", "as_of": cutoff,
    }).json()
    for key in ("id", "parent_id", "created_at"):
        form.pop(key)
        followup.pop(key)
    assert form == followup


def test_cache_hit_fallback_and_failure(client, provider, monkeypatch):
    request = {"fund_codes": ["000001"]}
    first = client.post("/api/analyses", json=request).json()
    provider.data.clear()
    assert client.post("/api/analyses", json=request).json()["funds"] == first["funds"]
    assert provider.calls == ["000001"]
    monkeypatch.setattr("kosmifolio.funds.service.time", lambda: 10**11)
    fallback = client.post("/api/analyses", json=request).json()
    assert provider.calls == ["000001", "000001"]
    assert fallback["funds"][0]["values"] == first["funds"][0]["values"]
    assert any("缓存" in warning for warning in fallback["warnings"])
    assert client.post("/api/analyses", json={"fund_codes": ["999999"]}).status_code == 502
    assert client.get("/api/analyses/" + first["id"]).json() == first


def test_model_branches(settings, repository, provider):
    configured = Settings(settings.database_url, "test", "test-model")
    model = Mock()
    with patch("langchain_openai.ChatOpenAI") as chat:
        chat.return_value.with_structured_output.return_value = model
        app = create_app(configured, provider)
    with TestClient(app) as client:
        conditions = {"fund_codes": ["000001", "000002"]}

        def ask(message):
            return client.post("/api/analyses/chat", json={"message": message, "conditions": conditions})

        assert ask("改成近三年").status_code == 200
        model.invoke.assert_not_called()
        model.invoke.return_value = ModelEdit(period="6m", remove_positions=[1])
        result = ask("我只想看后者这半年的表现").json()["analysis"]
        assert result["conditions"]["fund_codes"] == ["000002"]
        assert result["conditions"]["period"] == "6m"
        model.invoke.side_effect = RuntimeError("unavailable")
        assert ask("再帮我换个时间看").status_code == 502
        assert len(client.get("/api/analyses").json()) == 2


def test_data_provenance_and_mixed_codes(client, provider, monkeypatch):
    for mode in ("live", "demo"):
        response = client.post("/api/analyses", json={"fund_codes": ["990901", "000001"], "mode": mode})
        assert response.status_code == 422
        assert "不能混用" in response.text
    assert provider.calls == []
    client.post("/api/analyses", json={"fund_codes": ["000001"]})
    monkeypatch.setattr("kosmifolio.funds.service.time", lambda: 10**11)
    del provider.data["000001"]
    result = client.post("/api/analyses", json={"fund_codes": ["000001", "000002"]}).json()
    a, b = result["funds"]
    assert a["excluded_dates_count"] == 1  # 2 月 5 日在申请区间外
    assert b["excluded_dates_count"] == 0
    assert a["stale"] and not b["stale"]
    assert "000001" in result["warnings"][-1] and "000002" not in result["warnings"][-1]


def test_optional_name_cached_with_history(repository):
    from kosmifolio.funds.provider import EFinanceProvider
    from kosmifolio.funds.service import FundService

    with patch("kosmifolio.funds.provider.fund_api") as api:
        upstream = api.return_value
        upstream.get_quote_history.return_value = {"日期": ["2026-02-02"], "单位净值": [1.2]}
        upstream.get_base_info.return_value = {"基金简称": "样本 A"}
        funds = FundService(repository, EFinanceProvider())
        assert funds.get_history("000001").name == "样本 A"
        assert funds.get_history("000001").name == "样本 A"
        upstream.get_base_info.assert_called_once_with("000001")
        upstream.get_base_info.side_effect = RuntimeError()
        assert funds.get_history("000002").name == "000002"


def test_historical_codes_are_read_without_new_submission_rules(client, repository, provider):
    payload = json.loads((Path(__file__).parent / "fixtures/analysis_unversioned.json").read_text())
    # Before validation of reserved demo codes, a provider could accept them as live.
    payload["conditions"]["fund_codes"][0] = "990901"
    payload["funds"][0].update(fund_code="990901", fund_name="990901")
    repository.save_analysis(payload)
    assert client.get("/api/history").json()[0]["conditions"] == payload["conditions"]
    assert client.get("/api/analyses/" + payload["id"]).json()["funds"][0]["fund_code"] == "990901"
    assert client.post("/api/analyses", json=payload["conditions"]).status_code == 422
    assert client.post("/api/analyses/chat", json={"previous_id": payload["id"], "message": "改成近三年"}).status_code == 422
    assert not provider.calls
