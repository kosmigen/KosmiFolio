from fastapi.testclient import TestClient

from kosmifolio.main import create_app


def test_watchlist_survives_restart_with_unavailable_fund(client, settings, provider):
    assert client.post("/api/watchlist", json={"code": "12345"}).status_code == 422
    added = client.post("/api/watchlist", json={"code": "000001", "note": " 留意回撤 "})
    assert added.status_code == 201
    fund = added.json()
    assert fund["name"] == "样本000001" and fund["note"] == "留意回撤"
    assert fund["latest_available_date"] == "2026-02-05"
    assert client.post("/api/watchlist", json={"code": "000001"}).status_code == 409
    unavailable = client.post("/api/watchlist", json={"code": "999999"}).json()
    assert unavailable["status"] == "unavailable" and unavailable["error"]
    demo = client.post("/api/watchlist", json={"code": "990901"}).json()
    assert demo["mode"] == "demo"
    with TestClient(create_app(settings, provider)) as restarted:
        assert restarted.get("/api/watchlist").json() == [demo, unavailable, fund]
        assert restarted.delete("/api/watchlist/999999").status_code == 200
        assert restarted.delete("/api/watchlist/999999").status_code == 404
    assert client.get("/api/watchlist").json() == [demo, fund]
    assert provider.calls == ["000001", "999999"]
    for code in ["000001", "990901"]:
        direct = client.post("/api/analyses", json={
            "fund_codes": [code], "mode": "demo" if code == "990901" else "live",
        }).json()
        item = next(row for row in client.get("/api/watchlist").json() if row["code"] == code)
        comparison = client.post("/api/analyses", json={"fund_codes": [item["code"]], "mode": item["mode"]}).json()
        assert comparison["dates"] == direct["dates"]
        assert comparison["funds"] == direct["funds"]
