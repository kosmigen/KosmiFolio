import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from ..analyses.schemas import Period
from ..config import Settings
from ..screening.schemas import ScreeningConditions, ScreeningResult, SortField
from ..screening.service import ScreeningService
from .graph import FollowupError, ModelUnavailable, structured_model
from .rules import PERIOD_PATTERN, PERIOD_WORDS


Threshold = Literal["max_drawdown_limit_pct", "min_nav_change_pct"]
QUESTIONS = {
    "max_drawdown_limit_pct": "最大回撤幅度上限是多少？请回复百分比，例如「15%」。",
    "min_nav_change_pct": "区间变化至少要达到多少？请回复百分比，例如「5%」。",
    "other": "请明确区间、阈值或排序，例如「近一年回撤不超过15%，取前5只」。",
}


class ScreeningRequest(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    conditions: ScreeningConditions | None = None
    previous_id: str | None = None
    pending_threshold: Threshold | None = None


class ScreeningReply(BaseModel):
    message: str
    pending_conditions: ScreeningConditions | None = None
    screening: ScreeningResult | None = None
    pending_threshold: Threshold | None = None


class ScreeningEdit(BaseModel):
    period: Period | None
    as_of: str | None
    max_drawdown_limit_pct: float | None
    min_nav_change_pct: float | None
    sort_by: SortField | None
    top_n: int | None
    clarification: Threshold | Literal["other"] | None


NUMBER = r"(-?\d+(?:\.\d+)?)%"
RULES = (
    ("period", PERIOD_PATTERN, PERIOD_WORDS.__getitem__),
    ("as_of", re.compile(r"截(?:止|至)(?:日|到|至)?(?:为)?(\d{4}-\d{2}-\d{2})"), str),
    ("max_drawdown_limit_pct", re.compile(
        r"(?:最大)?回撤(?:幅度)?(?:不超过|不高于|至多|最多|上限(?:为)?|控制在|≤|<=)" + NUMBER + r"(?:以内)?"
    ), float),
    ("min_nav_change_pct", re.compile(
        r"(?:区间)?(?:单位净值|净值)?(?:变化|涨幅)(?:不低于|不少于|至少|最低|≥|>=)" + NUMBER
    ), float),
    ("sort_by", re.compile(r"按((?:区间)?(?:单位净值|净值)?变化|涨幅)(?:从高到低|降序)?(?:排序)?"),
     lambda _: "nav_change_pct"),
    ("sort_by", re.compile(r"按((?:最大)?回撤(?:幅度)?)(?:从小到大|升序)?(?:排序)?"),
     lambda _: "max_drawdown_pct"),
    ("top_n", re.compile(r"(?:取)?前(\d+)只?"), int),
)
FILLER = re.compile(r"在我的自选基金里|自选池中|请|帮我|找出|筛选出?|选出|的基金|基金|并且|并|[，,、。！!]")


def parse_screening(message: str, pending: Threshold | None = None) -> dict | None:
    text = re.sub(r"\s+", "", message).replace("％", "%")
    if pending and (answer := re.fullmatch(NUMBER, text)):
        return {pending: float(answer[1])}
    edits = {}
    for field, pattern in (
        ("max_drawdown_limit_pct", r"(?:最大)?回撤(?:幅度)?(?:再|更|要|尽量)?(?:小|低|少)(?:点|一些|一点|些)?(?!于)"),
        ("min_nav_change_pct", r"(?:区间)?(?:变化|涨幅)(?:再|更|要)?高(?:点|一些|一点|些)?(?!于)"),
    ):
        if match := re.search(pattern, text):
            if "clarification" in edits:
                return {"clarification": "other"}
            edits["clarification"] = field
            text = text[:match.start()] + text[match.end():]
    for name, pattern, convert in RULES:
        match = pattern.search(text)
        if match:
            if name in edits:
                return None
            edits[name] = convert(match[1])
            text = text[:match.start()] + text[match.end():]
    if FILLER.sub("", text):
        return None
    return edits or None


class ScreeningAgent:
    def __init__(self, service: ScreeningService, settings: Settings):
        self.service = service
        self.model = structured_model(settings, ScreeningEdit)

    def interpret(self, message: str, pending: Threshold | None) -> dict:
        edits = parse_screening(message, pending)
        if edits is not None:
            return edits
        if self.model is None:
            return {"clarification": "other"}
        try:
            command = self.model.invoke([
                ("system", "只提取明确的基金筛选条件。百分数填百分数值，回撤幅度上限为非负数，"
                 "变化下限可为负。日期用 YYYY-MM-DD。排序可选区间变化降序或回撤幅度升序。"
                 "未指定的字段填 null。缺少必要阈值时在 clarification 指出字段，其他含糊或不支持的要求填 other。"
                 "禁止补猜阈值、推荐基金或计算指标。"),
                ("human", message),
            ])
            return command.model_dump(exclude_none=True)
        except Exception as exc:
            raise ModelUnavailable("模型暂不可用，仍可使用筛选表单。") from exc

    def run(self, request: ScreeningRequest) -> ScreeningReply:
        base = request.conditions or ScreeningConditions()
        if request.previous_id:
            base = self.service.get(request.previous_id).conditions
        edits = self.interpret(request.message, request.pending_threshold)
        if not edits or edits.get("clarification") == "other":
            return ScreeningReply(message=QUESTIONS["other"])
        field = edits.pop("clarification", None)
        try:
            conditions = ScreeningConditions.model_validate(base.model_dump() | edits)
        except ValidationError as exc:
            raise FollowupError("请检查截止日、阈值和数量，回撤幅度为 0 至 100，数量为正整数。") from exc
        if field:
            return ScreeningReply(message=QUESTIONS[field], pending_threshold=field, pending_conditions=conditions)
        result = self.service.run(conditions, parent_id=request.previous_id)
        count = sum(fund.status == "selected" for fund in result.funds)
        return ScreeningReply(message=f"已筛选 {len(result.funds)} 只基金，其中 {count} 只入选。", screening=result)
