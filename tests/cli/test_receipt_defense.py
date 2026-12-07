from pathlib import Path

import pytest

from tests.cli.runner import plain_lines, run_cli
from tests.examiner.samples import make_grade, make_question, make_verdict
from tests.service.defending import use_grader, use_questioner
from tests.service.examining import use_examiner

pytestmark = pytest.mark.usefixtures("fixed_today")

QUESTION = "What does this line return, and why does the function need it?"


def read_defense_lines(home: Path) -> list[str]:
    """Run `receipt 1` and return its lines from the `Defense:` line on, past the hit's blank."""
    result = run_cli(home, "receipt", "1")
    assert (result.exit_code, result.stderr) == (0, "")
    lines = plain_lines(result.stdout)
    assert lines[lines.index("") - 4].startswith("Exam: ")
    return lines[lines.index("") - 3 : lines.index("")]


def test_receipt_shows_a_graded_defense_after_the_exam_block(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    use_questioner(monkeypatch, make_question())
    use_grader(monkeypatch, make_grade("pass"))
    run_cli(home, "defend", "1", stdin="It returns the sum.\n\n")

    assert read_defense_lines(home) == [
        "Defense: pass · fake-grader",
        f"  Q: {QUESTION}",
        "  A: It returns the sum.",
    ]


def test_receipt_shows_a_defense_that_waits_for_grading(waiting: tuple[Path, str]) -> None:
    home, _ = waiting
    run_cli(home, "defend", "1", stdin="It returns the sum.\n\n")

    lines = read_defense_lines(home)

    assert lines[0] == "Defense: waiting for grading"
    assert lines[2] == "  A: It returns the sum."


def test_receipt_with_no_defense_shows_no_defense_block(waiting: tuple[Path, str]) -> None:
    home, _ = waiting

    assert "Defense" not in run_cli(home, "receipt", "1").stdout


def test_the_later_lines_of_an_answer_line_up_under_its_first(waiting: tuple[Path, str]) -> None:
    home, _ = waiting
    run_cli(home, "defend", "1", stdin="It returns\nthe sum\nof both.\n\n")

    lines = plain_lines(run_cli(home, "receipt", "1").stdout)

    start = lines.index("Defense: waiting for grading")
    assert lines[start + 2 : start + 5] == ["  A: It returns", "     the sum", "     of both."]
    assert lines[start + 5] == ""


def test_receipt_shows_the_defense_block_after_the_verdict_block(
    waiting: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    home, _ = waiting
    use_examiner(monkeypatch, make_verdict("needs_work"))
    run_cli(home, "exam", "1")
    use_questioner(monkeypatch, make_question())
    use_grader(monkeypatch, make_grade("partial"))
    run_cli(home, "defend", "1", stdin="It returns the sum.\n\n")

    lines = plain_lines(run_cli(home, "receipt", "1").stdout)

    start = lines.index("Defense: partial · fake-grader")
    assert lines[start - 6 : start - 4] == [
        "Exam: done",
        "Verdict: needs work · level 1 · fake-examiner",
    ]
    assert lines[start - 1] == "  Micro-task: Annotate the next function in app/util.py."
    assert lines[start + 1 : start + 3] == [f"  Q: {QUESTION}", "  A: It returns the sum."]
