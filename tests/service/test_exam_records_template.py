import pytest

from receipts.errors import ReceiptsError
from receipts.examiner.schema import Citation, Excerpt, Question
from receipts.service.exam_records import build_template_question
from tests.examiner.samples import make_excerpt

ASK = "What does it do, and what would break without it?"


def test_a_file_hit_asks_about_the_first_line_they_wrote() -> None:
    question = build_template_question([make_excerpt()])

    assert question.question == (
        f"In app/util.py line 1 you wrote: def add(a: int, b: int) -> int: {ASK}"
    )
    assert question.focus == Citation(
        path="app/util.py", line=1, quote="def add(a: int, b: int) -> int:"
    )
    assert question.key_points == ["what the line does", "what would break without it"]


def test_a_commit_hit_has_no_path_and_names_the_commit() -> None:
    commit_hit = Excerpt("", "a1b2c3d", 1, ("Add typed helpers",), frozenset({1}))

    question = build_template_question([commit_hit])

    assert question.question == f"In commit a1b2c3d you wrote: Add typed helpers {ASK}"
    assert question.focus == Citation(path="", line=1, quote="Add typed helpers")


def test_the_quote_is_stripped_and_cut_to_160_characters() -> None:
    long_line = "    " + "x" * 200
    question = build_template_question([make_excerpt(lines=(long_line,))])

    assert question.focus.quote == "x" * 160
    assert f"you wrote: {'x' * 160} {ASK}" in question.question


def test_blank_and_context_lines_are_not_asked_about() -> None:
    excerpt = make_excerpt(
        line_start=10, lines=("context = 1", "", "    ", "value = 2"), added=frozenset({11, 12, 13})
    )

    question = build_template_question([excerpt])

    assert (question.focus.line, question.focus.quote) == (13, "value = 2")
    assert question.question.startswith("In app/util.py line 13 you wrote: value = 2 ")


def test_a_line_too_short_to_quote_is_passed_over() -> None:
    question = build_template_question([make_excerpt(lines=(")", "return total"))])

    assert (question.focus.line, question.focus.quote) == (2, "return total")


def test_the_next_excerpt_is_used_when_the_first_has_no_line_to_ask_about() -> None:
    bare = make_excerpt("app/a.py", lines=("",), added=frozenset({1}))

    question = build_template_question([bare, make_excerpt("app/b.py")])

    assert question.focus.path == "app/b.py"


def test_a_long_path_shortens_the_quote_in_the_text_so_the_question_fits() -> None:
    path = "src/" + "deep/" * 14 + "module.py"
    question = build_template_question([make_excerpt(path, lines=("y" * 160,))])

    assert len(question.question) == 300
    assert question.question.endswith(f" {ASK}")
    assert question.focus.quote == "y" * 160


@pytest.mark.parametrize(
    "evidence", [[], [make_excerpt(added=frozenset())]], ids=["no excerpt", "context only"]
)
def test_evidence_with_no_line_they_wrote_cannot_be_asked_about(evidence: list[Excerpt]) -> None:
    with pytest.raises(ReceiptsError) as error:
        build_template_question(evidence)

    assert error.value.message == "The evidence holds no line you wrote to ask about."


@pytest.mark.parametrize(
    ("path_length", "kept"),
    [(113, "whole"), (114, "cut"), (400, "cut")],
    ids=["a place of 120", "a place of 121", "a very long place"],
)
def test_a_place_over_120_characters_keeps_its_last_119_after_an_ellipsis(
    path_length: int, kept: str
) -> None:
    path = "d" * (path_length - 5) + "/m.py"
    place = f"{path} line 1"

    question = build_template_question([make_excerpt(path, lines=("y" * 160,))])

    shown = place if kept == "whole" else "…" + place[-119:]
    assert len(shown) <= 120
    head, tail = f"In {shown} you wrote: ", f" {ASK}"
    assert question.question == head + "y" * (300 - len(head) - len(tail)) + tail
    assert len(question.question) == 300
    assert Question.model_validate(question.model_dump()) == question
    assert question.focus == Citation(path=path, line=1, quote="y" * 160)
