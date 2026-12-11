from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .agent.graph import FollowupError, ModelUnavailable, ResearchAgent
from .analyses.service import AnalysisNotFound, AnalysisService
from .api.analyses import analysis_router
from .config import Settings
from .db.repositories import Repository
from .db.session import make_engine
from .funds.metrics import InsufficientData
from .funds.provider import EFinanceProvider, FundDataUnavailable, FundProvider
from .funds.service import FundService


def create_app(settings: Settings | None = None, provider: FundProvider | None = None) -> FastAPI:
    settings = settings or Settings.from_environment()
    engine = make_engine(settings.database_url)
    repository = Repository(engine)
    service = AnalysisService(repository, FundService(repository, provider or EFinanceProvider()))

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        engine.dispose()

    application = FastAPI(title="KosmiFolio", lifespan=lifespan)
    application.include_router(analysis_router(service, ResearchAgent(service, settings)))

    @application.get("/api/health")
    def health() -> dict:
        return {"status": "ok", "model_enabled": settings.model_enabled}

    async def invalid_analysis(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=422)

    async def not_found(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=404)

    async def upstream_unavailable(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=502)

    application.add_exception_handler(InsufficientData, invalid_analysis)
    application.add_exception_handler(FollowupError, invalid_analysis)
    application.add_exception_handler(AnalysisNotFound, not_found)
    application.add_exception_handler(FundDataUnavailable, upstream_unavailable)
    application.add_exception_handler(ModelUnavailable, upstream_unavailable)

    web = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if (web / "index.html").is_file():
        application.mount("/", StaticFiles(directory=web, html=True), name="frontend")
    return application


app = create_app()
