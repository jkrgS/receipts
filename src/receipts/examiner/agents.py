"""The agents: typed output, a grounding check, and a fallback model."""

import pydantic_ai
from pydantic_ai import Agent
from pydantic_ai.capabilities import ModelFallback
from pydantic_ai.models import Model
from pydantic_ai.settings import ModelSettings

from receipts.examiner.grounding import (
    validate_goal,
    validate_grade,
    validate_question,
    validate_verdict,
)
from receipts.examiner.prompts import (
    EXAMINER_INSTRUCTIONS,
    GOAL_READER_INSTRUCTIONS,
    GRADER_INSTRUCTIONS,
    QUESTIONER_INSTRUCTIONS,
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

# pydantic-ai prints a banner on its first run when stderr is a terminal; no screen should show it.
pydantic_ai.BANNER_ENABLED = False


def model_settings(settings: Settings) -> ModelSettings:
    """Return the request settings every agent runs with."""
    return ModelSettings(request_timeout=settings.llm_timeout_s, max_tokens=1200)


def _build_agent[D, O](
    model: Model | str,
    fallback: Model | str | None,
    ms: ModelSettings,
    *,
    output_type: type[O],
    deps_type: type[D],
    instructions: str,
) -> Agent[D, O]:
    """Build an agent with three tries in all, then it fails."""
    return Agent(
        model,
        output_type=output_type,
        deps_type=deps_type,
        instructions=instructions,
        retries={"output": 2},
        model_settings=ms,
        capabilities=[] if fallback is None else [ModelFallback(fallback)],
    )


def build_examiner(
    model: Model | str, fallback: Model | str | None, ms: ModelSettings
) -> Agent[ExamContext, Verdict]:
    """Build the agent that judges a receipt's evidence."""
    agent = _build_agent(
        model,
        fallback,
        ms,
        output_type=Verdict,
        deps_type=ExamContext,
        instructions=EXAMINER_INSTRUCTIONS,
    )
    agent.output_validator(validate_verdict)
    return agent


def build_questioner(
    model: Model | str, fallback: Model | str | None, ms: ModelSettings
) -> Agent[ExamContext, Question]:
    """Build the agent that asks about a line the developer wrote."""
    agent = _build_agent(
        model,
        fallback,
        ms,
        output_type=Question,
        deps_type=ExamContext,
        instructions=QUESTIONER_INSTRUCTIONS,
    )
    agent.output_validator(validate_question)
    return agent


def build_grader(
    model: Model | str, fallback: Model | str | None, ms: ModelSettings
) -> Agent[GradeContext, Grade]:
    """Build the agent that grades an answer against the question's key points."""
    agent = _build_agent(
        model,
        fallback,
        ms,
        output_type=Grade,
        deps_type=GradeContext,
        instructions=GRADER_INSTRUCTIONS,
    )
    agent.output_validator(validate_grade)
    return agent


def build_goal_reader(
    model: Model | str, fallback: Model | str | None, ms: ModelSettings
) -> Agent[GoalContext, GoalReading]:
    """Build the agent that reads a goal in the learner's own words onto the graph's skills."""
    agent = _build_agent(
        model,
        fallback,
        ms,
        output_type=GoalReading,
        deps_type=GoalContext,
        instructions=GOAL_READER_INSTRUCTIONS,
    )
    agent.output_validator(validate_goal)
    return agent
