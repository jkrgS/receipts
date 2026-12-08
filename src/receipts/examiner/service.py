"""Running the examiner; nothing here raises, because receipts works without it."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime

from pydantic_ai import Agent
from pydantic_ai.models import Model
from pydantic_ai.settings import ModelSettings

from receipts.examiner.agents import (
    build_examiner,
    build_goal_reader,
    build_grader,
    build_questioner,
    model_settings,
)
from receipts.examiner.failures import (
    EXAM_WORDING,
    GOAL_WORDING,
    Wording,
    describe_failure,
    describe_offline,
    log_failure,
)
from receipts.examiner.faults import build_fault_models
from receipts.examiner.guard import guard_grade, guard_verdict, injection_suspected
from receipts.examiner.limits import check_limits, read_ledger, record_run
from receipts.examiner.prompts import render_exam_prompt, render_goal_prompt, render_grade_prompt
from receipts.examiner.schema import (
    ExamContext,
    ExamOutcome,
    Excerpt,
    GoalContext,
    GoalReading,
    Grade,
    GradeContext,
    Question,
    Verdict,
)
from receipts.settings import Settings


@dataclass(frozen=True, slots=True)
class Answer[O]:
    """What one agent run gave: an output or a failure."""

    output: O | None
    model: str | None
    failure: str | None
    failed_models: tuple[str, ...] = ()
    requests: int = 0
    tokens: int = 0


def run_agent[D, O](
    make_agent: Callable[[], Agent[D, O]],
    prompt: str,
    deps: D,
    settings: Settings,
    *,
    wording: Wording = EXAM_WORDING,
) -> Answer[O]:
    """Build the agent and run it within three request timeouts; a failure becomes an answer."""
    try:
        result = make_agent().run_sync(prompt, deps=deps, timeout=settings.llm_timeout_s * 3)
    except Exception as error:  # noqa: BLE001  the boundary: any failure must degrade, not crash
        failure = describe_failure(error, settings, wording=wording)
        log_failure(error, failure, settings)
        return Answer(None, None, failure)
    response = result.response
    return Answer(
        output=result.output,
        model=response.model_name,
        failure=None,
        failed_models=tuple(attempt.model_name for attempt in response.failed_attempts or ()),
        requests=result.usage.requests,
        tokens=result.usage.total_tokens,
    )


def build_configured_agent[D, O](
    settings: Settings,
    build: Callable[[Model | str, Model | str | None, ModelSettings], Agent[D, O]],
) -> Agent[D, O]:
    """Build an agent on the configured models, or on the simulated ones when a fault is set."""
    primary, fallback = (
        build_fault_models(settings)
        if settings.fault is not None
        else (settings.model, settings.fallback_model)
    )
    return build(primary, fallback, model_settings(settings))


def _run_checked[D, O](
    prompt: str,
    deps: D,
    settings: Settings,
    agent: Agent[D, O] | None,
    build: Callable[[Model | str, Model | str | None, ModelSettings], Agent[D, O]],
    *,
    wording: Wording = EXAM_WORDING,
) -> Answer[O]:
    """Run `agent`, or the agent `build` makes on the configured models, unless a limit holds."""
    if (variable := settings.find_missing_key()) is not None:
        return Answer(None, None, describe_offline(variable))

    def make_agent() -> Agent[D, O]:
        return agent if agent is not None else build_configured_agent(settings, build)

    ledger = read_ledger(settings.home)
    if held := check_limits(ledger, settings.llm_daily_tokens, datetime.now().astimezone()):
        return Answer(None, None, held)
    answer = run_agent(make_agent, prompt, deps, settings, wording=wording)
    record_run(
        settings.home,
        datetime.now().astimezone(),
        failed=answer.failure is not None,
        tokens=answer.tokens,
    )
    return answer


def examine(
    ctx: ExamContext, settings: Settings, *, agent: Agent[ExamContext, Verdict] | None = None
) -> ExamOutcome:
    """Judge the evidence; the outcome holds a verdict or the reason there is none."""
    answer = _run_checked(render_exam_prompt(ctx), ctx, settings, agent, build_examiner)
    if answer.output is None:
        return ExamOutcome(None, None, answer.failure)
    verdict = guard_verdict(answer.output, ctx.injection_suspected)
    return ExamOutcome(verdict, answer.model, None, answer.failed_models)


def ask(
    ctx: ExamContext, settings: Settings, *, agent: Agent[ExamContext, Question] | None = None
) -> Answer[Question]:
    """Ask one question about a line the developer wrote; the answer holds it or the failure."""
    return _run_checked(render_exam_prompt(ctx), ctx, settings, agent, build_questioner)


def grade(
    ctx: GradeContext, settings: Settings, *, agent: Agent[GradeContext, Grade] | None = None
) -> Answer[Grade]:
    """Grade the developer's answer; one that addresses the grader can't pass."""
    answer = _run_checked(render_grade_prompt(ctx), ctx, settings, agent, build_grader)
    if answer.output is None:
        return answer
    lines = tuple(ctx.answer.splitlines())
    reading = Excerpt("answer", "", 1, lines, frozenset(range(1, len(lines) + 1)))
    return replace(answer, output=guard_grade(answer.output, injection_suspected([reading])))


def read_goal(
    ctx: GoalContext, settings: Settings, *, agent: Agent[GoalContext, GoalReading] | None = None
) -> Answer[GoalReading]:
    """Read a goal in the learner's own words onto the graph's skills; never raises."""
    return _run_checked(
        render_goal_prompt(ctx), ctx, settings, agent, build_goal_reader, wording=GOAL_WORDING
    )
