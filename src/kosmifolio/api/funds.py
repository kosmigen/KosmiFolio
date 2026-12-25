from fastapi import APIRouter, Query
from pydantic import BaseModel

from ..db.repositories import Repository
from ..funds.catalog import FundCatalog
from ..funds.provider import DEMO_CODES


class FundChoice(BaseModel):
    code: str
    name: str


def fund_router(repository: Repository, catalog: FundCatalog, *, resolve_names: bool) -> APIRouter:
    router = APIRouter(prefix="/api/funds")

    @router.get("/search", response_model=list[FundChoice])
    def search(q: str = Query(min_length=1, max_length=64)):
        return catalog.search(q)

    @router.get("/recent")
    def recent() -> list[FundChoice]:
        choices = {}
        for snapshot in repository.recent_analyses():
            if snapshot["conditions"].get("mode", "live") != "live":
                continue
            for fund in snapshot["funds"]:
                code = fund["fund_code"]
                if code not in DEMO_CODES and code not in choices:
                    name = fund["fund_name"]
                    if resolve_names and name == code:
                        name = catalog.name(code)
                    choices[code] = FundChoice(code=code, name=name)
        return list(choices.values())

    return router
