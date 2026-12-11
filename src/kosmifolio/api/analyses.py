from fastapi import APIRouter

from ..agent.graph import ResearchAgent
from ..analyses.schemas import AnalysisConditions, AnalysisResult, AnalysisSummary, FollowupRequest, FollowupResult
from ..analyses.service import AnalysisService
from ..funds.provider import DEMO_CODES


def analysis_router(service: AnalysisService, agent: ResearchAgent) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/examples/comparison", response_model=AnalysisResult)
    def example() -> AnalysisResult:
        conditions = AnalysisConditions(fund_codes=list(DEMO_CODES[:2]), mode="demo")
        return service.run(conditions, save=False)

    @router.get("/analyses", response_model=list[AnalysisSummary])
    def recent() -> list[AnalysisSummary]:
        return service.recent()

    @router.post("/analyses", response_model=AnalysisResult, status_code=201)
    def compare(conditions: AnalysisConditions) -> AnalysisResult:
        return service.run(conditions)

    @router.post("/analyses/chat", response_model=FollowupResult)
    def follow_up(request: FollowupRequest) -> FollowupResult:
        return agent.follow_up(request)

    @router.get("/analyses/{analysis_id}", response_model=AnalysisResult)
    def get(analysis_id: str) -> AnalysisResult:
        return service.get(analysis_id)

    return router
