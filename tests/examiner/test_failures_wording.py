from pathlib import Path

import pytest
from pydantic_ai.exceptions import (
    ContentFilterError,
    ModelAPIError,
    RunTimedOut,
    UnexpectedModelBehavior,
)
from pydantic_ai.messages import ModelResponse

from receipts.examiner.failures import EXAM_WORDING, GOAL_WORDING, Wording, describe_failure
from receipts.examiner.service import run_agent
from tests.examiner.fakes import Script, make_goal_reader, make_settings
from tests.examiner.samples import make_goal_context

_REFUSAL = ModelResponse(parts=[], finish_reason="content_filter")


def test_the_two_wordings_are_the_specs() -> None:
    assert Wording("the exam", "this code", "did not match your code") == EXAM_WORDING
    assert (
        Wording("reading the goal", "this goal", "named skills outside the graph") == GOAL_WORDING
    )


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (RunTimedOut("x"), "reading the goal took longer than 0.6 s"),
        (ContentFilterError("x"), "the model declined to review this goal"),
        (
            UnexpectedModelBehavior("x"),
            "the examiner's answers named skills outside the graph after 3 tries",
        ),
    ],
)
def test_describe_failure_reads_the_three_rows_with_the_goal_wording(
    error: Exception, expected: str, tmp_path: Path
) -> None:
    settings = make_settings(tmp_path, RECEIPTS_LLM_TIMEOUT="0.2")

    assert describe_failure(error, settings, wording=GOAL_WORDING) == expected


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (RunTimedOut("x"), "the exam took longer than 0.6 s"),
        (ContentFilterError("x"), "the model declined to review this code"),
        (
            UnexpectedModelBehavior("x"),
            "the examiner's answers did not match your code after 3 tries",
        ),
    ],
)
def test_describe_failure_reads_every_row_as_before_by_default(
    error: Exception, expected: str, tmp_path: Path
) -> None:
    settings = make_settings(tmp_path, RECEIPTS_LLM_TIMEOUT="0.2")

    assert describe_failure(error, settings) == expected
    assert describe_failure(error, settings, wording=EXAM_WORDING) == expected


def test_each_attempt_of_a_group_is_read_with_the_same_wording(tmp_path: Path) -> None:
    primary = Script([ContentFilterError("x")], "first")
    fallback = Script([ModelAPIError("second", "down")], "second")

    answer = run_agent(
        lambda: make_goal_reader(primary, fallback),
        "p",
        make_goal_context(),
        make_settings(tmp_path),
        wording=GOAL_WORDING,
    )

    assert answer.failure == (
        "both models failed: first: the model declined to review this goal; "
        "second: provider error (ModelAPIError)"
    )


def test_a_refusal_with_no_fallback_is_declined_for_this_goal(tmp_path: Path) -> None:
    answer = run_agent(
        lambda: make_goal_reader(Script([_REFUSAL])),
        "p",
        make_goal_context(),
        make_settings(tmp_path),
        wording=GOAL_WORDING,
    )

    assert answer.failure == "the model declined to review this goal"
