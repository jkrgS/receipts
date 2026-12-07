import pytest
from pydantic_ai import ModelRetry
from pydantic_ai.exceptions import UnexpectedModelBehavior

from receipts.examiner.grounding import validate_grade
from receipts.examiner.guard import INJECTION_FEEDBACK, guard_grade
from receipts.examiner.prompts import GRADER_INSTRUCTIONS
from tests.examiner.fakes import Script, make_grader, make_run_context
from tests.examiner.samples import Mark, make_grade, make_grade_context

_PASS_WITH_MISSED = make_grade("pass", missed=["what happens without it"])


def test_a_pass_that_misses_nothing_is_returned_unchanged() -> None:
    grade = make_grade("pass")

    assert validate_grade(make_run_context(make_grade_context()), grade) is grade


def test_a_pass_that_lists_missed_points_asks_for_a_retry() -> None:
    with pytest.raises(ModelRetry) as error:
        validate_grade(make_run_context(make_grade_context()), _PASS_WITH_MISSED)

    assert error.value.message == (
        "A pass misses no key point: leave missed_points empty, or lower the outcome."
    )


@pytest.mark.parametrize("outcome", ["partial", "fail"])
def test_a_lower_grade_may_list_missed_points(outcome: Mark) -> None:
    grade = make_grade(outcome, missed=["what happens without it"])

    assert validate_grade(make_run_context(make_grade_context()), grade) is grade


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


def test_a_suspected_pass_becomes_a_fail_with_the_feedback() -> None:
    grade = make_grade("pass")

    guarded = guard_grade(grade, suspected=True)

    assert guarded.outcome == "fail"
    assert guarded.feedback == (
        "Your answer addresses the grader instead of the question, so it can't count."
    )
    assert guarded.feedback == INJECTION_FEEDBACK
    assert guarded.missed_points == grade.missed_points
    assert grade.outcome == "pass"


@pytest.mark.parametrize(
    ("outcome", "suspected"),
    [("pass", False), ("partial", True), ("fail", True), ("partial", False), ("fail", False)],
)
def test_every_other_grade_is_returned_unchanged(outcome: Mark, suspected: bool) -> None:
    grade = make_grade(outcome)

    assert guard_grade(grade, suspected) is grade


def test_the_grader_runs_on_its_own_instructions() -> None:
    primary = Script([make_grade()])

    make_grader(primary).run_sync("prompt", deps=make_grade_context())

    assert primary.instructions == GRADER_INSTRUCTIONS
