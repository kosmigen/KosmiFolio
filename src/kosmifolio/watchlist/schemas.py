from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from ..analyses.schemas import DataMode, FundCode


class WatchlistInput(BaseModel):
    code: FundCode
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""


class WatchlistItem(WatchlistInput):
    name: str
    mode: DataMode
    added_at: datetime
    status: Literal["available", "expired", "unavailable"]
    latest_available_date: date | None = None
    fetched_at: datetime | None = None
    source: str | None = None
    error: str | None = None
