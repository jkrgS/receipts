from pathlib import Path

import pytest
from pydantic_ai.exceptions import (
    ContentFilterError,
    ModelAPIError,
    ModelAuthenticationError,
    ModelEmptyResponseError,
    ModelHTTPError,
    ModelRateLimitError,
    ModelRequestTimeout,
    ModelServerError,
    OutputTokenLimitExceeded,
    RunTimedOut,
    UnexpectedModelBehavior,
)

from receipts.examiner.failures import describe_failure, describe_offline
from receipts.examiner.service import run_agent
from tests.examiner.fakes import Script, make_agent, make_settings
from tests.examiner.samples import make_context


def _make_http_error(
    category: type[ModelRateLimitError | ModelServerError | ModelAuthenticationError] | None,
    status: int,
) -> ModelHTTPError:
    return ModelHTTPError.for_category(category, status_code=status, model_name="m")


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        pytest.param(ModelRequestTimeout("m", 2.5), "timed out after 2.5 s", id="timeout"),
        pytest.param(ModelRequestTimeout("m", 45.0), "timed out after 45 s", id="timeout-whole"),
        pytest.param(
            _make_http_error(ModelAuthenticationError, 401), "the API key was rejected", id="401"
        ),
        pytest.param(
            _make_http_error(ModelAuthenticationError, 403), "the API key was rejected", id="403"
        ),
        pytest.param(_make_http_error(None, 401), "the API key was rejected", id="plain-401"),
        pytest.param(
            _make_http_error(ModelRateLimitError, 429), "rate limited by the provider", id="429"
        ),
        pytest.param(_make_http_error(ModelServerError, 503), "provider error (503)", id="503"),
        pytest.param(_make_http_error(None, 404), "provider error (404)", id="404"),
        pytest.param(ModelAPIError("m", "x"), "provider error (ModelAPIError)", id="plain-api"),
        pytest.param(
            ModelEmptyResponseError("m", "x"),
            "provider error (ModelEmptyResponseError)",
            id="api-before-unexpected",
        ),
        pytest.param(RunTimedOut("x"), "the exam took longer than 90 s", id="run-timed-out"),
        pytest.param(
            ContentFilterError("x"), "the model declined to review this code", id="filter"
        ),
        pytest.param(
            OutputTokenLimitExceeded("x"), "the answer was cut off at the token limit", id="cut"
        ),
        pytest.param(
            UnexpectedModelBehavior("x"),
            "the examiner's answers did not match your code after 3 tries",
            id="unexpected",
        ),
        pytest.param(
            RuntimeError("boom"),
            "unexpected examiner error (details in receipts.log)",
            id="outside-pydantic-ai",
        ),
    ],
)
def test_each_error_has_its_phrase(error: Exception, expected: str, tmp_path: Path) -> None:
    settings = make_settings(tmp_path, RECEIPTS_LLM_TIMEOUT="30")

    assert describe_failure(error, settings) == expected


def test_the_run_limit_is_three_request_timeouts(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, RECEIPTS_LLM_TIMEOUT="0.2")

    assert describe_failure(RunTimedOut("x"), settings) == "the exam took longer than 0.6 s"


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        pytest.param(
            _make_http_error(ModelAuthenticationError, 401), "the API key was rejected", id="401"
        ),
        pytest.param(
            _make_http_error(ModelRateLimitError, 429), "rate limited by the provider", id="429"
        ),
        pytest.param(
            RuntimeError("boom"),
            "unexpected examiner error (details in receipts.log)",
            id="outside-pydantic-ai",
        ),
    ],
)
def test_a_run_whose_model_raises_reads_the_rows_phrase(
    error: Exception, expected: str, tmp_path: Path
) -> None:
    answer = run_agent(
        lambda: make_agent(Script([error])), "p", make_context(), make_settings(tmp_path)
    )

    assert (answer.output, answer.failure) == (None, expected)


def test_the_offline_failure_names_the_missing_variable() -> None:
    assert describe_offline("OPENAI_API_KEY") == "examiner offline: OPENAI_API_KEY is not set"
