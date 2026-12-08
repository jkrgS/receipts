"""Fake models that fail on demand, so every failure path can be shown and tested."""

import asyncio
from typing import assert_never

from pydantic_ai.exceptions import ModelAPIError
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart, ToolCallPart
from pydantic_ai.models import Model
from pydantic_ai.models.function import AgentInfo, FunctionModel

from receipts.examiner.schema import Citation, GoalReading, GoalSkill, Verdict
from receipts.settings import Fault, Settings

_UNGROUNDED = Verdict(
    outcome="pass",
    demonstrated_level=5,
    reasoning="Simulated: the citation below is on a line that no excerpt holds.",
    citations=[Citation(path="simulated.py", line=999, quote="not in the evidence")],
    next_micro_task="Simulated: nothing to change.",
)

_UNGROUNDED_GOAL = GoalReading(
    skills=[GoalSkill(name="Simulated skill", level=2, why="Simulated: not in the graph.")]
)


def _make_fake(name: str, fault: Fault, timeout_s: float) -> FunctionModel:
    async def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:  # noqa: ARG001
        match fault:
            case Fault.TIMEOUT:
                await asyncio.sleep(timeout_s + 1)
                return ModelResponse(parts=[])
            case Fault.API_ERROR | Fault.PRIMARY_DOWN:
                raise ModelAPIError(name, "simulated outage")
            case Fault.UNGROUNDED:
                tool = info.output_tools[0]
                is_goal = "skills" in tool.parameters_json_schema.get("properties", {})
                answer = _UNGROUNDED_GOAL if is_goal else _UNGROUNDED
                return ModelResponse(parts=[ToolCallPart(tool.name, answer.model_dump())])
            case Fault.INVALID:
                return ModelResponse(parts=[TextPart("I can't judge this code.")])
            case Fault.REFUSAL:
                return ModelResponse(parts=[], finish_reason="content_filter")
            case _:
                assert_never(fault)

    return FunctionModel(respond, model_name=f"{name.partition(':')[2]} (simulated)")


def build_fault_models(settings: Settings) -> tuple[Model, Model | str | None]:
    """Return the primary and the fallback that `RECEIPTS_LLM_FAULT` swaps in."""
    if (fault := settings.fault) is None:
        raise ValueError("no fault is set")
    timeout_s = settings.llm_timeout_s
    primary = _make_fake(settings.model, fault, timeout_s)
    if fault is Fault.PRIMARY_DOWN:
        return primary, settings.fallback_model
    if settings.fallback_model is None:
        return primary, None
    return primary, _make_fake(settings.fallback_model, fault, timeout_s)
