from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from pydantic_ai.exceptions import (
    FallbackExceptionGroup,
    ModelAPIError,
    ModelAuthenticationError,
    ModelHTTPError,
)
from pydantic_ai.messages import ModelRequestAttempt, ModelResponse, TextPart

from receipts.examiner.failures import describe_failure
from receipts.examiner.service import run_agent
from tests.examiner.fakes import GOOD, Script, Step, make_agent, make_settings
from tests.examiner.samples import make_context

_REJECTED = "its answer was rejected (refused, empty or cut off)"
_REFUSAL = ModelResponse(parts=[], finish_reason="content_filter")
_KEY = ModelHTTPError.for_category(
    ModelAuthenticationError, status_code=401, model_name="m", body="no"
)


def _get_failure(primary: Script, fallback: Script, home: Path) -> str | None:
    answer = run_agent(
        lambda: make_agent(primary, fallback), "p", make_context(), make_settings(home)
    )
    assert answer.output is None
    return answer.failure


def test_a_group_reads_each_models_reason_in_attempt_order(tmp_path: Path) -> None:
    primary = Script([_REFUSAL], "first")
    fallback = Script([ModelAPIError("second", "down")], "second")

    assert _get_failure(primary, fallback, tmp_path) == (
        f"both models failed: first: {_REJECTED}; second: provider error (ModelAPIError)"
    )


def test_a_group_pairs_errors_with_the_attempts_that_raised(tmp_path: Path) -> None:
    primary = Script([ModelAPIError("first", "down")], "first")
    fallback = Script([_REFUSAL], "second")

    assert _get_failure(primary, fallback, tmp_path) == (
        f"both models failed: first: provider error (ModelAPIError); second: {_REJECTED}"
    )


def test_a_wrong_key_names_the_rejection_twice(tmp_path: Path) -> None:
    primary, fallback = Script([_KEY], "first"), Script([_KEY], "second")

    assert _get_failure(primary, fallback, tmp_path) == (
        "both models failed: first: the API key was rejected; second: the API key was rejected"
    )


def test_a_refusal_with_no_fallback_is_declined(tmp_path: Path) -> None:
    answer = run_agent(
        lambda: make_agent(Script([_REFUSAL])), "p", make_context(), make_settings(tmp_path)
    )

    assert answer.failure == "the model declined to review this code"


def test_a_cut_off_answer_with_no_fallback_names_the_token_limit(tmp_path: Path) -> None:
    cut = ModelResponse(parts=[TextPart("{")], finish_reason="length")

    answer = run_agent(
        lambda: make_agent(Script([cut])), "p", make_context(), make_settings(tmp_path)
    )

    assert answer.failure == "the answer was cut off at the token limit"


def test_a_fallback_that_answers_leaves_no_failure(tmp_path: Path) -> None:
    answer = run_agent(
        lambda: make_agent(Script([_REFUSAL], "first"), Script([GOOD], "second")),
        "p",
        make_context(),
        make_settings(tmp_path),
    )

    assert (answer.failure, answer.model, answer.failed_models) == (None, "second", ("first",))


@pytest.mark.parametrize("fallback_step", [_KEY, _REFUSAL], ids=["error", "refusal"])
def test_two_failures_are_two_reasons(fallback_step: Step, tmp_path: Path) -> None:
    failure = _get_failure(Script([_KEY], "a"), Script([fallback_step], "b"), tmp_path)

    assert failure is not None
    assert failure.startswith("both models failed: a: ")
    assert failure.count("; ") == 1


class ResponseRejected(Exception):  # noqa: N818  pydantic-ai's private class has this name
    """Stands for the private rejection pydantic-ai puts in a group, which the text skips."""


def test_an_attempt_without_a_matching_error_reads_as_unexpected(tmp_path: Path) -> None:
    attempt = ModelRequestAttempt(
        model_name="m", outcome="error", timestamp=datetime.now(UTC), duration=timedelta(0)
    )
    group = FallbackExceptionGroup("all failed", [ResponseRejected()])
    group.attempts = [attempt]

    assert describe_failure(group, make_settings(tmp_path)) == (
        "both models failed: m: unexpected examiner error"
    )
