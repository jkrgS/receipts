"""Fake models and settings for the examiner's tests: scripted answers, no network."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel
from pydantic_ai import Agent, RunContext
from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    ToolCallPart,
    UserPromptPart,
)
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.test import TestModel
from pydantic_ai.settings import ModelSettings
from pydantic_ai.usage import RunUsage

from receipts.examiner.agents import (
    build_examiner,
    build_goal_reader,
    build_grader,
    build_questioner,
)
from receipts.examiner.schema import (
    ExamContext,
    GoalContext,
    GoalReading,
    Grade,
    GradeContext,
    Question,
    Verdict,
)
from receipts.settings import Settings
from tests.examiner.samples import make_verdict

type Step = BaseModel | ModelResponse | Exception


def make_settings(home: Path, **env: str) -> Settings:
    """Build settings that keep their files under `home`; `env` holds extra RECEIPTS_ variables."""
    return Settings.from_env({"RECEIPTS_HOME": str(home), **env})


@dataclass
class Script:
    """A fake model that plays its steps in order, repeating the last, and counts its calls."""

    steps: Sequence[Step]
    name: str = "fake-examiner"
    calls: int = 0
    instructions: str | None = None  # of the last request
    prompt: str | None = None  # the user prompt of the first request

    def model(self) -> FunctionModel:
        """Return the model that plays this script."""
        return FunctionModel(self._respond, model_name=self.name)

    def _respond(self, messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        step = self.steps[min(self.calls, len(self.steps) - 1)]
        self.calls += 1
        request = messages[-1]
        self.instructions = request.instructions if isinstance(request, ModelRequest) else None
        first = messages[0]
        if isinstance(first, ModelRequest):
            self.prompt = next(
                (str(part.content) for part in first.parts if isinstance(part, UserPromptPart)),
                None,
            )
        match step:
            case Exception():
                raise step
            case ModelResponse():
                return step
            case BaseModel():
                return ModelResponse(parts=[_tool_call(info, step)])


def _tool_call(info: AgentInfo, output: BaseModel) -> ToolCallPart:
    return ToolCallPart(info.output_tools[0].name, output.model_dump())


def make_agent(primary: Script, fallback: Script | None = None) -> Agent[ExamContext, Verdict]:
    """Build the real examiner on scripted models."""
    return build_examiner(
        primary.model(), fallback.model() if fallback else None, ModelSettings(max_tokens=1200)
    )


def make_run_context[D](deps: D) -> RunContext[D]:
    """Wrap `deps` the way pydantic-ai hands them to an output validator."""
    return RunContext(deps=deps, model=TestModel(), usage=RunUsage())


def make_questioner(
    primary: Script, fallback: Script | None = None
) -> Agent[ExamContext, Question]:
    """Build the real questioner on scripted models."""
    return build_questioner(
        primary.model(), fallback.model() if fallback else None, ModelSettings(max_tokens=1200)
    )


def make_grader(primary: Script, fallback: Script | None = None) -> Agent[GradeContext, Grade]:
    """Build the real grader on scripted models."""
    return build_grader(
        primary.model(), fallback.model() if fallback else None, ModelSettings(max_tokens=1200)
    )


def make_goal_reader(
    primary: Script, fallback: Script | None = None
) -> Agent[GoalContext, GoalReading]:
    """Build the real goal reader on scripted models."""
    return build_goal_reader(
        primary.model(), fallback.model() if fallback else None, ModelSettings(max_tokens=1200)
    )


GOOD = make_verdict("pass", level=1)
