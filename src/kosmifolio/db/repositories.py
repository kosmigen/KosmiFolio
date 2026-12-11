from datetime import date
from time import time

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from ..funds.metrics import FundSeries
from .models import AnalysisSnapshot, FundHistoryCache


class Repository:
    def __init__(self, engine: Engine):
        self.engine = engine

    def cached_history(self, code: str) -> tuple[FundSeries, float] | None:
        with Session(self.engine) as session:
            record = session.get(FundHistoryCache, code)
            if record is None:
                return None
            payload = record.payload
            return FundSeries(
                code=code,
                name=payload["name"],
                points={date.fromisoformat(day): nav for day, nav in payload["points"].items()},
                source=payload["source"],
                fetched_at=payload["fetched_at"],
            ), record.cached_at

    def cache_history(self, history: FundSeries) -> None:
        values = {
            "code": history.code,
            "cached_at": time(),
            "payload": {
                "name": history.name,
                "points": {day.isoformat(): nav for day, nav in history.points.items()},
                "source": history.source,
                "fetched_at": history.fetched_at,
            },
        }
        statement = insert(FundHistoryCache).values(**values).on_conflict_do_update(
            index_elements=[FundHistoryCache.code],
            set_={"cached_at": values["cached_at"], "payload": values["payload"]},
        )
        with Session(self.engine) as session:
            session.execute(statement)
            session.commit()

    def save_analysis(self, payload: dict) -> None:
        with Session(self.engine) as session:
            session.add(AnalysisSnapshot(id=payload["id"], created_at=payload["created_at"], payload=payload))
            session.commit()

    def get_analysis(self, analysis_id: str) -> dict | None:
        with Session(self.engine) as session:
            record = session.get(AnalysisSnapshot, analysis_id)
            return record.payload if record else None

    def recent_analyses(self, limit: int = 20) -> list[dict]:
        with Session(self.engine) as session:
            rows = session.scalars(
                select(AnalysisSnapshot).order_by(AnalysisSnapshot.created_at.desc()).limit(limit)
            )
            return [row.payload for row in rows]
