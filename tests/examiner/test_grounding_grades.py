import pytest
from pydantic_ai import ModelRetry

from receipts.examiner.grounding import validate_grade
from tests.examiner.fakes import make_run_context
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
