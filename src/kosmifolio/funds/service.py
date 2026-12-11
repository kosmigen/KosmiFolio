from dataclasses import replace
from time import time

from ..analyses.schemas import AnalysisConditions
from ..db.repositories import Repository
from .metrics import FundSeries, compare_series
from .provider import FundDataUnavailable, FundProvider, demo_history


class FundService:
    def __init__(self, repository: Repository, provider: FundProvider):
        self.repository = repository
        self.provider = provider

    def get_history(self, code: str) -> FundSeries:
        cached = self.repository.cached_history(code)
        if cached and time() - cached[1] < 6 * 60 * 60:
            return cached[0]
        try:
            history = self.provider.history(code)
        except FundDataUnavailable:
            if cached:
                return replace(cached[0], stale=True)
            raise
        self.repository.cache_history(history)
        return history

    def compare(self, conditions: AnalysisConditions) -> dict:
        get_history = demo_history if conditions.mode == "demo" else self.get_history
        series = [get_history(code) for code in conditions.fund_codes]
        return compare_series(series, conditions.period, conditions.as_of)
