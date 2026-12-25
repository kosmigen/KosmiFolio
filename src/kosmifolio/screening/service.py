from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

from ..analyses.schemas import AnalysisConditions
from ..analyses.service import AnalysisNotFound
from ..db.repositories import Repository
from ..funds.metrics import PERIOD_MONTHS, InsufficientData, months_before
from ..funds.provider import DEMO_END, FundDataUnavailable
from ..funds.service import FundService
from ..watchlist.service import data_mode
from .ranking import COVERAGE_TOLERANCE_DAYS, evaluate, rank
from .schemas import ScreeningConditions, ScreeningFund, ScreeningResult, ScreeningSummary


class ScreeningService:
    def __init__(self, repository: Repository, funds: FundService):
        self.repository = repository
        self.funds = funds

    def run(self, conditions: ScreeningConditions, *, parent_id: str | None = None) -> ScreeningResult:
        candidates = [fund for fund in self.repository.watchlist() if data_mode(fund.code) == conditions.mode]
        if not candidates:
            raise InsufficientData("自选池中没有该数据模式的基金，请先添加或切换数据模式。")
        today = datetime.now(timezone(timedelta(hours=8))).date()
        end = conditions.as_of or (DEMO_END if conditions.mode == "demo" else today)
        start = months_before(end, PERIOD_MONTHS[conditions.period])
        results = []
        for candidate in candidates:
            try:
                series = self.funds.series(candidate.code, conditions.mode)
            except FundDataUnavailable as exc:
                results.append(ScreeningFund(fund_code=candidate.code, fund_name=candidate.name,
                                             status="insufficient", reasons=[str(exc)]))
            else:
                results.append(evaluate(series, start, end, conditions))

        result = ScreeningResult(
            id=uuid4().hex, parent_id=parent_id, created_at=datetime.now(UTC), conditions=conditions,
            requested_start=start, requested_end=end, coverage_tolerance_days=COVERAGE_TOLERANCE_DAYS,
            funds=rank(results, conditions),
        )
        self.repository.save_screening(result.model_dump(mode="json"))
        return result

    def get(self, screening_id: str) -> ScreeningResult:
        payload = self.repository.get_screening(screening_id)
        if payload is None:
            raise AnalysisNotFound("未找到这次筛选。")
        return ScreeningResult.model_validate(payload)

    def recent(self) -> list[ScreeningSummary]:
        return [
            ScreeningSummary(
                **payload, candidate_count=len(payload["funds"]),
                selected_count=sum(fund["status"] == "selected" for fund in payload["funds"]),
            )
            for payload in self.repository.recent_screenings()
        ]

    def comparison_conditions(self, screening_id: str, codes: list[str]) -> AnalysisConditions:
        snapshot = self.get(screening_id)
        if len(set(codes)) != len(codes) or not set(codes).issubset(fund.fund_code for fund in snapshot.funds):
            raise InsufficientData("请选择本次筛选中的不同基金。")
        return AnalysisConditions(fund_codes=codes, period=snapshot.conditions.period,
                                  as_of=snapshot.requested_end, mode=snapshot.conditions.mode)
