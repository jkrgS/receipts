import dataclasses
from datetime import UTC, datetime

import pytest
from pydantic_ai.exceptions import ModelAPIError

from receipts.domain.exams import CitedLine, QuestionView
from receipts.domain.hits import StoredHit
from receipts.domain.profile import Profile
from receipts.examiner.service import Answer
from receipts.service.defending import DefenseTarget, ask_defense
from receipts.service.session import Session
from tests.examiner.samples import make_citation, make_question
from tests.repos import TempRepo
from tests.service.defending import issue_defendable, use_questioner
from tests.service.examining import OFFLINE

TEMPLATE_TAIL = "What does it do, and what would break without it?"


@pytest.fixture
def target(session: Session, stored_maya: Profile, git_repo: TempRepo) -> DefenseTarget:
    """The defense target of python:1, evidenced with three hits and its exam pending."""
    return issue_defendable(session, stored_maya, git_repo)


def test_the_examiners_question_is_shown_with_its_model_and_the_focus_line_numbered(
    session: Session, target: DefenseTarget, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = use_questioner(monkeypatch, make_question())

    start = ask_defense(session, target)

    assert script.calls == 1
    assert start.target is target
    assert start.question == make_question()
    assert start.shown == QuestionView(
        "What does this line return, and why does the function need it?",
        CitedLine("app/util.py", 2, "return a + b"),
        "fake-questioner",
        None,
    )
    assert start.focus_line == "   2 + |     return a + b"


def test_without_a_key_the_template_asks_about_the_first_line_of_the_newest_hit(
    session: Session, target: DefenseTarget
) -> None:
    start = ask_defense(session, target)

    assert start.shown.asked_by is None
    assert start.shown.failure == OFFLINE
    assert start.question.question == (
        f"In app/util.py line 9 you wrote: def is_even(number: int) -> bool: {TEMPLATE_TAIL}"
    )
    assert start.shown.focus == CitedLine("app/util.py", 9, "def is_even(number: int) -> bool:")
    assert start.focus_line == "   9 + | def is_even(number: int) -> bool:"


def test_a_failed_ask_falls_back_to_the_template_and_says_why(
    session: Session, target: DefenseTarget, monkeypatch: pytest.MonkeyPatch
) -> None:
    use_questioner(monkeypatch, ModelAPIError("fake", "down"))

    start = ask_defense(session, target)

    assert (start.shown.asked_by, start.shown.failure) == (None, "provider error (ModelAPIError)")
    assert start.shown.text == start.question.question
    assert start.question.question.startswith("In app/util.py line 9 you wrote: ")


def test_a_commit_hit_gets_the_template_that_names_the_commit(
    session: Session, target: DefenseTarget
) -> None:
    sha = "a1b2c3d" + "0" * 33
    commit_hit = StoredHit(
        "python.typed_functions",
        sha,
        datetime(2026, 12, 7, tzinfo=UTC),
        "",
        1,
        1,
        sha,
        "Add typed helpers",
        (1,),
        id=900,
        repo_id=target.hits[0].repo_id,
    )

    start = ask_defense(session, dataclasses.replace(target, hits=(commit_hit,)))

    assert (
        start.question.question == f"In commit a1b2c3d you wrote: Add typed helpers {TEMPLATE_TAIL}"
    )
    assert start.shown.focus == CitedLine("", 1, "Add typed helpers", "a1b2c3d")
    assert start.focus_line == "   1 + | Add typed helpers"


def test_a_focus_the_evidence_lacks_is_shown_as_its_quote(
    session: Session, target: DefenseTarget, monkeypatch: pytest.MonkeyPatch
) -> None:
    ungrounded = make_question(make_citation(99, "return a * b"))
    monkeypatch.setattr(
        "receipts.service.defending.ask", lambda *_args: Answer(ungrounded, "fake-questioner", None)
    )

    assert ask_defense(session, target).focus_line == "return a * b"
