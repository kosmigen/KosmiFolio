import re
from dataclasses import dataclass


PERIOD_LABELS = {"3m": "近三个月", "6m": "近六个月", "1y": "近一年", "3y": "近三年"}
PERIOD_WORDS = {
    "三个月": "3m", "3个月": "3m", "六个月": "6m", "6个月": "6m", "半年": "6m",
    "一年": "1y", "1年": "1y", "三年": "3y", "3年": "3y",
}
ORDINALS = {character: index for index, character in enumerate("一二三四五", start=1)}
PERIOD_PATTERN = re.compile(r"(?:把区间)?(?:改成|改为|切换到|切换为|换成|改看|查看|看)?(?:最近|近)?(三个月|3个月|六个月|6个月|半年|一年|1年|三年|3年)")
REMOVE_PATTERN = re.compile(r"(?:删掉|删除|移除|去掉)第(一|二|三|四|五|[1-5])只(?:基金)?")


@dataclass(frozen=True)
class FollowupEdit:
    period: str | None = None
    remove_positions: tuple[int, ...] = ()


def parse_followup(message: str) -> FollowupEdit | None:
    normalized = re.sub(r"\s+", "", message).strip("。.!！?？")
    clauses = re.split(r"[，,、]|并且|然后|再", normalized)
    period = None
    positions = []
    for clause in clauses:
        if matched := PERIOD_PATTERN.fullmatch(clause):
            next_period = PERIOD_WORDS[matched[1]]
            if period and next_period != period:
                return None
            period = next_period
        elif matched := REMOVE_PATTERN.fullmatch(clause):
            value = matched[1]
            positions.append(int(value) if value.isascii() else ORDINALS[value])
        else:
            return None
    return FollowupEdit(period, tuple(positions))
