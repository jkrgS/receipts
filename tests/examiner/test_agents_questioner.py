import pytest
from pydantic_ai.exceptions import UnexpectedModelBehavior

from receipts.examiner.prompts import QUESTIONER_INSTRUCTIONS
from tests.examiner.fakes import Script, make_questioner
from tests.examiner.samples import make_citation, make_context, make_excerpt, make_question

_GOOD = make_question()
_UNGROUNDED = make_question(make_citation(999))
_FOCUS_NOT_WRITTEN = make_context(make_excerpt(added=frozenset({2})))


def test_the_questioner_returns_a_grounded_question() -> None:
    primary = Script([_GOOD])

    result = make_questioner(primary).run_sync("prompt", deps=make_context())

    assert (result.output, result.usage.requests) == (_GOOD, 1)


def test_an_ungrounded_focus_is_fixed_after_one_retry() -> None:
    primary = Script([_UNGROUNDED, _GOOD])

    result = make_questioner(primary).run_sync("prompt", deps=make_context())

    assert (result.output, result.usage.requests) == (_GOOD, 2)


def test_a_focus_on_a_line_they_did_not_write_is_retried() -> None:
    primary = Script([make_question(make_citation(1, "def add")), _GOOD])

    result = make_questioner(primary).run_sync("prompt", deps=_FOCUS_NOT_WRITTEN)

    assert (result.output, primary.calls) == (_GOOD, 2)


def test_a_focus_that_never_holds_up_makes_exactly_three_requests() -> None:
    primary, fallback = Script([_UNGROUNDED]), Script([_GOOD], "fallback")

    with pytest.raises(UnexpectedModelBehavior, match=r"Exceeded maximum output retries \(2\)"):
        make_questioner(primary, fallback).run_sync("prompt", deps=make_context())

    assert (primary.calls, fallback.calls) == (3, 0)


def test_the_questioner_runs_on_its_own_instructions() -> None:
    primary = Script([_GOOD])

    make_questioner(primary).run_sync("prompt", deps=make_context())

    assert primary.instructions == QUESTIONER_INSTRUCTIONS
