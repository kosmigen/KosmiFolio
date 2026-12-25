from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, ValidationError

from ..analyses.schemas import AnalysisConditions, AnalysisResult, ComparisonPeriod, FollowupRequest, FollowupResult, StoredConditions
from ..analyses.service import AnalysisService
from ..config import Settings
from .rules import FollowupEdit, parse_followup, period_label


class FollowupError(ValueError):
    pass


class ModelUnavailable(RuntimeError):
    pass


class ModelEdit(BaseModel):
    period: ComparisonPeriod | None
    remove_positions: list[int]


class FollowupState(TypedDict, total=False):
    message: str
    conditions: StoredConditions
    parent_id: str | None
    source_screening_id: str | None
    result: AnalysisResult


def structured_model(settings: Settings, schema: type[BaseModel]):
    if not settings.model_enabled:
        return None
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=settings.openai_model, api_key=settings.openai_api_key, timeout=15, max_retries=0,
    ).with_structured_output(schema, method="json_schema", strict=True)


class ResearchAgent:
    def __init__(self, service: AnalysisService, settings: Settings):
        self.service = service
        self.model = structured_model(settings, ModelEdit)

        graph = StateGraph(FollowupState)
        graph.add_node("interpret", self.interpret)
        graph.add_node("analyze", self.analyze)
        graph.add_edge(START, "interpret")
        graph.add_edge("interpret", "analyze")
        graph.add_edge("analyze", END)
        self.workflow = graph.compile()

    def interpret(self, state: FollowupState) -> dict:
        message = state["message"]
        current = state["conditions"]
        edit = parse_followup(message, current.period)
        if edit is None and self.model is not None:
            try:
                command = self.model.invoke([
                    ("system", "你只负责从用户要求中提取对当前基金比较的修改。允许变更区间，或按序号移除基金。"
                     "成立以来用 all，按月用正整数加 m，例如 18m。近一年和近三年分别用 1y 和 3y。"
                     "序号从 1 开始。只提取明确要求的修改。其他请求返回 period=null 和空列表。"
                     f"当前区间为 {current.period}，当前基金数量为 {len(current.fund_codes)}。"),
                    ("human", message),
                ])
                edit = FollowupEdit(command.period, tuple(command.remove_positions))
            except Exception as exc:
                raise ModelUnavailable("模型暂不可用，仍可直接修改页面上的比较条件。") from exc

        if edit is None or (not edit.period and not edit.remove_positions):
            raise FollowupError("这版助手支持修改区间和按顺序移除基金，例如「改成近三年」或「删掉第二只」。")
        positions = set(edit.remove_positions)
        if any(position < 1 or position > len(current.fund_codes) for position in positions):
            raise FollowupError("当前结果没有对应序号的基金。")
        codes = [code for index, code in enumerate(current.fund_codes, start=1) if index not in positions]
        if not codes:
            raise FollowupError("请至少保留一只基金。")
        try:
            conditions = AnalysisConditions(
                fund_codes=codes, period=edit.period or current.period, as_of=current.as_of, mode=current.mode,
            )
        except ValidationError as exc:
            raise FollowupError("原记录含有与数据模式不符的基金代码，请检查后重新提交。") from exc
        return {"conditions": conditions}

    def analyze(self, state: FollowupState) -> dict:
        return {"result": self.service.run(
            state["conditions"], parent_id=state["parent_id"], source_screening_id=state["source_screening_id"],
        )}

    def follow_up(self, request: FollowupRequest) -> FollowupResult:
        previous = self.service.get(request.previous_id) if request.previous_id else None
        current = previous.conditions if previous else request.conditions
        if current is None:
            raise FollowupError("请先运行一次基金对比。")
        result = self.workflow.invoke({
            "message": request.message,
            "conditions": current,
            "parent_id": request.previous_id,
            "source_screening_id": previous.source_screening_id if previous else None,
        })["result"]
        return FollowupResult(
            message=f"已按{period_label(result.conditions.period)}重新分析 {len(result.funds)} 只基金。",
            analysis=result,
        )
