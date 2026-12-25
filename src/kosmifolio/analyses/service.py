from datetime import UTC, datetime
from uuid import uuid4

from ..db.repositories import Repository
from ..funds.service import FundService
from .schemas import AnalysisConditions, AnalysisResult, AnalysisSummary


class AnalysisNotFound(LookupError):
    pass


class AnalysisService:
    def __init__(self, repository: Repository, funds: FundService):
        self.repository = repository
        self.funds = funds

    def run(
        self, conditions: AnalysisConditions, *, save: bool = True, parent_id: str | None = None,
        source_screening_id: str | None = None,
    ) -> AnalysisResult:
        result = AnalysisResult(
            conditions=conditions,
            **self.funds.compare(conditions),
            id=uuid4().hex if save else None,
            created_at=datetime.now(UTC) if save else None,
            parent_id=parent_id,
            source_screening_id=source_screening_id,
        )
        if save:
            self.repository.save_analysis(result.model_dump(mode="json"))
        return result

    def get(self, analysis_id: str) -> AnalysisResult:
        payload = self.repository.get_analysis(analysis_id)
        if payload is None:
            raise AnalysisNotFound("未找到这次分析。")
        return AnalysisResult.model_validate(payload)

    def recent(self) -> list[AnalysisSummary]:
        return [AnalysisSummary.model_validate(payload) for payload in self.repository.recent_analyses()]
