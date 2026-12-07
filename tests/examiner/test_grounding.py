import pytest
from pydantic_ai import ModelRetry, RunContext
from pydantic_ai.models.test import TestModel
from pydantic_ai.usage import RunUsage

from receipts.examiner.grounding import check_citations, validate_verdict
from receipts.examiner.schema import ExamContext
from tests.examiner.samples import Outcome, make_citation, make_context, make_excerpt, make_verdict


def _run_context(ctx: ExamContext) -> RunContext[ExamContext]:
    return RunContext(deps=ctx, model=TestModel(), usage=RunUsage())


def test_an_exact_quote_of_a_line_is_grounded() -> None:
    citations = [make_citation(1, "def add(a: int"), make_citation(2, "return a + b")]

    assert check_citations(citations, [make_excerpt()]) == []


def test_whitespace_differences_do_not_matter() -> None:
    assert check_citations([make_citation(2, "return   a +  b")], [make_excerpt()]) == []


def test_the_line_numbers_start_at_the_excerpts_first_line() -> None:
    excerpt = make_excerpt(line_start=12)

    assert check_citations([make_citation(13, "return a + b")], [excerpt]) == []
    assert check_citations([make_citation(2, "return a + b")], [excerpt]) == [
        "app/util.py:2 is not in the evidence"
    ]


@pytest.mark.parametrize("line", [3, 999])
def test_a_line_past_the_excerpt_is_not_in_the_evidence(line: int) -> None:
    assert check_citations([make_citation(line)], [make_excerpt()]) == [
        f"app/util.py:{line} is not in the evidence"
    ]


def test_a_path_without_an_excerpt_is_not_in_the_evidence() -> None:
    assert check_citations([make_citation(path="other.py")], [make_excerpt()]) == [
        "other.py:1 is not in the evidence"
    ]


def test_a_quote_the_line_does_not_hold_is_named() -> None:
    assert check_citations([make_citation(1, "def sub")], [make_excerpt()]) == [
        "app/util.py:1 does not contain 'def sub'"
    ]


def test_a_quote_is_not_matched_against_a_neighbouring_line() -> None:
    assert check_citations([make_citation(1, "return a + b")], [make_excerpt()]) == [
        "app/util.py:1 does not contain 'return a + b'"
    ]


def test_every_problem_is_reported_in_order() -> None:
    citations = [make_citation(9), make_citation(1, "nope"), make_citation(2, "return")]

    assert check_citations(citations, [make_excerpt()]) == [
        "app/util.py:9 is not in the evidence",
        "app/util.py:1 does not contain 'nope'",
    ]


def test_a_grounded_verdict_is_returned_unchanged() -> None:
    verdict = make_verdict()

    assert validate_verdict(_run_context(make_context()), verdict) is verdict


def test_ungrounded_citations_ask_for_a_retry_naming_the_problems() -> None:
    verdict = make_verdict(citations=[make_citation(999)])

    with pytest.raises(ModelRetry) as error:
        validate_verdict(_run_context(make_context()), verdict)

    assert error.value.message == (
        "Your citations must quote the numbered evidence exactly: "
        "app/util.py:999 is not in the evidence"
    )


def test_a_pass_below_the_steps_level_asks_for_a_retry() -> None:
    ctx = make_context(level=3)

    with pytest.raises(ModelRetry) as error:
        validate_verdict(_run_context(ctx), make_verdict("pass", level=2))

    assert error.value.message == "A pass needs a demonstrated_level of 3 or more."


@pytest.mark.parametrize(("outcome", "level"), [("pass", 3), ("pass", 5), ("needs_work", 0)])
def test_the_level_rule_binds_only_a_pass_below_it(outcome: Outcome, level: int) -> None:
    verdict = make_verdict(outcome, level=level)

    assert validate_verdict(_run_context(make_context(level=3)), verdict) is verdict


def test_the_citation_problem_comes_before_the_level_problem() -> None:
    verdict = make_verdict("pass", level=0, citations=[make_citation(999)])

    with pytest.raises(ModelRetry, match="citations"):
        validate_verdict(_run_context(make_context(level=3)), verdict)
