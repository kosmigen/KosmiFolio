from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator

from ..funds.provider import DEMO_CODES


FundCode = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[0-9]{6}$")]
Period = Literal["3m", "6m", "1y", "3y"]
ComparisonPeriod = Annotated[str, StringConstraints(pattern=r"^(all|1y|3y|[1-9][0-9]{0,5}m)$")]
DataMode = Literal["live", "demo"]


class StoredConditions(BaseModel):
    """The shape saved before reserved code checks were introduced."""

    fund_codes: list[FundCode] = Field(min_length=1)
    period: ComparisonPeriod = "1y"
    as_of: date | None = None
    mode: DataMode = "live"

    @field_validator("fund_codes")
    @classmethod
    def unique_funds(cls, codes: list[str]) -> list[str]:
        if len(codes) != len(set(codes)):
            raise ValueError("请勿重复输入基金代码。")
        return codes


class AnalysisConditions(StoredConditions):
    @model_validator(mode="after")
    def check_mode(self):
        demo = [code in DEMO_CODES for code in self.fund_codes]
        if any(demo) and not all(demo):
            raise ValueError("示例基金与公开基金不能混用，请分别对比。")
        if all(demo) != (self.mode == "demo"):
            raise ValueError("基金代码与数据模式不匹配，990901 至 990903 仅用于示例。")
        return self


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
    excluded_dates_count: int | None = None
    stale: bool | None = None


class AnalysisResult(BaseModel):
    schema_version: int = 1
    source_screening_id: str | None = None
    id: str | None = None
    parent_id: str | None = None
    created_at: datetime | None = None
    conditions: StoredConditions
    requested_start: date
    requested_end: date
    effective_start: date
    effective_end: date
    dates: list[date]
    funds: list[FundAnalysis]
    warnings: list[str]


class AnalysisSummary(BaseModel):
    kind: Literal["comparison"] = "comparison"
    parent_id: str | None = None
    source_screening_id: str | None = None
    id: str
    created_at: datetime
    conditions: StoredConditions
    effective_end: date


class FollowupRequest(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    previous_id: str | None = None
    conditions: AnalysisConditions | None = None


class FollowupResult(BaseModel):
    message: str
    analysis: AnalysisResult
