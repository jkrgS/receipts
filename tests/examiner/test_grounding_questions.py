import pytest
from pydantic_ai import ModelRetry

from receipts.examiner.grounding import validate_question
from tests.examiner.fakes import make_run_context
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


def test_a_wrong_quote_on_a_context_line_cites_no_excerpt_so_only_the_quote_is_named() -> None:
    question = make_question(make_citation(1, "def sub"))

    with pytest.raises(ModelRetry) as error:
        validate_question(make_run_context(_FOCUS_NOT_WRITTEN), question)

    assert error.value.message == (
        "Your focus must quote a numbered line they wrote, exactly: "
        "app/util.py:1 does not contain 'def sub'"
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
