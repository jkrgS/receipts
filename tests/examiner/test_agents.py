import importlib
from pathlib import Path

import pydantic_ai
import pytest
from pydantic_ai.exceptions import ModelAPIError, UnexpectedModelBehavior
from pydantic_ai.messages import ModelResponse, TextPart

from receipts.examiner import agents
from receipts.examiner.agents import model_settings
from tests.examiner.fakes import GOOD, Script, Step, make_agent, make_settings
from tests.examiner.samples import make_citation, make_context, make_verdict

_UNGROUNDED = make_verdict(citations=[make_citation(999)])
_TOO_LOW = make_verdict("pass", level=0)
_TEXT = ModelResponse(parts=[TextPart("I can't judge this code.")])


def test_the_request_settings_follow_the_timeout(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, RECEIPTS_LLM_TIMEOUT="7")

    assert model_settings(settings) == {"request_timeout": 7.0, "max_tokens": 1200}


def test_the_request_settings_hold_no_sampling_parameter(tmp_path: Path) -> None:
    # The default models reject them, so pydantic-ai drops them and warns on every request.
    settings = model_settings(make_settings(tmp_path))

    assert {"temperature", "top_p", "top_k"}.isdisjoint(settings)


def test_importing_the_agents_turns_the_banner_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pydantic_ai, "BANNER_ENABLED", True)

    importlib.reload(agents)

    assert pydantic_ai.BANNER_ENABLED is False


def test_a_grounded_verdict_is_the_output() -> None:
    primary = Script([GOOD])

    result = make_agent(primary).run_sync("prompt", deps=make_context())

    assert result.output == GOOD
    assert result.response.model_name == "fake-examiner"
    assert result.usage.requests == 1


def test_a_citation_that_is_wrong_once_is_fixed_after_one_retry() -> None:
    primary = Script([_UNGROUNDED, GOOD])

    result = make_agent(primary).run_sync("prompt", deps=make_context())

    assert result.output == GOOD
    assert result.usage.requests == 2


def test_a_pass_below_the_steps_level_is_retried() -> None:
    primary = Script([_TOO_LOW, GOOD])

    result = make_agent(primary).run_sync("prompt", deps=make_context(level=1))

    assert result.output == GOOD
    assert primary.calls == 2


@pytest.mark.parametrize(
    "answer", [_UNGROUNDED, _TOO_LOW, _TEXT], ids=["citation", "level", "text"]
)
def test_answers_that_always_fail_validation_make_exactly_three_requests(
    answer: Step,
) -> None:
    primary, fallback = Script([answer]), Script([GOOD], "fallback")

    with pytest.raises(UnexpectedModelBehavior, match=r"Exceeded maximum output retries \(2\)"):
        make_agent(primary, fallback).run_sync("prompt", deps=make_context())

    assert (primary.calls, fallback.calls) == (3, 0)


def test_the_fallback_answers_when_the_primary_raises() -> None:
    primary = Script([ModelAPIError("primary", "down")], "primary")
    fallback = Script([GOOD], "fallback")

    result = make_agent(primary, fallback).run_sync("prompt", deps=make_context())

    assert result.output == GOOD
    assert result.response.model_name == "fallback"
    assert [a.model_name for a in result.response.failed_attempts or ()] == ["primary"]


def test_the_primary_that_refuses_is_named_in_failed_attempts() -> None:
    refusal = ModelResponse(parts=[], finish_reason="content_filter")
    primary, fallback = Script([refusal], "primary"), Script([GOOD], "fallback")

    result = make_agent(primary, fallback).run_sync("prompt", deps=make_context())

    assert result.response.model_name == "fallback"
    assert [a.model_name for a in result.response.failed_attempts or ()] == ["primary"]


def test_nothing_failed_leaves_no_failed_attempts() -> None:
    result = make_agent(Script([GOOD])).run_sync("prompt", deps=make_context())

    assert not result.response.failed_attempts
