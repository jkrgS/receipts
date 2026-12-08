import pytest
from pydantic_ai.exceptions import UnexpectedModelBehavior

from receipts.examiner.prompts import GOAL_READER_INSTRUCTIONS
from tests.examiner.fakes import Script, make_goal_reader
from tests.examiner.samples import make_goal_context, make_goal_reading

_GOOD = make_goal_reading()
_UNKNOWN = make_goal_reading("Cobol")


def test_the_reader_fixes_an_unknown_name_after_one_retry() -> None:
    primary = Script([_UNKNOWN, _GOOD])

    result = make_goal_reader(primary).run_sync("prompt", deps=make_goal_context())

    assert (result.output, result.usage.requests) == (_GOOD, 2)


def test_a_reading_that_never_holds_up_makes_exactly_three_requests() -> None:
    primary, fallback = Script([_UNKNOWN]), Script([_GOOD], "fallback")

    with pytest.raises(UnexpectedModelBehavior, match=r"Exceeded maximum output retries \(2\)"):
        make_goal_reader(primary, fallback).run_sync("prompt", deps=make_goal_context())

    assert (primary.calls, fallback.calls) == (3, 0)


def test_the_reader_runs_on_its_own_instructions() -> None:
    primary = Script([_GOOD])

    make_goal_reader(primary).run_sync("prompt", deps=make_goal_context())

    assert primary.instructions == GOAL_READER_INSTRUCTIONS
