from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator


FundCode = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[0-9]{6}$")]
Period = Literal["3m", "6m", "1y", "3y"]
DataMode = Literal["live", "demo"]


class AnalysisConditions(BaseModel):
    fund_codes: list[FundCode] = Field(min_length=1, max_length=5)
    period: Period = "1y"
    as_of: date | None = None
    mode: DataMode = "live"

    @field_validator("fund_codes")
    @classmethod
    def unique_funds(cls, codes: list[str]) -> list[str]:
        if len(codes) != len(set(codes)):
            raise ValueError("请勿重复输入基金代码。")
        return codes


class FundAnalysis(BaseModel):
    fund_code: str
    fund_name: str
    nav_change_pct: float
    max_drawdown_pct: float
    latest_nav: float
    values: list[float]
    source: str
    fetched_at: datetime
    latest_available_date: date


class AnalysisResult(BaseModel):
    id: str | None = None
    parent_id: str | None = None
    created_at: datetime | None = None
    conditions: AnalysisConditions
    requested_start: date
    requested_end: date
    effective_start: date
    effective_end: date
    dates: list[date]
    funds: list[FundAnalysis]
    warnings: list[str]


class AnalysisSummary(BaseModel):
    id: str
    created_at: datetime
    conditions: AnalysisConditions
    effective_end: date


class FollowupRequest(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    previous_id: str | None = None
    conditions: AnalysisConditions | None = None


class FollowupResult(BaseModel):
    message: str
    analysis: AnalysisResult
