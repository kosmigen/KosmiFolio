from fastapi import APIRouter

from ..agent.screening import ScreeningAgent, ScreeningReply, ScreeningRequest
from ..analyses.schemas import AnalysisResult, AnalysisSummary
from ..analyses.service import AnalysisService
from ..screening.schemas import ScreeningComparison, ScreeningConditions, ScreeningResult, ScreeningSummary
from ..screening.service import ScreeningService


def screening_router(service: ScreeningService, agent: ScreeningAgent, analyses: AnalysisService) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.post("/screenings", status_code=201)
    def screen(conditions: ScreeningConditions) -> ScreeningResult:
        return service.run(conditions)

    @router.post("/screenings/chat")
    def chat(request: ScreeningRequest) -> ScreeningReply:
        return agent.run(request)

    @router.get("/screenings/{screening_id}")
    def get(screening_id: str) -> ScreeningResult:
        return service.get(screening_id)

    @router.post("/screenings/{screening_id}/compare", status_code=201)
    def compare(screening_id: str, request: ScreeningComparison) -> AnalysisResult:
        conditions = service.comparison_conditions(screening_id, request.fund_codes)
        return analyses.run(conditions, parent_id=screening_id, source_screening_id=screening_id)

    @router.get("/history")
    def history() -> list[AnalysisSummary | ScreeningSummary]:
        items = [*analyses.recent(), *service.recent()]
        return sorted(items, key=lambda item: item.created_at, reverse=True)[:20]

    return router
