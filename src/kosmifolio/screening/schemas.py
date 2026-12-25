from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ..analyses.schemas import DataMode, FundCode, Period


SortField = Literal["nav_change_pct", "max_drawdown_pct"]


class ScreeningConditions(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    mode: DataMode = "live"
    period: Period = "1y"
    as_of: date | None = None
    max_drawdown_limit_pct: float | None = Field(default=None, ge=0, le=100)
    min_nav_change_pct: float | None = Field(default=None, ge=-100)
    sort_by: SortField = "nav_change_pct"
    top_n: int | None = Field(default=None, ge=1, strict=True)


class ScreeningFund(BaseModel):
    fund_code: str
    fund_name: str
    status: Literal["selected", "rejected", "insufficient"]
    reasons: list[str]
    rank: int | None = None
    dates: list[date] = Field(default_factory=list)
    nav_change_pct: float | None = None
    max_drawdown_pct: float | None = None
    source: str | None = None
    fetched_at: datetime | None = None
    latest_available_date: date | None = None
    stale: bool = False


class ScreeningResult(BaseModel):
    schema_version: int = 1
    method_version: int = 1
    id: str
    parent_id: str | None = None
    created_at: datetime
    conditions: ScreeningConditions
    requested_start: date
    requested_end: date
    coverage_tolerance_days: int
    funds: list[ScreeningFund]


class ScreeningSummary(BaseModel):
    kind: Literal["screening"] = "screening"
    id: str
    parent_id: str | None = None
    created_at: datetime
    conditions: ScreeningConditions
    requested_end: date
    candidate_count: int
    selected_count: int


class ScreeningComparison(BaseModel):
    fund_codes: list[FundCode] = Field(min_length=1)
