from datetime import UTC, datetime
from time import time

from ..analyses.schemas import DataMode
from ..db.models import WatchlistFund
from ..db.repositories import Repository
from ..funds.provider import DEMO_CODES, FundDataUnavailable, demo_history
from ..funds.service import CACHE_SECONDS, FundService
from .schemas import WatchlistInput, WatchlistItem


def data_mode(code: str) -> DataMode:
    return "demo" if code in DEMO_CODES else "live"


class WatchlistService:
    def __init__(self, repository: Repository, funds: FundService):
        self.repository = repository
        self.funds = funds

    def add(self, request: WatchlistInput) -> WatchlistItem | None:
        code = request.code
        error = None
        try:
            name = self.funds.series(code, data_mode(code)).name
        except FundDataUnavailable as exc:
            name = code
            error = str(exc)
        fund = WatchlistFund(code=code, name=name, note=request.note,
                             added_at=datetime.now(UTC).isoformat(), error=error)
        if not self.repository.add_fund(fund):
            return None
        return self.describe(fund)

    def describe(self, fund: WatchlistFund) -> WatchlistItem:
        # Listing is read-only. A missing or expired cache never delays the other rows.
        mode = data_mode(fund.code)
        common = dict(code=fund.code, mode=mode, added_at=fund.added_at, note=fund.note)
        expired = False
        if mode == "demo":
            series = demo_history(fund.code)
        else:
            cached = self.repository.cached_history(fund.code)
            if not cached:
                return WatchlistItem(**common, name=fund.name, status="unavailable",
                                     error=fund.error or "暂无净值，运行筛选或对比时会重试。")
            series, cached_at = cached
            expired = time() - cached_at >= CACHE_SECONDS
        return WatchlistItem(
            **common, name=series.name, status="expired" if expired else "available",
            latest_available_date=max(series.points), fetched_at=series.fetched_at, source=series.source,
        )

    def list(self) -> list[WatchlistItem]:
        return [self.describe(fund) for fund in self.repository.watchlist()]

    def remove(self, code: str) -> bool:
        return self.repository.remove_fund(code)
