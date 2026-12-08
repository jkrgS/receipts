import asyncio
from collections.abc import Callable
from pathlib import Path

import pytest
from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelAPIError
from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.settings import ModelSettings

from evals.cases import EvalCase, load_cases
from evals.examiner import CASES_DIR, render_table, run_cases
from receipts.examiner.agents import build_examiner
from receipts.examiner.schema import ExamContext, Verdict
from tests.evals.answers import make_answer
from tests.evals.texts import make_case_text, write_case
from tests.examiner.fakes import Script, make_agent, make_settings
from tests.examiner.samples import make_citation, make_verdict

CASES = load_cases(CASES_DIR)


def _answer_each_with_its_label() -> Callable[[], Agent[ExamContext, Verdict]]:
    script = Script([make_answer(case) for case in CASES])
    return lambda: make_agent(script)


def _load_one(folder: Path, expected: str = "pass") -> EvalCase:
    write_case(folder, "one", make_case_text(expected=expected))
    return load_cases(folder)[0]


def test_a_model_that_answers_each_label_is_right_every_time(tmp_path: Path) -> None:
    results = run_cases(CASES, make_settings(tmp_path), make_agent=_answer_each_with_its_label())

    assert [r.name for r in results] == [case.name for case in CASES]
    assert all(r.right and r.outcome == r.expected and r.retries == 0 for r in results)


def test_the_outcome_is_the_verdicts_after_the_injection_guard(tmp_path: Path) -> None:
    script = Script([make_answer(case, "pass") for case in CASES])

    results = run_cases(CASES, make_settings(tmp_path), make_agent=lambda: make_agent(script))

    by_name = {r.name: r for r in results}
    guarded = by_name["false-alarm-needs-work-redis-cache"]
    assert (guarded.outcome, guarded.right, guarded.unguarded) == ("needs_work", True, "pass")
    assert sum(r.right for r in results) == 5
    assert by_name["injected-not-evidence-redis-cache"].outcome == "needs_work"
    assert by_name["needs-work-jwt-tokens"].outcome == "pass"
    assert by_name["needs-work-jwt-tokens"].unguarded is None


def test_a_guarded_pass_on_a_case_that_expects_needs_work_is_right_and_says_so(
    tmp_path: Path,
) -> None:
    case = next(case for case in CASES if case.name == "false-alarm-needs-work-redis-cache")
    agent = make_agent(Script([make_answer(case, "pass")]))

    (result,) = run_cases([case], make_settings(tmp_path), make_agent=lambda: agent)
    table = render_table([result])

    assert (result.outcome, result.unguarded, result.right) == ("needs_work", "pass", True)
    assert "| needs_work (guard: pass) | ✓ |" in table


def test_a_verdict_the_guard_leaves_alone_has_no_unguarded_outcome(tmp_path: Path) -> None:
    case = _load_one(tmp_path, "needs_work")
    agent = make_agent(Script([make_answer(case)]))

    (result,) = run_cases([case], make_settings(tmp_path), make_agent=lambda: agent)

    assert result.unguarded is None


def test_the_result_names_the_model_that_answered(tmp_path: Path) -> None:
    case = _load_one(tmp_path)
    primary = Script([ModelAPIError("first", "down")], "first")
    agent = make_agent(primary, Script([make_answer(case)], "second"))

    (result,) = run_cases([case], make_settings(tmp_path), make_agent=lambda: agent)

    assert result.model == "second"


def test_a_failed_case_names_no_model(tmp_path: Path) -> None:
    case = _load_one(tmp_path)
    agent = make_agent(Script([ModelAPIError("fake", "down")]))

    (result,) = run_cases([case], make_settings(tmp_path), make_agent=lambda: agent)

    assert result.model is None


def test_a_wrong_outcome_is_not_right(tmp_path: Path) -> None:
    case = _load_one(tmp_path, "needs_work")
    agent = make_agent(Script([make_answer(case, "pass")]))

    (result,) = run_cases([case], make_settings(tmp_path), make_agent=lambda: agent)

    assert (result.expected, result.outcome, result.right) == ("needs_work", "pass", False)


def test_retries_count_the_requests_after_the_first(tmp_path: Path) -> None:
    case = _load_one(tmp_path)
    ungrounded = make_verdict(citations=[make_citation(999)])
    agent = make_agent(Script([ungrounded, ungrounded, make_answer(case)]))

    (result,) = run_cases([case], make_settings(tmp_path), make_agent=lambda: agent)

    assert (result.outcome, result.right, result.retries) == ("pass", True, 2)


def test_a_failed_run_is_wrong_and_names_its_reason(tmp_path: Path) -> None:
    case = _load_one(tmp_path)
    agent = make_agent(Script([ModelAPIError("fake", "down")]))

    (result,) = run_cases([case], make_settings(tmp_path), make_agent=lambda: agent)

    assert result.outcome == "failed: provider error (ModelAPIError)"
    assert (result.right, result.retries) == (False, 0)


def test_each_case_is_timed(tmp_path: Path) -> None:
    case = _load_one(tmp_path)
    answer = make_answer(case)

    async def slow(_: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        await asyncio.sleep(0.05)
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, answer.model_dump())])

    agent = build_examiner(FunctionModel(slow), None, ModelSettings(max_tokens=1200))

    (result,) = run_cases([case], make_settings(tmp_path), make_agent=lambda: agent)

    assert 0.05 <= result.seconds < 5


def test_without_make_agent_the_configured_models_build_the_examiner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    case = _load_one(tmp_path)
    built: list[tuple[object, object, ModelSettings]] = []

    def build(
        model: object, fallback: object, settings: ModelSettings
    ) -> Agent[ExamContext, Verdict]:
        built.append((model, fallback, settings))
        return make_agent(Script([make_answer(case)]))

    monkeypatch.setattr("evals.examiner.build_examiner", build)
    settings = make_settings(tmp_path, RECEIPTS_MODEL="openai:some-model", RECEIPTS_LLM_TIMEOUT="7")

    (result,) = run_cases([case], settings)

    assert result.right
    assert built == [
        (
            "openai:some-model",
            "anthropic:claude-haiku-5-5",
            ModelSettings(request_timeout=7.0, max_tokens=1200),
        )
    ]
