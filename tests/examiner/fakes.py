"""Fake models and settings for the examiner's tests: scripted answers, no network."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from pydantic_ai import Agent
from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.settings import ModelSettings

from receipts.examiner.agents import build_examiner
from receipts.examiner.schema import ExamContext, Verdict
from receipts.settings import Settings
from tests.examiner.samples import make_verdict

type Step = Verdict | ModelResponse | Exception


def make_settings(home: Path, **env: str) -> Settings:
    """Build settings that keep their files under `home`; `env` holds extra RECEIPTS_ variables."""
    return Settings.from_env({"RECEIPTS_HOME": str(home), **env})


@dataclass
class Script:
    """A fake model that plays its steps in order, repeating the last, and counts its calls."""

    steps: Sequence[Step]
    name: str = "fake-examiner"
    calls: int = 0

    def model(self) -> FunctionModel:
        """Return the model that plays this script."""
        return FunctionModel(self._respond, model_name=self.name)

    def _respond(self, messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:  # noqa: ARG002
        step = self.steps[min(self.calls, len(self.steps) - 1)]
        self.calls += 1
        match step:
            case Exception():
                raise step
            case ModelResponse():
                return step
            case Verdict():
                return ModelResponse(parts=[_tool_call(info, step)])


def _tool_call(info: AgentInfo, verdict: Verdict) -> ToolCallPart:
    return ToolCallPart(info.output_tools[0].name, verdict.model_dump())


def make_agent(
    primary: Script, fallback: Script | None = None, *, timeout_s: float | None = None
) -> Agent[ExamContext, Verdict]:
    """Build the real examiner on scripted models."""
    return build_examiner(
        primary.model(),
        fallback.model() if fallback else None,
        ModelSettings(max_tokens=1200, request_timeout=timeout_s)
        if timeout_s
        else ModelSettings(max_tokens=1200),
    )


GOOD = make_verdict("pass", level=1)
