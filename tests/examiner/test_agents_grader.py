import pytest
from pydantic_ai.exceptions import UnexpectedModelBehavior

from receipts.examiner.prompts import GRADER_INSTRUCTIONS
from tests.examiner.fakes import Script, make_grader
from tests.examiner.samples import make_grade, make_grade_context

_PASS_WITH_MISSED = make_grade("pass", missed=["what happens without it"])


def test_the_grader_fixes_a_pass_with_missed_points_after_one_retry() -> None:
    good = make_grade("partial", missed=["what happens without it"])
    primary = Script([_PASS_WITH_MISSED, good])

    result = make_grader(primary).run_sync("prompt", deps=make_grade_context())

    assert (result.output, result.usage.requests) == (good, 2)


def test_a_grade_that_never_holds_up_makes_exactly_three_requests() -> None:
    primary, fallback = Script([_PASS_WITH_MISSED]), Script([make_grade()], "fallback")

    with pytest.raises(UnexpectedModelBehavior, match=r"Exceeded maximum output retries \(2\)"):
        make_grader(primary, fallback).run_sync("prompt", deps=make_grade_context())

    assert (primary.calls, fallback.calls) == (3, 0)


def test_the_grader_runs_on_its_own_instructions() -> None:
    primary = Script([make_grade()])

    make_grader(primary).run_sync("prompt", deps=make_grade_context())

    assert primary.instructions == GRADER_INSTRUCTIONS
