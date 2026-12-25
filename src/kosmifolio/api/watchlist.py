from fastapi import APIRouter, HTTPException

from ..analyses.schemas import FundCode
from ..watchlist.schemas import WatchlistInput, WatchlistItem
from ..watchlist.service import WatchlistService


def watchlist_router(service: WatchlistService) -> APIRouter:
    router = APIRouter(prefix="/api/watchlist")

    @router.get("")
    def watchlist() -> list[WatchlistItem]:
        return service.list()

    @router.post("", status_code=201)
    def add(request: WatchlistInput) -> WatchlistItem:
        item = service.add(request)
        if item is None:
            raise HTTPException(409, "这只基金已在自选池中。")
        return item

    @router.delete("/{code}")
    def remove(code: FundCode) -> dict:
        if not service.remove(code):
            raise HTTPException(404, "自选池中没有这只基金。")
        return {"code": code}

    return router
