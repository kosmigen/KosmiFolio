from datetime import date

from ..funds.metrics import FundSeries, interval_metrics, valid_points
from .schemas import ScreeningConditions, ScreeningFund


COVERAGE_TOLERANCE_DAYS = 7


def percentage(value: float) -> str:
    # Keep thresholds and four-decimal metrics distinguishable in the saved explanation.
    return str(value).removesuffix(".0") + "%"


def evaluate(series: FundSeries, start: date, end: date, conditions: ScreeningConditions) -> ScreeningFund:
    points = valid_points(series)
    dates = sorted(day for day in points if start <= day <= end)
    reasons = []
    if len(dates) < 2:
        reasons.append(f"区间内仅有 {len(dates)} 个有效净值日，至少需要 2 个。")
    else:
        for label, gap in (("期初", (dates[0] - start).days), ("期末", (end - dates[-1]).days)):
            if gap > COVERAGE_TOLERANCE_DAYS:
                reasons.append(f"{label}缺少 {gap} 天，超过允许的 {COVERAGE_TOLERANCE_DAYS} 天。")
    result = ScreeningFund(
        fund_code=series.code, fund_name=series.name, dates=dates,
        status="insufficient", reasons=reasons, source=series.source,
        fetched_at=series.fetched_at, stale=series.stale, latest_available_date=max(points, default=None),
    )
    if reasons:
        return result

    changes, drawdown = interval_metrics(points, dates)
    change = changes[-1]
    result.nav_change_pct = change
    result.max_drawdown_pct = drawdown
    result.status = "selected"
    limit = conditions.max_drawdown_limit_pct
    minimum = conditions.min_nav_change_pct
    if limit is not None:
        passed = drawdown >= -limit
        result.reasons.append(f"回撤幅度 {percentage(abs(drawdown))} {'≤' if passed else '>'} {percentage(limit)}")
        if not passed:
            result.status = "rejected"
    if minimum is not None:
        passed = change >= minimum
        result.reasons.append(f"区间变化 {percentage(change)} {'≥' if passed else '<'} {percentage(minimum)}")
        if not passed:
            result.status = "rejected"
    if not result.reasons:
        result.reasons.append("数据覆盖达标，未设指标阈值。")
    return result


def rank(funds: list[ScreeningFund], conditions: ScreeningConditions) -> list[ScreeningFund]:
    def sort_key(fund: ScreeningFund):
        value = getattr(fund, conditions.sort_by)
        return (value is None, -(value or 0), fund.fund_code)

    ordered = sorted(funds, key=sort_key)
    position = 0
    for fund in ordered:
        if fund.status != "selected":
            continue
        position += 1
        fund.rank = position
        if conditions.top_n is not None and position > conditions.top_n:
            fund.status = "rejected"
            fund.reasons.append(f"达标后排第 {position}，超出前 {conditions.top_n} 只。")
    # Preserve the metric order within each group, including when values tie.
    groups = {"selected": 0, "rejected": 1, "insufficient": 2}
    return sorted(ordered, key=lambda fund: groups[fund.status])
