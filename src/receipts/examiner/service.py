"""Running the examiner; nothing here raises, because receipts works without it."""

from collections.abc import Callable
from dataclasses import dataclass

from pydantic_ai import Agent

from receipts.examiner.agents import build_examiner, model_settings
from receipts.examiner.failures import describe_failure, log_failure
from receipts.examiner.faults import build_fault_models
from receipts.examiner.guard import guard_verdict
from receipts.examiner.prompts import render_exam_prompt
from receipts.examiner.schema import ExamContext, ExamOutcome, Verdict
from receipts.settings import Settings


@dataclass(frozen=True, slots=True)
class Answer[O]:
    """What one agent run gave: an output or a failure."""

    output: O | None
    model: str | None
    failure: str | None
    failed_models: tuple[str, ...] = ()
    requests: int = 0


def run_agent[D, O](
    make_agent: Callable[[], Agent[D, O]], prompt: str, deps: D, settings: Settings
) -> Answer[O]:
    """Build the agent and run it within three request timeouts; a failure becomes an answer."""
    try:
        result = make_agent().run_sync(prompt, deps=deps, timeout=settings.llm_timeout_s * 3)
    except Exception as error:  # noqa: BLE001  the boundary: any failure must degrade, not crash
        failure = describe_failure(error, settings)
        log_failure(error, failure, settings)
        return Answer(None, None, failure)
    response = result.response
    return Answer(
        output=result.output,
        model=response.model_name,
        failure=None,
        failed_models=tuple(attempt.model_name for attempt in response.failed_attempts or ()),
        requests=result.usage.requests,
    )


def examine(
    ctx: ExamContext, settings: Settings, *, agent: Agent[ExamContext, Verdict] | None = None
) -> ExamOutcome:
    """Judge the evidence; the outcome holds a verdict or the reason there is none."""
    if (variable := settings.find_missing_key()) is not None:
        return ExamOutcome(None, None, f"examiner offline: {variable} is not set")

    def make_agent() -> Agent[ExamContext, Verdict]:
        if agent is not None:
            return agent
        primary, fallback = (
            build_fault_models(settings)
            if settings.fault is not None
            else (settings.model, settings.fallback_model)
        )
        return build_examiner(primary, fallback, model_settings(settings))

    answer = run_agent(make_agent, render_exam_prompt(ctx), ctx, settings)
    if answer.output is None:
        return ExamOutcome(None, None, answer.failure)
    verdict = guard_verdict(answer.output, ctx.injection_suspected)
    return ExamOutcome(verdict, answer.model, None, answer.failed_models)
