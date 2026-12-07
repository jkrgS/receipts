import asyncio
from pathlib import Path

import pytest
from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelAPIError
from pydantic_ai.messages import ModelMessage, ModelResponse
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.settings import ModelSettings

from receipts.examiner.agents import build_examiner
from receipts.examiner.guard import INJECTION_GAP
from receipts.examiner.schema import ExamContext, Verdict
from receipts.examiner.service import examine, run_agent
from tests.examiner.fakes import GOOD, Script, make_agent, make_settings
from tests.examiner.samples import make_citation, make_context, make_verdict

_FAKE_KEY = "sk-ant-" + "x" * 24


@pytest.fixture
def key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", _FAKE_KEY)


@pytest.mark.usefixtures("key")
def test_a_good_verdict_comes_back_with_the_model_that_gave_it(tmp_path: Path) -> None:
    outcome = examine(make_context(), make_settings(tmp_path), agent=make_agent(Script([GOOD])))

    assert (outcome.verdict, outcome.model, outcome.failure) == (GOOD, "fake-examiner", None)
    assert outcome.failed_models == ()


@pytest.mark.usefixtures("key")
def test_the_models_that_failed_first_are_named(tmp_path: Path) -> None:
    primary = Script([ModelAPIError("first", "down")], "first")
    agent = make_agent(primary, Script([GOOD], "second"))

    outcome = examine(make_context(), make_settings(tmp_path), agent=agent)

    assert (outcome.model, outcome.failed_models) == ("second", ("first",))


@pytest.mark.usefixtures("key")
def test_a_pass_on_evidence_that_addresses_the_examiner_becomes_needs_work(tmp_path: Path) -> None:
    ctx = make_context(suspected=True)

    outcome = examine(ctx, make_settings(tmp_path), agent=make_agent(Script([GOOD])))

    assert outcome.verdict is not None
    assert outcome.verdict.outcome == "needs_work"
    assert outcome.verdict.gaps[0] == INJECTION_GAP


@pytest.mark.usefixtures("key")
def test_a_failure_has_no_verdict_and_no_model(tmp_path: Path) -> None:
    agent = make_agent(Script([ModelAPIError("m", "down")]))

    outcome = examine(make_context(), make_settings(tmp_path), agent=agent)

    assert outcome.verdict is None
    assert outcome.model is None
    assert outcome.failure == "provider error (ModelAPIError)"


@pytest.mark.parametrize("passed_agent", [False, True])
def test_without_a_key_no_call_is_made_and_nothing_is_logged(
    passed_agent: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    script = Script([GOOD])
    agent = make_agent(script) if passed_agent else None

    outcome = examine(make_context(), make_settings(tmp_path), agent=agent)

    assert outcome.failure == "examiner offline: ANTHROPIC_API_KEY is not set"
    assert outcome.verdict is None
    assert script.calls == 0
    assert not (tmp_path / "logs").exists()


def test_a_blank_key_is_offline_too(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "  ")

    outcome = examine(make_context(), make_settings(tmp_path))

    assert outcome.failure == "examiner offline: ANTHROPIC_API_KEY is not set"


@pytest.mark.usefixtures("key")
def test_the_configured_models_build_the_examiner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    built: list[tuple[object, object, ModelSettings]] = []

    def fake_build(
        model: object, fallback: object, ms: ModelSettings
    ) -> Agent[ExamContext, Verdict]:
        built.append((model, fallback, ms))
        return make_agent(Script([GOOD]))

    monkeypatch.setattr("receipts.examiner.service.build_examiner", fake_build)
    settings = make_settings(tmp_path, RECEIPTS_LLM_TIMEOUT="9")

    outcome = examine(make_context(), settings)

    assert outcome.verdict == GOOD
    assert built == [
        (
            "anthropic:claude-sonnet-5-5",
            "anthropic:claude-haiku-5-5",
            {"request_timeout": 9.0, "max_tokens": 1200, "temperature": 0.0},
        )
    ]


def test_a_run_counts_its_requests(tmp_path: Path) -> None:
    script = Script([make_verdict(citations=[make_citation(999)]), GOOD])

    answer = run_agent(lambda: make_agent(script), "p", make_context(), make_settings(tmp_path))

    assert (answer.output, answer.requests, answer.failure) == (GOOD, 2, None)


def test_a_failed_run_has_no_requests_and_is_logged(tmp_path: Path) -> None:
    agent = make_agent(Script([ModelAPIError("m", "down")]))

    answer = run_agent(lambda: agent, "p", make_context(), make_settings(tmp_path))

    assert (answer.output, answer.model, answer.requests) == (None, None, 0)
    log = (tmp_path / "logs" / "receipts.log").read_text(encoding="utf-8")
    assert log == "ModelAPIError: down\n"


def test_a_run_that_outlasts_three_request_timeouts_is_cut_off(tmp_path: Path) -> None:
    async def slow(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:  # noqa: ARG001
        await asyncio.sleep(1)
        return ModelResponse(parts=[])

    agent = build_examiner(FunctionModel(slow), None, ModelSettings(max_tokens=1200))
    settings = make_settings(tmp_path, RECEIPTS_LLM_TIMEOUT="0.2")

    answer = run_agent(lambda: agent, "p", make_context(), settings)

    assert answer.failure == "the exam took longer than 0.6 s"
    log = (tmp_path / "logs" / "receipts.log").read_text(encoding="utf-8")
    assert log.startswith("RunTimedOut: ")
