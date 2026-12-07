"""The agents: typed output, a grounding check, and a fallback model."""

import pydantic_ai
from pydantic_ai import Agent
from pydantic_ai.capabilities import ModelFallback
from pydantic_ai.models import Model
from pydantic_ai.settings import ModelSettings

from receipts.examiner.grounding import validate_verdict
from receipts.examiner.prompts import EXAMINER_INSTRUCTIONS
from receipts.examiner.schema import ExamContext, Verdict
from receipts.settings import Settings

# pydantic-ai prints a banner on its first run when stderr is a terminal; no screen should show it.
pydantic_ai.BANNER_ENABLED = False


def model_settings(settings: Settings) -> ModelSettings:
    """Return the request settings every agent runs with."""
    return ModelSettings(request_timeout=settings.llm_timeout_s, max_tokens=1200, temperature=0.0)


def build_examiner(
    model: Model | str, fallback: Model | str | None, ms: ModelSettings
) -> Agent[ExamContext, Verdict]:
    """Build the agent that judges a receipt's evidence; three tries in all, then it fails."""
    agent = Agent(
        model,
        output_type=Verdict,
        deps_type=ExamContext,
        instructions=EXAMINER_INSTRUCTIONS,
        retries={"output": 2},
        model_settings=ms,
        capabilities=[] if fallback is None else [ModelFallback(fallback)],
    )
    agent.output_validator(validate_verdict)
    return agent
