from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from math import isfinite


PERIOD_MONTHS = {"3m": 3, "6m": 6, "1y": 12, "3y": 36}


class InsufficientData(ValueError):
    pass


@dataclass(frozen=True)
class FundSeries:
    code: str
    name: str
    points: dict[date, float]
    source: str
    fetched_at: str
    stale: bool = False


def months_before(day: date, months: int) -> date:
    year, month = divmod(day.year * 12 + day.month - 1 - months, 12)
    if year < 1:
        raise InsufficientData("区间超出可用日期范围，请缩短月数或调整截止日。")
    return date(year, month + 1, min(day.day, monthrange(year, month + 1)[1]))


def valid_points(fund: FundSeries) -> dict[date, float]:
    return {day: nav for day, nav in fund.points.items() if isfinite(nav) and nav > 0}


def interval_metrics(points: dict[date, float], dates: list[date]) -> tuple[list[float], float]:
    first = peak = points[dates[0]]
    worst_drawdown = 0.0
    changes = []
    for day in dates:
        value = points[day]
        peak = max(peak, value)
        worst_drawdown = min(worst_drawdown, value / peak - 1)
        changes.append(round((value / first - 1) * 100, 4))
    return changes, round(worst_drawdown * 100, 4)


def compare_series(series: list[FundSeries], period: str, as_of: date | None = None) -> dict:
    cleaned = [valid_points(fund) for fund in series]
    if not cleaned or any(not points for points in cleaned):
        raise InsufficientData("至少一只基金没有可用的净值记录。")

    common_dates = sorted(set.intersection(*(set(points) for points in cleaned)))
    if as_of:
        common_dates = [day for day in common_dates if day <= as_of]
    if not common_dates:
        raise InsufficientData("这些基金在指定日期之前没有共同的净值记录。")

    requested_end = as_of or common_dates[-1]
    if period == "all":
        requested_start = common_dates[0]
    else:
        months = int(period[:-1]) if period.endswith("m") else PERIOD_MONTHS[period]
        requested_start = months_before(requested_end, months)
    dates = [day for day in common_dates if requested_start <= day <= requested_end]
    if len(dates) < 2:
        raise InsufficientData("所选区间内至少需要两个共同的净值日期。")

    warnings = []
    if any(min(points) > requested_start for points in cleaned):
        warnings.append("部分基金的历史净值未覆盖整个区间，结果以共同日期为准。")
    if dates[-1] < requested_end:
        warnings.append("最新共同净值日期早于所选截止日。")
    stale_codes = [fund.code for fund in series if fund.stale]
    if stale_codes:
        warnings.append(f"数据源暂不可用，基金 {'、'.join(stale_codes)} 使用了过期缓存。")

    funds = []
    for fund, points in zip(series, cleaned, strict=True):
        changes, drawdown = interval_metrics(points, dates)
        available = sum(requested_start <= day <= requested_end for day in points)
        funds.append({
            "fund_code": fund.code,
            "fund_name": fund.name,
            "nav_change_pct": changes[-1],
            "max_drawdown_pct": drawdown,
            "excluded_dates_count": available - len(dates),
            "stale": fund.stale,
            "latest_nav": points[dates[-1]],
            "values": changes,
            "source": fund.source,
            "fetched_at": fund.fetched_at,
            "latest_available_date": max(points),
        })

    return {
        "requested_start": requested_start,
        "requested_end": requested_end,
        "effective_start": dates[0],
        "effective_end": dates[-1],
        "dates": dates,
        "funds": funds,
        "warnings": warnings,
    }
