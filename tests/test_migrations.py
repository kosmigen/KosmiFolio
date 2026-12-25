import json
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect

from kosmifolio.db.repositories import Repository
from kosmifolio.db.session import make_engine
from kosmifolio.main import create_app


def test_upgrade_with_unversioned_history_and_restart(settings, provider, monkeypatch):
    monkeypatch.setenv("KOSMIFOLIO_DATABASE_URL", settings.database_url)
    config = Config(str(Path(__file__).parents[1] / "alembic.ini"))
    command.upgrade(config, "0001")
    engine = make_engine(settings.database_url)
    old = json.loads((Path(__file__).parent / "fixtures/analysis_unversioned.json").read_text())
    Repository(engine).save_analysis(old)
    command.upgrade(config, "head")
    command.check(config)
    assert {"watchlist_funds", "screening_snapshots"} <= set(inspect(engine).get_table_names())
    assert Repository(engine).get_analysis(old["id"]) == old
    engine.dispose()

    with TestClient(create_app(settings, provider)) as client:
        assert client.post("/api/watchlist", json={"code": "990901"}).status_code == 201
        screen = client.post("/api/screenings", json={"mode": "demo"}).json()
        assert client.get("/api/analyses/" + old["id"]).json()["schema_version"] == 1
    with TestClient(create_app(settings, provider)) as restarted:
        assert restarted.get("/api/screenings/" + screen["id"]).json() == screen
        assert restarted.get("/api/watchlist").json()[0]["code"] == "990901"
        assert [item["id"] for item in restarted.get("/api/history").json()] == [screen["id"], old["id"]]
    assert not provider.calls
