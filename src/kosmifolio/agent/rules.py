import re
from dataclasses import dataclass


PERIOD_LABELS = {"3m": "近三个月", "6m": "近六个月", "1y": "近一年", "3y": "近三年"}
PERIOD_WORDS = {
    "三个月": "3m", "3个月": "3m", "六个月": "6m", "6个月": "6m", "半年": "6m",
    "一年": "1y", "1年": "1y", "三年": "3y", "3年": "3y",
}
ORDINALS = {character: index for index, character in enumerate("一二三四五六七八九", start=1)}
PERIOD_PREFIX = r"(?:把区间)?(?:改成|改为|切换到|切换为|换成|改看|查看|看)?(?:最近|近)?"
PERIOD_PATTERN = re.compile(PERIOD_PREFIX + r"(三个月|3个月|六个月|6个月|半年|一年|1年|三年|3年)")
COMPARISON_PATTERN = re.compile(
    PERIOD_PREFIX + r"(?:自?成立以来|全部历史|([1-9][0-9]{0,5})个?月)"
)
REMOVE_PATTERN = re.compile(
    r"(?:删掉|删除|移除|去掉)第([0-9]+|[一二三四五六七八九]?十[一二三四五六七八九]?|[一二三四五六七八九])只(?:基金)?"
)


def position(value: str) -> int:
    if value.isascii():
        return int(value)
    tens, separator, units = value.partition("十")
    if not separator:
        return ORDINALS[value]
    return 10 * ORDINALS.get(tens, 1) + ORDINALS.get(units, 0)


@dataclass(frozen=True)
class FollowupEdit:
    period: str | None = None
    remove_positions: tuple[int, ...] = ()


def period_label(period: str) -> str:
    if period == "all":
        return "成立以来"
    return PERIOD_LABELS.get(period, f"近{period[:-1]}个月")


def parse_followup(message: str, current_period: str = "1y") -> FollowupEdit | None:
    normalized = re.sub(r"\s+", "", message).strip("。.!！?？")
    start = re.fullmatch(r"(?:请)?(?:帮我)?(?:对比|比较|分析)(?:一下)?(?:已选基金)?(.*)", normalized)
    if start:
        normalized = start[1]
        if not normalized:
            return FollowupEdit(current_period)
    clauses = re.split(r"[，,、]|并且|然后|再", normalized)
    period = None
    positions = []
    for clause in clauses:
        if matched := REMOVE_PATTERN.fullmatch(clause):
            positions.append(position(matched[1]))
            continue
        if matched := PERIOD_PATTERN.fullmatch(clause):
            next_period = PERIOD_WORDS[matched[1]]
        elif matched := COMPARISON_PATTERN.fullmatch(clause):
            next_period = matched[1] + "m" if matched[1] else "all"
        else:
            return None
        if period and next_period != period:
            return None
        period = next_period
    return FollowupEdit(period, tuple(positions))
