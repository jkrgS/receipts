import pytest
from pydantic_ai import ModelRetry

from receipts.examiner.grounding import check_citations, find_excerpt, validate_question
from receipts.examiner.schema import Excerpt
from tests.examiner.fakes import make_run_context
from tests.examiner.samples import make_citation, make_context, make_excerpt, make_question

SUBTRACT = ("def sub(a: int, b: int) -> int:", "    return a - b")


def make_subject(subject: str, *, added: bool = True) -> Excerpt:
    """Build the excerpt of a commit hit: no path, one line, the commit's subject."""
    return make_excerpt("", lines=(subject,), added=frozenset({1}) if added else frozenset())


FIRST = make_subject("feat: add the util module")
SECOND = make_subject("fix(api): guard the parser")


def test_the_second_commits_subject_can_be_cited() -> None:
    citation = make_citation(1, "guard the parser", path="")

    assert check_citations([citation], [FIRST, SECOND]) == []
    assert find_excerpt(citation, [FIRST, SECOND]) is SECOND


def test_a_quote_in_no_commit_subject_does_not_contain() -> None:
    citation = make_citation(1, "add the parser", path="")

    assert check_citations([citation], [FIRST, SECOND]) == [":1 does not contain 'add the parser'"]
    assert find_excerpt(citation, [FIRST, SECOND]) is None


def test_the_first_excerpt_that_holds_the_quote_is_cited() -> None:
    twin = make_subject("feat: add the util module again")
    citation = make_citation(1, "add the util module", path="")

    assert find_excerpt(citation, [twin, FIRST]) is twin
    assert find_excerpt(citation, [FIRST, twin]) is FIRST


def test_two_excerpts_of_one_file_from_two_commits_let_either_be_cited() -> None:
    older, newer = make_excerpt(), make_excerpt(lines=SUBTRACT)

    assert check_citations([make_citation(2, "return a - b")], [older, newer]) == []
    assert find_excerpt(make_citation(2, "return a - b"), [older, newer]) is newer
    assert find_excerpt(make_citation(2, "return a + b"), [older, newer]) is older


def test_a_line_no_excerpt_of_the_path_contains_is_not_in_the_evidence() -> None:
    assert check_citations(
        [make_citation(3)], [FIRST, make_excerpt(), make_excerpt(lines=SUBTRACT)]
    ) == ["app/util.py:3 is not in the evidence"]


def test_a_path_with_no_excerpt_is_not_in_the_evidence_among_several() -> None:
    assert check_citations([make_citation(1, path="other.py")], [FIRST, SECOND]) == [
        "other.py:1 is not in the evidence"
    ]


def test_a_quote_no_excerpt_holds_is_named_once_though_several_hold_the_line() -> None:
    excerpts = [make_excerpt(), make_excerpt(lines=SUBTRACT)]

    assert check_citations([make_citation(1, "def mul")], excerpts) == [
        "app/util.py:1 does not contain 'def mul'"
    ]


def test_a_focus_is_a_line_they_wrote_when_the_excerpt_that_matches_added_it() -> None:
    first = make_excerpt(added=frozenset())
    second = make_excerpt(lines=SUBTRACT)
    question = make_question(make_citation(2, "return a - b"))

    assert validate_question(make_run_context(make_context(first, second)), question) is question


def test_a_focus_is_not_a_line_they_wrote_when_the_excerpt_that_matches_did_not_add_it() -> None:
    first = make_excerpt()
    second = make_excerpt(lines=SUBTRACT, added=frozenset({1}))
    question = make_question(make_citation(2, "return a - b"))

    with pytest.raises(ModelRetry) as error:
        validate_question(make_run_context(make_context(first, second)), question)

    assert error.value.message.endswith("app/util.py:2 is not a line they wrote")


def test_the_first_excerpt_that_holds_the_quote_decides_what_they_wrote() -> None:
    question = make_question(make_citation(1, "guard the parser", path=""))
    context = make_context(make_subject("fix: guard the parser", added=False), SECOND)

    with pytest.raises(ModelRetry, match="is not a line they wrote"):
        validate_question(make_run_context(context), question)
