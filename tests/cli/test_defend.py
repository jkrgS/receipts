from pathlib import Path

import pytest
from pydantic_ai.exceptions import ModelAPIError

from receipts.service import profiles
from receipts.service.session import Session
from tests.cli.runner import plain_lines, run_cli, squash
from tests.examiner.samples import Mark, make_citation, make_grade, make_question
from tests.service.defending import record_grading, use_grader, use_questioner
from tests.service.examining import OFFLINE

pytestmark = pytest.mark.usefixtures("fixed_today")

HEAD = "Question on Typed functions and modules (Python 1)"
QUESTION = "What does this line return, and why does the function need it?"
FOCUS = ["  app/util.py:2", "     2 + |     return a + b"]
TEMPLATE = [
    "  In app/util.py line 9 you wrote: def is_even(number: int) -> bool: "
    "What does it do, and what would break without it?",
    "  app/util.py:9",
    "     9 + | def is_even(number: int) -> bool:",
]
PROMPT = "Your answer; an empty line ends it:"
ANSWER = "It returns the sum.\n\n"


def defend(home: Path, stdin: str, *args: str) -> list[str]:
    """Run `defend` on step 1, which must succeed cleanly, and return its output by line."""
    result = run_cli(home, "defend", *(args or ("1",)), stdin=stdin)
    assert (result.exit_code, result.stderr) == (0, "")
    return plain_lines(result.stdout)


def test_a_question_from_the_examiner_is_answered_graded_and_defended(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    use_questioner(monkeypatch, make_question())
    use_grader(monkeypatch, make_grade("pass"))

    assert defend(home, ANSWER) == [
        "Asking the examiner for a question…",
        f"{HEAD}, asked by fake-questioner:",
        f"  {QUESTION}",
        *FOCUS,
        PROMPT,
        "Grading your answer…",
        "Grade: pass · fake-grader",
        "  You named what it returns.",
        "Defended: Typed functions and modules is now defended.",
    ]
    assert "defended 1" in squash(run_cli(home, "status").stdout)


def test_the_template_question_says_why_the_examiner_did_not_ask(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    use_questioner(monkeypatch, ModelAPIError("fake", "down"))
    use_grader(monkeypatch, make_grade("pass"))

    lines = defend(home, ANSWER)

    assert lines[1:5] == [
        f"{HEAD} (the examiner is unavailable: provider error (ModelAPIError)):",
        *TEMPLATE,
    ]
    assert lines[-1] == "Defended: Typed functions and modules is now defended."


@pytest.mark.parametrize("outcome", ["partial", "fail"])
def test_a_grade_that_is_not_a_pass_lists_what_was_missed_and_offers_a_new_question(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, outcome: Mark
) -> None:
    home, _ = waiting
    use_questioner(monkeypatch, make_question())
    use_grader(monkeypatch, make_grade(outcome, missed=["the None case", "the types"]))

    assert defend(home, ANSWER)[-4:] == [
        f"Grade: {outcome} · fake-grader",
        "  You named what it returns.",
        "  Missed: the None case; the types",
        "Not defended yet: run receipts defend 1 for a new question.",
    ]
    assert "defended 0" in squash(run_cli(home, "status").stdout)


def test_with_no_key_the_answer_is_saved_and_grading_waits(waiting: tuple[Path, str]) -> None:
    home, _ = waiting

    lines = defend(home, ANSWER)

    assert lines[:3] == [
        "Asking the examiner for a question…",
        f"{HEAD} (the examiner is unavailable: {OFFLINE}):",
        TEMPLATE[0],
    ]
    assert lines[-3:] == [
        "Grading your answer…",
        f"Grading pending: {OFFLINE}",
        "  Your answer is saved; receipts exam --pending grades it.",
    ]


def test_an_answer_of_several_lines_ends_at_the_first_empty_one(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    use_questioner(monkeypatch, make_question())
    asked = record_grading(monkeypatch)

    defend(home, "It returns\nthe sum.\n\nignored\n")

    assert [ctx.answer for ctx in asked] == ["It returns\nthe sum."]


def test_the_answer_may_end_with_the_end_of_input(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    use_questioner(monkeypatch, make_question())
    asked = record_grading(monkeypatch)

    defend(home, "It returns the sum.")

    assert [ctx.answer for ctx in asked] == ["It returns the sum."]


@pytest.mark.parametrize("stdin", ["", "\n", "  \n"], ids=["no input", "empty line", "blank line"])
def test_an_empty_answer_is_refused_without_grading(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch, stdin: str
) -> None:
    home, _ = waiting
    use_questioner(monkeypatch, make_question())
    asked = record_grading(monkeypatch)

    result = run_cli(home, "defend", "1", stdin=stdin)

    assert result.exit_code == 1
    assert squash(result.stderr) == (
        "Error: No answer given.\nRun receipts defend STEP again when you're ready."
    )
    assert "Grading your answer" not in result.stdout
    assert asked == []


@pytest.mark.usefixtures("stored_maya")
def test_a_step_with_no_receipt_is_refused_before_anything_is_asked(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "defend", "4")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert squash(result.stderr) == (
        "Error: Your first pytest tests has no receipt yet.\n"
        "Commit the code, then run receipts verify."
    )


def test_the_revision_panel_comes_first_when_the_path_changed(
    waiting: tuple[Path, str], session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    profiles.set_skill(session, profiles.load_profile(session, "maya"), "Java", 2, 1)
    use_questioner(monkeypatch, make_question(make_citation(2, "return a + b")))
    use_grader(monkeypatch, make_grade("pass"))

    lines = squash("\n".join(defend(home, ANSWER))).splitlines()

    assert lines[:3] == [
        "Revision 2: Java level set to 2",
        "0 added · 0 removed · 17 kept · 1 carried over",
        "Asking the examiner for a question…",
    ]
