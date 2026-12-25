import logging
from datetime import UTC, date, datetime, timedelta
from functools import cache
from math import isfinite, sin
from typing import Protocol

from requests import Session

from .metrics import FundSeries


logger = logging.getLogger(__name__)
DEMO_CODES = ("990901", "990902", "990903")
DEMO_END = date(2026, 11, 30)


class FundDataUnavailable(RuntimeError):
    pass


class FundProvider(Protocol):
    def history(self, code: str) -> FundSeries: ...


class FundSession(Session):
    def request(self, method, url, **kwargs):
        kwargs["timeout"] = (3, 5)
        kwargs["verify"] = True
        return super().request(method, url, **kwargs)


@cache
def fund_api():
    from efinance.fund import getter

    # efinance 0.5.9 uses this module-level session for fund history.
    getter.fund_session = FundSession()
    return getter


class EFinanceProvider:
    def name(self, code: str) -> str:
        try:
            name = fund_api().get_base_info(code).get("基金简称")
            if isinstance(name, str) and name.strip():
                return name.strip()
        except Exception as exc:
            logger.info("Fund name unavailable for %s (%s)", code, type(exc).__name__)
        return code

    def history(self, code: str) -> FundSeries:
        try:
            rows = fund_api().get_quote_history(code)
            dates = rows["日期"]
            values = rows["单位净值"]
        except Exception as exc:
            logger.warning("Unable to fetch history for fund %s (%s)", code, type(exc).__name__)
            raise FundDataUnavailable(f"暂时无法获取基金 {code} 的净值。") from exc

        points = {}
        for raw_date, raw_value in zip(dates, values, strict=True):
            try:
                day = date.fromisoformat(str(raw_date)[:10])
                value = float(raw_value)
            except (TypeError, ValueError):
                continue
            if isfinite(value) and value > 0:
                points[day] = value
        if not points:
            raise FundDataUnavailable(f"基金 {code} 没有可用的单位净值记录。")
        fetched_at = datetime.now(UTC).isoformat()
        return FundSeries(code, self.name(code), points, "天天基金 · efinance", fetched_at)


def demo_history(code: str) -> FundSeries:
    if code not in DEMO_CODES:
        raise FundDataUnavailable("示例分析只支持示例基金 A、B 和 C。")
    index = DEMO_CODES.index(code)
    start = DEMO_END - timedelta(days=1200)
    points = {}
    for step in range(1201):
        day = start + timedelta(days=step)
        if day.weekday() >= 5:
            continue
        trend = step * (0.00023 - index * 0.000048)
        cycle = (0.025 + index * 0.008) * sin(step / (63 + index * 23) + index)
        noise = 0.008 * sin(step / 8 + index) + 0.004 * sin(step / 2.7 + index * 3)
        points[day] = round(1 + trend + cycle + noise, 5)
    return FundSeries(code, f"示例基金 {'ABC'[index]}", points, "KosmiFolio 合成示例", "2026-11-30T00:00:00+00:00")
