from dataclasses import replace
from time import time

from ..analyses.schemas import AnalysisConditions, DataMode
from ..db.repositories import Repository
from .catalog import FundCatalog
from .metrics import FundSeries, compare_series
from .provider import FundDataUnavailable, FundProvider, demo_history


CACHE_SECONDS = 6 * 60 * 60


class FundService:
    def __init__(self, repository: Repository, provider: FundProvider, catalog: FundCatalog | None = None):
        self.repository = repository
        self.provider = provider
        self.catalog = catalog

    def _with_name(self, series: FundSeries) -> FundSeries:
        if self.catalog and series.name == series.code:
            return replace(series, name=self.catalog.name(series.code))
        return series

    def get_history(self, code: str) -> FundSeries:
        cached = self.repository.cached_history(code)
        if cached and time() - cached[1] < CACHE_SECONDS:
            return self._with_name(cached[0])
        try:
            history = self.provider.history(code)
        except FundDataUnavailable:
            if cached:
                return self._with_name(replace(cached[0], stale=True))
            raise
        if cached and history.name == code:
            history = replace(history, name=cached[0].name)
        history = self._with_name(history)
        self.repository.cache_history(history)
        return history

    def series(self, code: str, mode: DataMode) -> FundSeries:
        return demo_history(code) if mode == "demo" else self.get_history(code)

    def compare(self, conditions: AnalysisConditions) -> dict:
        series = [self.series(code, conditions.mode) for code in conditions.fund_codes]
        return compare_series(series, conditions.period, conditions.as_of)
