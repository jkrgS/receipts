import pytest
from pydantic_ai import ModelRetry
from pydantic_ai.exceptions import UnexpectedModelBehavior

from receipts.examiner.grounding import validate_question
from receipts.examiner.prompts import QUESTIONER_INSTRUCTIONS
from tests.examiner.fakes import Script, make_questioner, make_run_context
from tests.examiner.samples import make_citation, make_context, make_excerpt, make_question

_GOOD = make_question()
_UNGROUNDED = make_question(make_citation(999))
_FOCUS_NOT_WRITTEN = make_context(make_excerpt(added=frozenset({2})))


def test_a_focus_on_a_quoted_line_they_wrote_is_returned_unchanged() -> None:
    assert validate_question(make_run_context(make_context()), _GOOD) is _GOOD


def test_a_focus_outside_the_evidence_asks_for_a_retry_naming_the_problem() -> None:
    with pytest.raises(ModelRetry) as error:
        validate_question(make_run_context(make_context()), _UNGROUNDED)

    assert error.value.message == (
        "Your focus must quote a numbered line they wrote, exactly: "
        "app/util.py:999 is not in the evidence"
    )


def test_a_focus_whose_quote_the_line_does_not_hold_is_named() -> None:
    question = make_question(make_citation(2, "return a - b"))

    with pytest.raises(ModelRetry) as error:
        validate_question(make_run_context(make_context()), question)

    assert error.value.message.endswith("app/util.py:2 does not contain 'return a - b'")


def test_a_focus_on_a_context_line_is_not_a_line_they_wrote() -> None:
    question = make_question(make_citation(1, "def add"))

    with pytest.raises(ModelRetry) as error:
        validate_question(make_run_context(_FOCUS_NOT_WRITTEN), question)

    assert error.value.message == (
        "Your focus must quote a numbered line they wrote, exactly: "
        "app/util.py:1 is not a line they wrote"
    )


def test_a_wrong_quote_on_a_context_line_reports_both_problems_in_order() -> None:
    question = make_question(make_citation(1, "def sub"))

    with pytest.raises(ModelRetry) as error:
        validate_question(make_run_context(_FOCUS_NOT_WRITTEN), question)

    assert error.value.message.endswith(
        "app/util.py:1 does not contain 'def sub'; app/util.py:1 is not a line they wrote"
    )


def test_a_line_outside_the_evidence_is_not_also_called_a_line_they_did_not_write() -> None:
    with pytest.raises(ModelRetry) as error:
        validate_question(make_run_context(_FOCUS_NOT_WRITTEN), _UNGROUNDED)

    assert error.value.message == (
        "Your focus must quote a numbered line they wrote, exactly: "
        "app/util.py:999 is not in the evidence"
    )


def test_the_added_lines_of_the_excerpt_that_holds_the_line_decide() -> None:
    other = make_excerpt("b.py", added=frozenset())
    ctx = make_context(other, make_excerpt())

    assert validate_question(make_run_context(ctx), _GOOD) is _GOOD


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
